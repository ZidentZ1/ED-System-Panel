from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

APP_VERSION = "1.0.3"
GITHUB_REPO = "ZidentZ1/ED-System-Panel"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"


def parse_version(tag: str) -> tuple[int, ...]:
    """Extract numeric version tuple from tags like 'v1.0.2' or '1.2.0-beta'."""
    nums = re.findall(r"\d+", str(tag or ""))
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums[:4])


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
                "error": "No published release found yet.",
            }
        return {
            "ok": False,
            "update_available": False,
            "latest_version": current_version,
            "url": RELEASES_PAGE_URL,
            "error": f"GitHub HTTP {exc.code}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "update_available": False,
            "latest_version": current_version,
            "url": RELEASES_PAGE_URL,
            "error": str(exc),
        }

    tag = str(data.get("tag_name", "")).strip()
    html_url = str(data.get("html_url", "")).strip() or RELEASES_PAGE_URL
    if not tag:
        return {
            "ok": False,
            "update_available": False,
            "latest_version": current_version,
            "url": html_url,
            "error": "Missing release tag.",
        }

    latest_clean = tag.lstrip("vV")
    cur_t = parse_version(current_version)
    lat_t = parse_version(latest_clean)
    # Pad tuples to equal length before comparison
    max_len = max(len(cur_t), len(lat_t))
    cur_p = cur_t + (0,) * (max_len - len(cur_t))
    lat_p = lat_t + (0,) * (max_len - len(lat_t))

    return {
        "ok": True,
        "update_available": lat_p > cur_p,
        "latest_version": latest_clean,
        "url": html_url,
        "error": "",
    }
