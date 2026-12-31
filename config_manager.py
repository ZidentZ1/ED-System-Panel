from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path
from typing import Any
from sound_manager import DEFAULT_TRIGGERS

APP_NAME = "ED System Panel"
CONFIG_FILENAME = "config.json"

ACTIVITIES: list[tuple[str, str]] = [
    ("every", "Every activity"),
    ("jumping", "Jumping"),
    ("interdicted", "Being interdicted"),
    ("combat", "In combat"),
    ("on_foot", "On foot"),
    ("srv", "Driving an SRV"),
    ("fighter", "Flying a fighter"),
    ("multicrew", "Multicrew / Telepresence"),
    ("docked_carrier", "Docked on a fleet carrier"),
    ("docked", "Docked"),
    ("landed", "Landed"),
    ("mining", "Mining"),
    ("surface_mining", "Surface mining"),
    ("exploring", "Exploring"),
    ("exobiology", "Exobiology"),
    ("supercruise", "Supercruise"),
    ("normal_space", "Normal space"),
    ("not_in_game", "Not in the game"),
]

ACTIVITY_LABELS: dict[str, str] = dict(ACTIVITIES)

SLOTS: list[tuple[str, str]] = [
    ("top", "Top line"),
    ("second", "Second line"),
    ("large_text", "Big picture (hover)"),
    ("small_text", "Small picture (hover)"),
]

SLOT_LABELS: dict[str, str] = dict(SLOTS)

TOKEN_CATEGORIES: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "WHERE",
        [
            ("activity", "Activity"),
            ("system", "System"),
            ("station", "Station"),
            ("body", "Body"),
            ("where", "Where (station, body or system)"),
            ("star_class", "Star class"),
            ("system_security", "Security"),
        ],
    ),
    (
        "SHIP & YOU",
        [
            ("ship_display", "Ship (name, or type)"),
            ("ship_type", "Ship type"),
            ("ship_name", "Ship name"),
            ("ship_id", "Ship ID"),
            ("commander", "Commander"),
            ("game_mode", "Game mode"),
            ("legal_status", "Legal status"),
        ],
    ),
    (
        "THIS SESSION",
        [
            ("session_jumps", "Jumps this session"),
            ("session_distance", "Distance this session"),
            ("session_earned", "Earned this session"),
            ("session_kills", "Kills this session"),
            ("session_bodies", "Bodies scanned"),
            ("session_organics", "Organics scanned"),
            ("session_time", "Time played"),
            ("credits", "Credits"),
        ],
    ),
    (
        "SHIP STATUS",
        [
            ("fuel", "Fuel"),
            ("hull", "Hull"),
            ("cargo", "Cargo"),
            ("shields", "Shields"),
        ],
    ),
    (
        "ROUTE",
        [
            ("jumping_to", "Jumping to (system)"),
            ("jumps_left", "Jumps left on route"),
            ("route_destination", "Route destination"),
        ],
    ),
    (
        "FLEET CARRIER",
        [
            ("carrier_name", "Carrier name"),
            ("carrier_callsign", "Carrier callsign"),
            ("carrier_fuel", "Carrier Tritium"),
            ("carrier_destination", "Carrier destination"),
            ("carrier_docking", "Carrier docking"),
        ],
    ),
    (
        "WING & CREW",
        [
            ("wing_status", "Wing status"),
            ("wing_size", "Wing size"),
            ("crew_status", "Crew status"),
            ("crew_role", "Crew role"),
            ("crew_captain", "Crew captain"),
        ],
    ),
]

TOKEN_LABELS: dict[str, str] = {
    key: label for _, items in TOKEN_CATEGORIES for key, label in items
}

def tok(key: str) -> dict[str, str]:
    return {"type": "token", "value": key}

def txt(value: str) -> dict[str, str]:
    return {"type": "text", "value": value}

