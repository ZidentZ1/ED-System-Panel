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


def _pick_installer_asset(assets: Any) -> tuple[str, str, int]:
    """Return (browser_download_url, name, size) preferring *Setup*.exe."""
    if not isinstance(assets, list):
        return "", "", 0
    best_exe: tuple[str, str, int] = ("", "", 0)
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name", "")).strip()
        url = str(asset.get("browser_download_url", "")).strip()
        size = int(asset.get("size") or 0)
        if not name or not url or not name.lower().endswith(".exe"):
            continue
        if "setup" in name.lower():
            return url, name, size
        if not best_exe[0]:
            best_exe = (url, name, size)
    return best_exe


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
            "error": str(exc),
        }

    tag = str(data.get("tag_name", "")).strip()
    html_url = str(data.get("html_url", "")).strip() or RELEASES_PAGE_URL
    dl_url, asset_name, asset_size = _pick_installer_asset(data.get("assets"))
    if not tag:
        return {
            "ok": False,
            "update_available": False,
            "latest_version": current_version,
            "url": html_url,
            "download_url": dl_url,
            "asset_name": asset_name,
            "asset_size": asset_size,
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
        "error": "",
    }


def download_update(
    download_url: str,
    asset_name: str,
    progress_cb: Callable[[int, int], None] | None = None,
    timeout: float = 60.0,
) -> Path:
    """Download release installer into temp folder with optional progress callback."""
    safe_name = Path(asset_name or "ED_System_Panel_Setup.exe").name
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
