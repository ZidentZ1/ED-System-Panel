from __future__ import annotations

import json
import re
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

APP_VERSION = "1.0.4"
GITHUB_REPO = "ZidentZ1/ED-System-Panel"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"


def parse_version(tag: str) -> tuple[int, ...]:
    """Extract numeric version tuple from tags like 'v1.0.2' or '1.2.0-beta'."""
    nums = re.findall(r"\d+", str(tag or ""))
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums[:4])


def _pick_update_asset(assets: Any) -> tuple[str, str, int, str]:
    """Return (browser_download_url, name, size, kind).

    Prefers the standalone app executable (e.g. ED_System_Panel.exe) so updates
    replace the binary in-place on restart without running an installer wizard.
    Falls back to *Setup*.exe only when no standalone .exe is attached.
    """
    if not isinstance(assets, list):
        return "", "", 0, ""
    installer_fallback: tuple[str, str, int, str] = ("", "", 0, "")
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name", "")).strip()
        url = str(asset.get("browser_download_url", "")).strip()
        size = int(asset.get("size") or 0)
        low = name.lower()
        if not name or not url or not low.endswith(".exe"):
            continue
        if "setup" in low or "installer" in low:
            if not installer_fallback[0]:
                installer_fallback = (url, name, size, "installer")
            continue
        return url, name, size, "exe"
    return installer_fallback


def _pick_installer_asset(assets: Any) -> tuple[str, str, int]:
    """Backwards-compatible helper returning (url, name, size)."""
    url, name, size, _ = _pick_update_asset(assets)
    return url, name, size


def check_for_update(
    current_version: str = APP_VERSION,
    timeout: float = 6.0,
) -> dict[str, Any]:
    """Query GitHub latest release and compare against current_version."""
    req = urllib.request.Request(
        RELEASES_API_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"ED-System-Panel/{current_version}",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {
                "ok": False,
                "update_available": False,
                "latest_version": current_version,
                "url": RELEASES_PAGE_URL,
                "download_url": "",
                "asset_name": "",
                "asset_size": 0,
                "asset_kind": "",
                "error": "No published release found yet.",
            }
        return {
            "ok": False,
            "update_available": False,
            "latest_version": current_version,
            "url": RELEASES_PAGE_URL,
            "download_url": "",
            "asset_name": "",
            "asset_size": 0,
            "asset_kind": "",
            "error": f"GitHub HTTP {exc.code}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "update_available": False,
            "latest_version": current_version,
            "url": RELEASES_PAGE_URL,
            "download_url": "",
            "asset_name": "",
            "asset_size": 0,
            "asset_kind": "",
            "error": str(exc),
        }

    tag = str(data.get("tag_name", "")).strip()
    html_url = str(data.get("html_url", "")).strip() or RELEASES_PAGE_URL
    dl_url, asset_name, asset_size, asset_kind = _pick_update_asset(data.get("assets"))
    if not tag:
        return {
            "ok": False,
            "update_available": False,
            "latest_version": current_version,
            "url": html_url,
            "download_url": dl_url,
            "asset_name": asset_name,
            "asset_size": asset_size,
            "asset_kind": asset_kind,
            "error": "Missing release tag.",
        }

    latest_clean = tag.lstrip("vV")
    cur_t = parse_version(current_version)
    lat_t = parse_version(latest_clean)
    max_len = max(len(cur_t), len(lat_t))
    cur_p = cur_t + (0,) * (max_len - len(cur_t))
    lat_p = lat_t + (0,) * (max_len - len(lat_t))

    return {
        "ok": True,
        "update_available": lat_p > cur_p,
        "latest_version": latest_clean,
        "url": html_url,
        "download_url": dl_url,
        "asset_name": asset_name,
        "asset_size": asset_size,
        "asset_kind": asset_kind,
        "error": "",
    }


def download_update(
    download_url: str,
    asset_name: str,
    progress_cb: Callable[[int, int], None] | None = None,
    timeout: float = 60.0,
) -> Path:
    """Download release executable into temp folder with optional progress callback."""
    safe_name = Path(asset_name or "ED_System_Panel.exe").name
    dest_dir = Path(tempfile.gettempdir()) / "ED_System_Panel_Update"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / safe_name

    req = urllib.request.Request(
        download_url,
        headers={
            "Accept": "application/octet-stream",
            "User-Agent": f"ED-System-Panel/{APP_VERSION}",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        last_reported = 0
        with open(dest_path, "wb") as out:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                out.write(chunk)
                downloaded += len(chunk)
                if progress_cb and (downloaded - last_reported >= 65536 or (total and downloaded >= total)):
                    last_reported = downloaded
                    progress_cb(downloaded, total)

    if not dest_path.exists() or dest_path.stat().st_size == 0:
        raise RuntimeError("Downloaded file is empty.")
    return dest_path


def write_update_applier_script(
    downloaded_exe: Path,
    target_exe: Path,
    pid: int,
) -> Path:
    """Create a detached Windows batch helper that waits for exit, swaps the exe, and relaunches."""
    work_dir = Path(tempfile.gettempdir()) / "ED_System_Panel_Update"
    work_dir.mkdir(parents=True, exist_ok=True)
    bat_path = work_dir / "apply_update.bat"

    src = str(downloaded_exe)
    dst = str(target_exe)
    dst_dir = str(target_exe.parent)

    lines = [
        "@echo off",
        "setlocal",
        f'set "SRC={src}"',
        f'set "DST={dst}"',
        f'set "DSTDIR={dst_dir}"',
        f'set "PID={int(pid)}"',
        "set /a TRIES=0",
        ":wait_loop",
        'tasklist /FI "PID eq %PID%" 2>nul | find "%PID%" >nul',
        "if errorlevel 1 goto do_copy",
        "set /a TRIES+=1",
        "if %TRIES% GEQ 30 goto do_copy",
        "timeout /t 1 /nobreak >nul",
        "goto wait_loop",
        ":do_copy",
        "set /a CTRIES=0",
        ":copy_loop",
        'copy /Y "%SRC%" "%DST%" >nul 2>&1',
        "if not errorlevel 1 goto launch",
        "set /a CTRIES+=1",
        "if %CTRIES% GEQ 15 goto launch",
        "timeout /t 1 /nobreak >nul",
        "goto copy_loop",
        ":launch",
        'del /f /q "%SRC%" >nul 2>&1',
        "timeout /t 1 /nobreak >nul",
        'set "_MEIPASS2="',
        'set "PYTHONHOME="',
        'set "PYTHONPATH="',
        'set "PYINSTALLER_RESET_ENVIRONMENT=1"',
        'start "" /D "%DSTDIR%" "%DST%"',
        '(goto) 2>nul & del "%~f0"',
        "",
    ]
    bat_path.write_text("\r\n".join(lines), encoding="utf-8")
    return bat_path