STYLE_PRESETS: dict[str, dict[str, Any]] = {
    "default": {
        "label": "Default",
        "subtitle": "Activity • System\nShip type • Ship name",
        "lines": {
            "top": [[tok("activity"), txt(" • "), tok("system")]],
            "second": [[tok("ship_type"), txt(" • "), tok("ship_name")]],
            "large_text": [[tok("ship_display"), txt(" • "), tok("hull")]],
            "small_text": [[tok("game_mode"), txt(" • "), tok("commander")]],
        },
        "privacy": "everything",
    },
    "explorer": {
        "label": "Explorer",
        "subtitle": "Activity • System\nJumps • Bodies scanned",
        "lines": {
            "top": [[tok("activity"), txt(" • "), tok("system")]],
            "second": [
                [tok("session_jumps"), txt(" • "), tok("session_bodies")],
                [tok("route_destination"), txt(" • "), tok("jumps_left")],
            ],
            "large_text": [[tok("ship_display"), txt(" • "), tok("fuel")]],
            "small_text": [[tok("session_distance"), txt(" • "), tok("game_mode")]],
        },
        "privacy": "everything",
    },
    "trader": {
        "label": "Trader",
        "subtitle": "Activity • Where\nEarned • Cargo",
        "lines": {
            "top": [[tok("activity"), txt(" • "), tok("where")]],
            "second": [[tok("session_earned"), txt(" • "), tok("cargo")]],
            "large_text": [[tok("ship_display"), txt(" • "), tok("credits")]],
            "small_text": [[tok("game_mode"), txt(" • "), tok("system")]],
        },
        "privacy": "everything",
    },
    "miner": {
        "label": "Miner",
        "subtitle": "Activity • Body\nCargo • Earned",
        "lines": {
            "top": [[tok("activity"), txt(" • "), tok("body")]],
            "second": [[tok("cargo"), txt(" • "), tok("session_earned")]],
            "large_text": [[tok("ship_display"), txt(" • "), tok("hull")]],
            "small_text": [[tok("system"), txt(" • "), tok("game_mode")]],
        },
        "privacy": "everything",
    },
    "combat": {
        "label": "Combat",
        "subtitle": "Activity • System\nKills • Earned",
        "lines": {
            "top": [[tok("activity"), txt(" • "), tok("system")]],
            "second": [[tok("session_kills"), txt(" • "), tok("session_earned")]],
            "large_text": [[tok("ship_display"), txt(" • "), tok("hull")]],
            "small_text": [[tok("legal_status"), txt(" • "), tok("game_mode")]],
        },
        "privacy": "everything",
    },
    "minimal": {
        "label": "Minimal",
        "subtitle": "Activity",
        "lines": {
            "top": [[tok("activity")]],
            "second": [],
            "large_text": [[txt("Elite Dangerous")]],
            "small_text": [],
        },
        "privacy": "activity_only",
    },
    "private": {
        "label": "Private",
        "subtitle": "Activity only\nHides location, ship & name",
        "lines": {
            "top": [[tok("activity")]],
            "second": [[txt("Somewhere in the black")]],
            "large_text": [[txt("Elite Dangerous")]],
            "small_text": [[tok("game_mode")]],
        },
        "privacy": "hide_loc_ship_name",
    },
}

PRIVACY_PRESETS: dict[str, dict[str, Any]] = {
    "everything": {
        "label": "Everything",
        "hide_location": False,
        "hide_ship": False,
        "hide_commander": False,
    },
    "hide_location": {
        "label": "Hide where I am",
        "hide_location": True,
        "hide_ship": False,
        "hide_commander": False,
    },
    "hide_loc_ship_name": {
        "label": "Hide where I am, my ship and name",
        "hide_location": True,
        "hide_ship": True,
        "hide_commander": True,
    },
    "activity_only": {
        "label": "Only what I'm doing",
        "hide_location": True,
        "hide_ship": True,
        "hide_commander": True,
    },
}


def detect_journal_dir() -> str:
    """Detect default Elite Dangerous Journal directory on Windows/Linux."""
    home = Path.home()
    candidates: list[Path] = []
    # Check Windows User Shell Folders for relocated Saved Games (e.g. D:\ or OneDrive)
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                raw_val, _ = winreg.QueryValueEx(
                    key, "{4C5C32FF-BB9D-43B0-B5B4-2D72E54EAAA4}"
                )
                expanded = Path(os.path.expandvars(str(raw_val)))
                candidates.append(expanded / "Frontier Developments" / "Elite Dangerous")
        except Exception:
            pass
    candidates.extend([
        home / "Saved Games" / "Frontier Developments" / "Elite Dangerous",
        home / "OneDrive" / "Saved Games" / "Frontier Developments" / "Elite Dangerous",
        home
        / ".local"
        / "share"
        / "Steam"
        / "steamapps"
        / "compatdata"
        / "359320"
        / "pfx"
        / "drive_c"
        / "users"
        / "steamuser"
        / "Saved Games"
        / "Frontier Developments"
        / "Elite Dangerous",
    ])
    for path in candidates:
        if path.exists():
            return str(path)
    return str(home / "Saved Games" / "Frontier Developments" / "Elite Dangerous")


