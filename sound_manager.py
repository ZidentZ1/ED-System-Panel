"""Lightweight sound-effect manager for Elite Dangerous Discord RPC.

Zero extra pip dependencies:
- Built-in chimes are synthesized on demand using Python stdlib (wave/math/struct).
- .wav files play asynchronously via winsound on Windows.
- .mp3 / .ogg / .m4a / .flac / .wma play asynchronously via Windows MCI (winmm.dll).
"""

from __future__ import annotations

import math
import os
import struct
import sys
import threading
import time
import wave
from pathlib import Path

# 3-tier trigger checklists so users can pick exactly which sub-events fire each tier
TRIGGER_GROUPS: list[tuple[str, str, list[tuple[str, str, bool]]]] = [
    (
        "critical",
        "Critical Alert Triggers",
        [
            ("crit_attacked", "Under attack", True),
            ("crit_shield_down", "Shields down", True),
            ("crit_hull_damage", "Hull taking damage", True),
            ("crit_died", "Ship destroyed", True),
            ("crit_no_rebuy", "Insufficient credits for rebuy (on load)", True),
            ("crit_onfoot_danger", "On-foot emergency (low O₂ / health / extreme temp)", True),
        ],
    ),
    (
        "warning",
        "Warning Alert Triggers",
        [
            ("warn_heat", "Overheat warning & heat damage", True),
            ("warn_interdicted", "Interdiction", True),
            ("warn_docking_denied", "Docking denied", True),
            ("warn_low_fuel", "Low fuel (< 25%)", True),
            ("warn_non_scoopable", "Next star non-scoopable & fuel < 50%", True),
            ("warn_scanned", "Being scanned (cargo / wanted / data)", False),
            ("warn_crime", "Crime committed (fine / bounty)", True),
            ("warn_cargo_full", "Cargo hold full (in space)", True),
            ("warn_no_limpets", "Out of limpets while mining", True),
        ],
    ),
    (
        "notification",
        "Notification Triggers",
        [
            ("notif_docking_granted", "Docking granted", True),
            ("notif_shield_up", "Shields restored", True),
            ("notif_message", "Incoming DM / Wing / Squadron message", True),
            ("notif_wing_crew", "Wingmate or crew member joined", True),
            ("notif_bounty", "Bounty / combat bond awarded", False),
            ("notif_scan_complete", "System FSS / planet DSS scan complete", True),
            ("notif_high_value_body", "High-value planet scanned (ELW / WW / AW)", True),
            ("notif_motherlode", "Motherlode asteroid detected", True),
        ],
    ),
]

DEFAULT_TRIGGERS: dict[str, bool] = {
    tkey: default_on for _, _, items in TRIGGER_GROUPS for tkey, _, default_on in items
}

# Grouped sound slots shown in the Sound Effects sub-tab
SOUND_GROUPS: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "Alert Tiers (customise sub-events in Alert Triggers)",
        [
            ("critical", "Critical Alert"),
            ("warning", "Warning Alert"),
            ("notification", "Notification"),
        ],
    ),
    (
        "Flight & Navigation",
        [
            ("fsd_jump", "FSD Jump (on hyperspace jump)"),
            ("new_system", "New system discovered"),
            ("route_arrived", "Arrived at final route destination"),
            ("supercruise_entry", "Entered Supercruise"),
            ("supercruise_exit", "Exited Supercruise"),
        ],
    ),
    (
        "Docking & Planetary",
        [
            ("docked", "Docked at station / carrier"),
            ("undocked", "Undocked"),
            ("landing", "Planetary landing (touchdown)"),
            ("takeoff", "Planetary take off (liftoff)"),
        ],
    ),
    (
        "Milestones, Carrier & System",
        [
            ("mission_completed", "Mission completed"),
            ("rank_up", "Rank promoted"),
            ("carrier_jump", "Fleet Carrier jump / arrival"),
            ("game_start", "Game launched"),
            ("game_close", "Game closed"),
        ],
    ),
]

SOUND_EVENTS: list[tuple[str, str]] = [
    item for _, group in SOUND_GROUPS for item in group
]

BUILTIN_SOUNDS: dict[str, str] = {
    "builtin:critical": "Critical alarm",
    "builtin:warning": "Warning chime",
    "builtin:notify": "Soft notification",
    "builtin:chime": "Soft chime",
    "builtin:ping": "HUD ping",
    "builtin:dock": "Dock tone",
}

DEFAULT_CHIME_PRESET: dict[str, str] = {
    "critical": "builtin:critical",
    "warning": "builtin:warning",
    "notification": "builtin:notify",
    "fsd_jump": "builtin:ping",
    "new_system": "builtin:chime",
    "route_arrived": "builtin:chime",
    "supercruise_entry": "builtin:ping",
    "supercruise_exit": "builtin:ping",
    "docked": "builtin:dock",
    "undocked": "builtin:chime",
    "landing": "builtin:dock",
    "takeoff": "builtin:chime",
    "mission_completed": "builtin:chime",
    "rank_up": "builtin:chime",
    "carrier_jump": "builtin:notify",
    "game_start": "builtin:chime",
}


