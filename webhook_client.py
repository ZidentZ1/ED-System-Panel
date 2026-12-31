"""Formal Discord Webhook client for Elite Dangerous Fleet Carrier jumps.

Pure Python stdlib (urllib.request + multipart/form-data) — zero extra dependencies.
Automatically attaches local default banners from assets/ when no custom HTTPS URL is set.
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
import threading
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

# Default lockdown offset before Carrier jump (~3m 20s in Elite Dangerous)
LOCKDOWN_OFFSET_SECONDS = 200


def _assets_dir() -> Path:
    if getattr(sys, "frozen", False):
        exe_assets = Path(sys.executable).resolve().parent / "assets"
        if exe_assets.exists():
            return exe_assets
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass) / "assets"
        return exe_assets
    return Path(__file__).resolve().parent / "assets"


def _parse_iso_epoch(iso_str: str) -> int | None:
    if not iso_str:
        return None
    try:
        s = iso_str.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
    except Exception:
        return None


DOCKING_ACCESS_LABELS: dict[str, str] = {
    "all": "Open to all",
    "squadron": "Squadron only",
    "friends": "Friends only",
    "squadronfriends": "Squadron & friends",
    "none": "Closed",
}


def format_docking_status(access: str = "", allow_notorious: bool | None = None) -> str:
    key = (access or "").strip().lower()
    if not key:
        return "Open (default)"
    label = DOCKING_ACCESS_LABELS.get(key, access.strip().title())
    if key != "none" and allow_notorious is False:
        return f"{label} (no notorious)"
    if key != "none" and allow_notorious is True:
        return f"{label} (notorious allowed)"
    return label


def _format_custom_description(template: str, fallback: str, values: dict[str, str]) -> str:
    raw = (template or "").strip()
    if not raw:
        return fallback
    try:
        return raw.format_map({k: v for k, v in values.items()})
    except Exception:
        return raw


def _build_footer(owner: str) -> str:
    now_utc_dt = datetime.now(timezone.utc)
    now_date = now_utc_dt.strftime("%d-%m-%Y")
    now_utc = now_utc_dt.strftime("%H:%M")
    now_local = datetime.now().strftime("%H:%M")
    owner_txt = owner.strip() if owner and owner.strip() else "Unregistered"
    return f"{now_date}  •  Galactic: {now_utc} UTC  •  Local: {now_local}  •  CMDR {owner_txt}"


def _resolve_image_source(custom_value: str, default_filename: str) -> tuple[str | None, Path | None]:
    """Return (https_url, local_file_path). Only one is populated."""
    val = (custom_value or "").strip()
    if val.startswith(("http://", "https://")):
        return val, None
    if val:
        p = Path(val)
        if p.exists() and p.is_file():
            return None, p
    fallback = _assets_dir() / default_filename
    if fallback.exists() and fallback.is_file():
        return None, fallback
    return None, None


def _parse_hex_color(value: str | int | None, default: int) -> int:
    if isinstance(value, int):
        return max(0, min(0xFFFFFF, value))
    if not value:
        return default
    s = str(value).strip().lstrip("#")
    if len(s) == 6:
        try:
            return int(s, 16)
        except ValueError:
            pass
    return default


def build_preparing_embed(
    carrier_name: str,
    carrier_callsign: str,
    depart_system: str,
    dest_system: str,
    departure_iso: str = "",
    owner: str = "",
    color: str | int | None = None,
    custom_description: str = "",
) -> dict[str, Any]:
    name = carrier_name.strip() or "Fleet Carrier"
    code = carrier_callsign.strip() or "FC-000"
    dep = depart_system.strip() or "Unknown System"
    dst = dest_system.strip() or "Unknown System"

    epoch = _parse_iso_epoch(departure_iso)
    if epoch is not None:
        eta_val = f"<t:{epoch}:R>  (<t:{epoch}:T>)"
        lockdown_epoch = epoch - LOCKDOWN_OFFSET_SECONDS
        lockdown_val = f"<t:{lockdown_epoch}:R>  (<t:{lockdown_epoch}:T>)"
    else:
        eta_val = "Waiting for jump timer"
        lockdown_val = "Approx. 3m 20s before departure"

    default_desc = f"**{name} ({code})** is preparing to jump. Docked commanders should secure ships before pad lockdown."
    desc = _format_custom_description(
        custom_description,
        default_desc,
        {"name": name, "code": code, "depart": dep, "dest": dst, "system": dep, "owner": owner or "Unregistered"},
    )

    return {
        "author": {"name": "Fleet Carrier Management  •  PREPARING TO JUMP"},
        "title": f"{name} ({code})",
        "description": desc,
        "color": _parse_hex_color(color, 0xE59A24),
        "fields": [
            {"name": "Departing From", "value": f"`{dep}`", "inline": True},
            {"name": "Destination", "value": f"`{dst}`", "inline": True},
            {"name": "Estimated Departure", "value": eta_val, "inline": False},
            {"name": "Pad Lockdown (Est.)", "value": lockdown_val, "inline": False},
        ],
        "footer": {"text": _build_footer(owner)},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def build_arrived_embed(
    carrier_name: str,
    carrier_callsign: str,
    system: str,
    body: str = "",
    fuel_level: int | None = None,
    owner: str = "",
    color: str | int | None = None,
    docking_access: str = "",
    allow_notorious: bool | None = None,
    custom_description: str = "",
) -> dict[str, Any]:
    name = carrier_name.strip() or "Fleet Carrier"
    code = carrier_callsign.strip() or "FC-000"
    sys_name = system.strip() or "Unknown System"
    body_clean = body.strip() if body else ""
    loc_val = f"`{sys_name}`" + (f"\nOrbiting: **{body_clean}**" if body_clean else "")
    dock_val = format_docking_status(docking_access, allow_notorious)

    fields = [
        {"name": "Current Position", "value": loc_val, "inline": True},
        {"name": "Docking Status", "value": dock_val, "inline": True},
    ]
    if fuel_level is not None and fuel_level >= 0:
        fields.append(
            {"name": "Tritium Reserve", "value": f"`{fuel_level} / 1000 t`", "inline": True}
        )

    default_desc = f"**{name} ({code})** has arrived in `{sys_name}`."
    desc = _format_custom_description(
        custom_description,
        default_desc,
        {"name": name, "code": code, "system": sys_name, "body": body_clean, "owner": owner or "Unregistered"},
    )

    return {
        "author": {"name": "Fleet Carrier Management  •  ARRIVED"},
        "title": f"{name} ({code})",
        "description": desc,
        "color": _parse_hex_color(color, 0x43B581),
        "fields": fields,
        "footer": {"text": _build_footer(owner)},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def build_cancelled_embed(
    carrier_name: str,
    carrier_callsign: str,
    system: str,
    owner: str = "",
    color: str | int | None = None,
    custom_description: str = "",
) -> dict[str, Any]:
    name = carrier_name.strip() or "Fleet Carrier"
    code = carrier_callsign.strip() or "FC-000"
    sys_name = system.strip() or "Unknown System"
    default_desc = f"Jump cancelled for **{name} ({code})**. Remaining in `{sys_name}`."
    desc = _format_custom_description(
        custom_description,
        default_desc,
        {"name": name, "code": code, "system": sys_name, "owner": owner or "Unregistered"},
    )
    return {
        "author": {"name": "Fleet Carrier Management  •  JUMP CANCELLED"},
        "title": f"{name} ({code})",
        "description": desc,
        "color": _parse_hex_color(color, 0xE05252),
        "footer": {"text": _build_footer(owner)},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _send_webhook_http(
    webhook_url: str,
    embed: dict[str, Any],
    image_url: str | None = None,
    image_file: Path | None = None,
    on_done: Callable[[bool, str], None] | None = None,
) -> None:
    try:
        payload: dict[str, Any] = {
            "username": "Fleet Carrier Telemetry",
            "embeds": [embed],
        }
        if image_url:
            embed["image"] = {"url": image_url}
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                webhook_url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "ED-Discord-RPC/2.6",
                },
                method="POST",
            )
        elif image_file is not None and image_file.exists():
            attach_name = image_file.name
            embed["image"] = {"url": f"attachment://{attach_name}"}
            boundary = f"----EDSystemPanelBoundary{uuid.uuid4().hex}"
            mime = mimetypes.guess_type(attach_name)[0] or "application/octet-stream"
            file_bytes = image_file.read_bytes()
            json_bytes = json.dumps(payload).encode("utf-8")

            parts = [
                f"--{boundary}\r\n".encode(),
                b'Content-Disposition: form-data; name="payload_json"\r\n',
                b"Content-Type: application/json\r\n\r\n",
                json_bytes,
                b"\r\n",
                f"--{boundary}\r\n".encode(),
                f'Content-Disposition: form-data; name="files[0]"; filename="{attach_name}"\r\n'.encode(),
                f"Content-Type: {mime}\r\n\r\n".encode(),
                file_bytes,
                b"\r\n",
                f"--{boundary}--\r\n".encode(),
            ]
            body = b"".join(parts)
            req = urllib.request.Request(
                webhook_url,
                data=body,
                headers={
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                    "User-Agent": "ED-Discord-RPC/2.6",
                },
                method="POST",
            )
        else:
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                webhook_url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "ED-Discord-RPC/2.6",
                },
                method="POST",
            )

        with urllib.request.urlopen(req, timeout=12) as resp:
            ok = 200 <= resp.status < 300
            if on_done:
                on_done(ok, f"HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        if on_done:
            on_done(False, f"HTTP {e.code}: {e.reason}")
    except Exception as exc:
        if on_done:
            on_done(False, str(exc))


def send_carrier_webhook_async(
    webhook_url: str,
    embed: dict[str, Any],
    custom_image: str = "",
    default_image_name: str = "",
    on_done: Callable[[bool, str], None] | None = None,
) -> None:
    url = (webhook_url or "").strip()
    if not url.startswith(("http://", "https://")):
        if on_done:
            on_done(False, "Invalid webhook URL")
        return

    img_url, img_file = (
        _resolve_image_source(custom_image, default_image_name)
        if default_image_name or custom_image
        else (None, None)
    )
    t = threading.Thread(
        target=_send_webhook_http,
        args=(url, embed, img_url, img_file, on_done),
        daemon=True,
    )
    t.start()


class WebhookRetryQueue:
    """In-memory + disk-backed retry queue for failed Fleet Carrier webhooks."""

    def __init__(self, base_dir: Path, max_items: int = 10) -> None:
        self.path = base_dir / "webhook_retry_queue.json"
        self.max_items = max_items
        self._lock = threading.Lock()
        self._items: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        try:
            if self.path.exists():
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data[-self.max_items :]
        except Exception:
            pass
        return []

    def _persist(self) -> None:
        try:
            if not self._items:
                if self.path.exists():
                    self.path.unlink()
                return
            self.path.write_text(
                json.dumps(self._items[-self.max_items :], indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def enqueue(self, url: str, embed: dict[str, Any], custom_image: str = "", default_image_name: str = "") -> None:
        with self._lock:
            self._items.append({
                "url": url,
                "embed": embed,
                "custom_image": custom_image,
                "default_image_name": default_image_name,
            })
            self._items = self._items[-self.max_items :]
            self._persist()

    def pending_count(self) -> int:
        with self._lock:
            return len(self._items)

    def flush(self, on_result: Callable[[bool, str], None] | None = None) -> None:
        with self._lock:
            if not self._items:
                return
            item = self._items.pop(0)
            self._persist()

        def _cb(ok: bool, msg: str) -> None:
            if not ok:
                self.enqueue(
                    item["url"],
                    item["embed"],
                    item.get("custom_image", ""),
                    item.get("default_image_name", ""),
                )
            if on_result:
                on_result(ok, msg)

        send_carrier_webhook_async(
            item["url"],
            item["embed"],
            custom_image=item.get("custom_image", ""),
            default_image_name=item.get("default_image_name", ""),
            on_done=_cb,
        )