def build_default_config() -> dict[str, Any]:
    lines: dict[str, dict[str, list[list[dict[str, str]]]]] = {
        "every": copy.deepcopy(STYLE_PRESETS["default"]["lines"]),
        "jumping": {
            "top": [[txt("Jumping to "), tok("jumping_to")]],
            "second": [[tok("ship_display"), txt(" • "), tok("jumps_left")]],
            "large_text": [[tok("ship_type"), txt(" • "), tok("fuel")]],
            "small_text": [[tok("game_mode")]],
        },
        "docked_carrier": {
            "top": [[tok("activity"), txt(" • "), tok("system")]],
            "second": [[tok("carrier_name"), txt(" • "), tok("carrier_fuel")]],
            "large_text": [[tok("carrier_name"), txt(" ("), tok("carrier_callsign"), txt(")")]],
            "small_text": [[tok("ship_display"), txt(" • "), tok("game_mode")]],
        },
        "not_in_game": {
            "top": [[txt("Main Menu")]],
            "second": [[txt("Selecting mode")]],
            "large_text": [[txt("Elite Dangerous")]],
            "small_text": [],
        },
    }

    default_large_keys: dict[str, str] = {
        "every": "big_default",
        "jumping": "big_jump",
        "interdicted": "big_interdicted",
        "combat": "big_combat",
        "on_foot": "big_onfoot",
        "srv": "big_srv",
        "fighter": "big_slf",
        "docked_carrier": "big_carrier",
        "docked": "big_docked",
        "landed": "big_landed",
        "mining": "big_mining",
        "surface_mining": "big_surface_mining",
        "exploring": "big_explore",
        "exobiology": "big_exobio",
        "supercruise": "big_supercruise",
        "normal_space": "big_flight",
        "not_in_game": "big_menu",
    }
    images: dict[str, dict[str, str]] = {
        key: {
            "large_image": default_large_keys.get(key, ""),
            "small_image": "small_ed" if key == "every" else "",
        }
        for key, _ in ACTIVITIES
    }

    return {
        "client_id": "1586645491549077637",
        "journal_dir": detect_journal_dir(),
        "update_interval": 15,
        "show_elapsed": True,
        "hide_buttons_in_menu": False,
        "show_party": True,
        "auto_start_rpc": False,
        "only_when_game_running": False,
        "start_minimized": False,
        "start_with_windows": False,
        "close_to_tray": True,
        "style_preset": "default",
        "privacy": {
            "mode": "everything",
            "hide_location": False,
            "hide_ship": False,
            "hide_commander": False,
        },
        "buttons": [
            {"enabled": False, "label": "Inara Profile", "url": ""},
            {"enabled": False, "label": "EDSM Profile", "url": ""},
        ],
        "images": images,
        "special_images": {
            "wing_small_image": "small_wing",
            "crew_small_image": "small_crew",
        },
        "toast_notifications": True,
        "sounds": {
            "enabled": True,
            "volume": 80,
            "volumes": {},
            "triggers": dict(DEFAULT_TRIGGERS),
            "events": {
                "critical": "",
                "warning": "",
                "notification": "",
                "fsd_jump": "",
                "new_system": "",
                "route_arrived": "",
                "supercruise_entry": "",
                "supercruise_exit": "",
                "docked": "",
                "undocked": "",
                "landing": "",
                "takeoff": "",
                "mission_completed": "",
                "rank_up": "",
                "carrier_jump": "",
                "game_start": "",
                "game_close": "",
            },
        },
        "carrier_webhook": {
            "enabled": True,
            "url": "",
            "owner_override": "",
            "banner_image": "",
            "preparing_color": "#E59A24",
            "arrived_color": "#43B581",
            "cancelled_color": "#E05252",
            "preparing_description": "",
            "arrived_description": "",
            "cancelled_description": "",
        },
        "lines": lines,
    }