def _sounds_dir() -> Path:
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    d = base / "sounds"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write_tone_wav(
    path: Path,
    notes: list[tuple[float, float, float]],
    sample_rate: int = 44100,
    volume: float = 0.28,
) -> None:
    """Write a soft sine-wave chime sequence: list of (freq_hz, start_s, dur_s)."""
    total_dur = max(start + dur for _, start, dur in notes) + 0.08
    n_samples = int(sample_rate * total_dur)
    buf = [0.0] * n_samples

    for freq, start_s, dur_s in notes:
        s_idx = int(start_s * sample_rate)
        count = int(dur_s * sample_rate)
        attack = max(1, int(0.012 * sample_rate))
        for i in range(count):
            idx = s_idx + i
            if idx >= n_samples:
                break
            t = i / sample_rate
            if i < attack:
                env = i / attack
            else:
                env = math.exp(-4.0 * (i - attack) / max(1, count - attack))
            val = math.sin(2.0 * math.pi * freq * t) * 0.85 + math.sin(
                4.0 * math.pi * freq * t
            ) * 0.15
            buf[idx] += val * env * volume

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for sample in buf:
            clamped = max(-0.98, min(0.98, sample))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def ensure_builtin_wav(spec: str) -> Path | None:
    """Return path to synthesized WAV for a builtin:* spec, generating if missing."""
    name = spec.split(":", 1)[1] if ":" in spec else spec
    d = _sounds_dir()
    out = d / f"{name}.wav"
    if out.exists() and out.stat().st_size > 100:
        return out

    if name == "critical":
        _write_tone_wav(
            out,
            [(880.0, 0.0, 0.11), (660.0, 0.12, 0.11), (880.0, 0.26, 0.11), (660.0, 0.38, 0.18)],
            volume=0.30,
        )
    elif name == "warning":
        _write_tone_wav(out, [(740.0, 0.0, 0.14), (587.33, 0.17, 0.20)], volume=0.25)
    elif name == "notify":
        _write_tone_wav(out, [(659.25, 0.0, 0.16), (987.77, 0.09, 0.26)], volume=0.22)
    elif name == "chime":
        _write_tone_wav(out, [(587.33, 0.0, 0.28), (880.0, 0.11, 0.36)])
    elif name == "ping":
        _write_tone_wav(out, [(1046.5, 0.0, 0.24)], volume=0.22)
    elif name == "dock":
        _write_tone_wav(out, [(392.0, 0.0, 0.22), (523.25, 0.12, 0.38)])
    else:
        return None
    return out


def describe_sound(spec: str) -> str:
    s = (spec or "").strip()
    if not s:
        return "Off"
    if s in BUILTIN_SOUNDS:
        return f"Built-in: {BUILTIN_SOUNDS[s]}"
    return Path(s).name


class SoundManager:
    def __init__(self) -> None:
        self._last_played: dict[str, float] = {}
        self._lock = threading.Lock()
        self._mci_counter = 0

    def play(self, spec: str, event_key: str = "", cooldown: float = 1.8, volume: int = 80) -> bool:
        """Play a builtin:* chime or custom audio file asynchronously."""
        s = (spec or "").strip()
        if not s:
            return False

        now = time.time()
        if event_key:
            with self._lock:
                prev = self._last_played.get(event_key, 0.0)
                if now - prev < cooldown:
                    return False
                self._last_played[event_key] = now

        if s.startswith("builtin:"):
            wav_path = ensure_builtin_wav(s)
            if not wav_path:
                return False
            path = wav_path
        else:
            path = Path(s)
            if not path.exists() or not path.is_file():
                return False

        vol = max(0, min(100, int(volume)))
        if vol <= 0:
            return False
        t = threading.Thread(target=self._play_worker, args=(path, vol), daemon=True)
        t.start()
        return True

    def _play_worker(self, path: Path, volume: int = 80) -> None:
        ext = path.suffix.lower()
        try:
            if sys.platform == "win32":
                if ext == ".wav" and volume >= 98:
                    import winsound

                    winsound.PlaySound(
                        str(path),
                        winsound.SND_FILENAME | winsound.SND_ASYNC,
                    )
                else:
                    self._play_mci_windows(path, volume)
        except Exception:
            pass

    def _play_mci_windows(self, path: Path, volume: int = 80) -> None:
        import ctypes

        winmm = ctypes.windll.winmm
        with self._lock:
            self._mci_counter += 1
            alias = f"edrpc_sfx_{self._mci_counter}"

        p = str(path.resolve()).replace('"', "")
        mci_vol = max(0, min(1000, int(volume * 10)))
        winmm.mciSendStringW(f'open "{p}" type mpegvideo alias {alias}', None, 0, 0)
        winmm.mciSendStringW(f"setaudio {alias} volume to {mci_vol}", None, 0, 0)
        winmm.mciSendStringW(f"play {alias} wait", None, 0, 0)
        winmm.mciSendStringW(f"close {alias}", None, 0, 0)