def _deep_merge(defaults: dict[str, Any], user_data: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(defaults)
    for k, v in user_data.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result



def get_app_dir() -> Path:
    """Return folder beside the .exe when frozen with PyInstaller, else source dir."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


class ConfigManager:
    def __init__(self, path: str | Path | None = None) -> None:
        base_dir = get_app_dir()
        self.path = Path(path) if path else base_dir / CONFIG_FILENAME
        self.data: dict[str, Any] = self.load()

    def load(self) -> dict[str, Any]:
        defaults = build_default_config()
        if not self.path.exists():
            self.data = defaults
            self.save()
            return defaults
        try:
            with self.path.open("r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                return defaults
            merged = _deep_merge(defaults, raw)
            saved_jdir = str(merged.get("journal_dir", "")).strip()
            if not saved_jdir or not Path(saved_jdir).exists():
                merged["journal_dir"] = detect_journal_dir()
            return merged
        except Exception:
            return defaults

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Auto-backup previous valid config.json before replacing
        if self.path.exists() and self.path.stat().st_size > 2:
            backup_path = self.path.with_name(self.path.stem + ".backup.json")
            try:
                import shutil as _shutil
                _shutil.copy2(self.path, backup_path)
            except Exception:
                pass
        tmp_path = self.path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        tmp_path.replace(self.path)

    def reset_defaults(self) -> None:
        keep_client = self.data.get("client_id", "")
        keep_dir = self.data.get("journal_dir", detect_journal_dir())
        self.data = build_default_config()
        self.data["client_id"] = keep_client
        self.data["journal_dir"] = keep_dir
        self.save()

    def get_slot_lines(self, activity: str, slot: str) -> list[list[dict[str, str]]]:
        act_dict = self.data.get("lines", {}).get(activity, {})
        if slot in act_dict:
            return act_dict[slot]
        return []

    def set_slot_lines(
        self, activity: str, slot: str, lines: list[list[dict[str, str]]]
    ) -> None:
        self.data.setdefault("lines", {}).setdefault(activity, {})[slot] = lines

    def clear_activity_slot(self, activity: str, slot: str) -> None:
        if activity == "every":
            self.set_slot_lines("every", slot, [])
            return
        act_dict = self.data.get("lines", {}).get(activity)
        if act_dict and slot in act_dict:
            del act_dict[slot]
            if not act_dict:
                del self.data["lines"][activity]

    def get_image_key(self, activity: str, which: str) -> str:
        """Return configured asset key or URL (empty string if unset)."""
        return str(
            self.data.get("images", {}).get(activity, {}).get(which, "")
        ).strip()

    def set_image_key(self, activity: str, which: str, value: str) -> None:
        self.data.setdefault("images", {}).setdefault(activity, {})[which] = (
            value.strip()
        )

    def get_special_image_key(self, name: str) -> str:
        """Return configured status-override asset key (e.g. wing_small_image)."""
        return str(self.data.get("special_images", {}).get(name, "")).strip()

    def set_special_image_key(self, name: str, value: str) -> None:
        self.data.setdefault("special_images", {})[name] = value.strip()

    def get_sound_event(self, event_key: str) -> str:
        return str(
            self.data.get("sounds", {}).get("events", {}).get(event_key, "")
        ).strip()

    def set_sound_event(self, event_key: str, value: str) -> None:
        self.data.setdefault("sounds", {}).setdefault("events", {})[event_key] = (
            value.strip()
        )

    def get_sound_volume(self, event_key: str) -> int:
        sounds = self.data.get("sounds", {})
        vols = sounds.get("volumes", {})
        if event_key in vols:
            return max(0, min(100, int(vols[event_key])))
        return max(0, min(100, int(sounds.get("volume", 80))))

    def set_sound_volume(self, event_key: str, volume: int) -> None:
        self.data.setdefault("sounds", {}).setdefault("volumes", {})[event_key] = max(
            0, min(100, int(volume))
        )

    def is_trigger_enabled(self, trigger_key: str) -> bool:
        return bool(
            self.data.get("sounds", {})
            .get("triggers", {})
            .get(trigger_key, DEFAULT_TRIGGERS.get(trigger_key, True))
        )

    def set_trigger_enabled(self, trigger_key: str, enabled: bool) -> None:
        self.data.setdefault("sounds", {}).setdefault("triggers", {})[trigger_key] = bool(enabled)

    def resolve_image_key(self, activity: str, which: str) -> str:
        val = self.get_image_key(activity, which)
        if val:
            return val
        return self.get_image_key("every", which)

    def apply_style_preset(self, preset_key: str) -> None:
        preset = STYLE_PRESETS.get(preset_key)
        if not preset:
            return
        self.data["style_preset"] = preset_key
        self.data.setdefault("lines", {})["every"] = copy.deepcopy(preset["lines"])
        self.apply_privacy_preset(preset["privacy"])

    def apply_privacy_preset(self, mode: str) -> None:
        preset = PRIVACY_PRESETS.get(mode)
        if not preset:
            self.data.setdefault("privacy", {})["mode"] = "custom"
            return
        self.data["privacy"] = {
            "mode": mode,
            "hide_location": preset["hide_location"],
            "hide_ship": preset["hide_ship"],
            "hide_commander": preset["hide_commander"],
        }


def set_windows_startup(enabled: bool) -> tuple[bool, str]:
    """Enable or disable launching this app automatically when Windows starts."""
    import sys

    if sys.platform != "win32":
        return False, "Windows startup toggle only works on Windows."
    try:
        import winreg

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        val_name = "EDSystemPanel"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    script = Path(os.path.dirname(os.path.abspath(__file__))) / "main.py"
                    py_exe = sys.executable.replace("python.exe", "pythonw.exe")
                    if not Path(py_exe).exists():
                        py_exe = sys.executable
                    cmd = f'"{py_exe}" "{script}"'
                winreg.SetValueEx(key, val_name, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, val_name)
                except FileNotFoundError:
                    pass
        return True, "Updated Windows startup entry."
    except Exception as exc:
        return False, str(exc)
