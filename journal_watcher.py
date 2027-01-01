from __future__ import annotations

import json
import subprocess
import sys
import threading
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Official Elite Dangerous Status.json bitmask flags
FLAG_DOCKED = 1 << 0
FLAG_LANDED = 1 << 1
FLAG_SHIELDS_UP = 1 << 3
FLAG_SUPERCRUISE = 1 << 4
FLAG_HARDPOINTS = 1 << 6
FLAG_IN_WING = 1 << 7
FLAG_SCOOPING_FUEL = 1 << 11
FLAG_LOW_FUEL = 1 << 19
FLAG_OVERHEATING = 1 << 20
FLAG_IN_DANGER = 1 << 22
FLAG_BEING_INTERDICTED = 1 << 23
FLAG_IN_MAIN_SHIP = 1 << 24
FLAG_IN_FIGHTER = 1 << 25
FLAG_IN_SRV = 1 << 26
FLAG_FSD_JUMP = 1 << 30

FLAG2_ON_FOOT = 1 << 0
FLAG2_IN_TAXI = 1 << 1
FLAG2_IN_MULTICREW = 1 << 2
FLAG2_ON_FOOT_IN_STATION = 1 << 3
FLAG2_ON_FOOT_ON_PLANET = 1 << 4
FLAG2_ON_FOOT_SOCIAL = 1 << 7

SHIP_NAME_MAP: dict[str, str] = {
    "adder": "Adder",
    "anaconda": "Anaconda",
    "asp": "Asp Explorer",
    "asp_scout": "Asp Scout",
    "belugaliner": "Beluga Liner",
    "cobramkiii": "Cobra MkIII",
    "cobramkiv": "Cobra MkIV",
    "cobramkv": "Cobra MkV",
    "corsair": "Corsair",
    "cutter": "Imperial Cutter",
    "diamondback": "Diamondback Scout",
    "diamondbackxl": "Diamondback Explorer",
    "dolphin": "Dolphin",
    "eagle": "Eagle",
    "empire_courier": "Imperial Courier",
    "empire_eagle": "Imperial Eagle",
    "empire_trader": "Imperial Clipper",
    "federation_corvette": "Federal Corvette",
    "federation_dropship": "Federal Dropship",
    "federation_dropship_mkii": "Federal Assault Ship",
    "federation_gunship": "Federal Gunship",
    "ferdelance": "Fer-de-Lance",
    "hauler": "Hauler",
    "independant_trader": "Keelback",
    "krait_light": "Krait Phantom",
    "krait_mkii": "Krait MkII",
    "mamba": "Mamba",
    "mandalay": "Mandalay",
    "orca": "Orca",
    "panthermkii": "Panther Clipper MkII",
    "python": "Python",
    "python_nx": "Python MkII",
    "sidewinder": "Sidewinder",
    "type6": "Type-6 Transporter",
    "type7": "Type-7 Transporter",
    "type8": "Type-8 Transporter",
    "type9": "Type-9 Heavy",
    "type9_military": "Type-10 Defender",
    "type11": "Type-11 Prospector",
    "viper": "Viper MkIII",
    "viper_mkiv": "Viper MkIV",
    "vulture": "Vulture",
}

GAME_MODE_MAP: dict[str, str] = {
    "Open": "Open Play",
    "Solo": "Solo",
    "Group": "Private Group",
}


def format_ship_type(raw: str) -> str:
    if not raw:
        return ""
    key = raw.lower()
    if key in SHIP_NAME_MAP:
        return SHIP_NAME_MAP[key]
    return raw.replace("_", " ").title()


def format_credits(amount: int) -> str:
    if amount >= 1_000_000_000:
        return f"{amount / 1_000_000_000:.2f}B CR"
    if amount >= 1_000_000:
        return f"{amount / 1_000_000:.2f}M CR"
    return f"{amount:,} CR"


def format_duration(seconds: float) -> str:
    total = max(0, int(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m:02d}m"
    return f"{m}m {s:02d}s"


@dataclass
class GameState:
    in_game: bool = False
    in_main_menu: bool = True
    commander: str = ""
    game_mode: str = ""
    legal_status: str = "Clean"
    credits: int = 0

    system: str = ""
    station: str = ""
    station_type: str = ""
    body: str = ""
    star_pos: tuple[float, float, float] | None = None
    star_class: str = ""
    system_security: str = ""

    ship_type: str = ""
    ship_name: str = ""
    ship_ident: str = ""
    fuel_level: float = 0.0
    fuel_capacity: float = 0.0
    hull_pct: int = 100
    cargo_tons: int = 0
    cargo_capacity: int = 0

    # Status flags
    docked: bool = False
    landed: bool = False
    supercruise: bool = False
    in_srv: bool = False
    in_fighter: bool = False
    on_foot: bool = False
    in_danger: bool = False
    being_interdicted: bool = False
    scooping_fuel: bool = False
    fsd_jump: bool = False
    shields_up: bool = True
    hardpoints_deployed: bool = False

    # Route / Jump
    jumping_to: str = ""
    route_destination: str = ""
    jumps_left: int = 0

    # Personal Fleet Carrier
    carrier_name: str = ""
    carrier_callsign: str = ""
    carrier_fuel: int = 0
    carrier_destination: str = ""
    carrier_dest_body: str = ""
    carrier_docking_access: str = ""
    carrier_allow_notorious: bool | None = None
    docked_on_own_carrier: bool = False

    # Squadron Carrier (kept separate so it never overwrites personal carrier)
    sq_carrier_name: str = ""
    sq_carrier_callsign: str = ""
    sq_carrier_fuel: int = 0
    sq_carrier_destination: str = ""
    docked_on_sq_carrier: bool = False

    # Wings / Teams & Multicrew / Telepresence
    in_wing: bool = False
    wing_members: list[str] = field(default_factory=list)
    in_multicrew: bool = False
    crew_is_guest: bool = False
    crew_captain: str = ""
    crew_role: str = ""
    crew_members: list[str] = field(default_factory=list)

    # Session stats
    session_start: float = field(default_factory=time.time)
    session_jumps: int = 0
    session_distance: float = 0.0
    session_earned: int = 0
    session_kills: int = 0
    session_bodies: int = 0
    session_organics: int = 0

    # Timed activity overrides (epoch seconds)
    combat_until: float = 0.0
    interdicted_until: float = 0.0
    mining_until: float = 0.0
    surface_mining_until: float = 0.0
    exploring_until: float = 0.0
    exobiology_until: float = 0.0
    jumping_until: float = 0.0

    last_journal_file: str = ""
    last_event_ts: float = 0.0

    def wing_count(self) -> int:
        if not self.in_wing:
            return 0
        return min(4, 1 + len(self.wing_members))

    def crew_count(self) -> int:
        if not (self.in_multicrew or self.crew_is_guest):
            return 0
        if self.crew_is_guest:
            return min(3, max(2, 1 + len(self.crew_members)))
        return min(3, 1 + len(self.crew_members))

    def resolve_activity(self) -> str:
        now = time.time()
        if not self.in_game or self.in_main_menu:
            return "not_in_game"
        if self.being_interdicted or now < self.interdicted_until:
            return "interdicted"
        if self.in_danger or now < self.combat_until:
            return "combat"
        if self.fsd_jump or now < self.jumping_until:
            return "jumping"
        if now < self.exobiology_until:
            return "exobiology"
        if now < self.surface_mining_until:
            return "surface_mining"
        if self.on_foot:
            return "on_foot"
        if self.in_srv:
            return "srv"
        if self.in_fighter:
            return "fighter"
        if self.docked:
            if self.station_type == "FleetCarrier":
                return "docked_carrier"
            return "docked"
        if self.landed:
            return "landed"
        if now < self.mining_until:
            return "mining"
        if now < self.exploring_until:
            return "exploring"
        if self.supercruise:
            return "supercruise"
        return "normal_space"


def make_sample_state(activity_key: str) -> GameState:
    """Create a realistic sample state for live preview testing in the GUI."""
    st = GameState(
        in_game=activity_key != "not_in_game",
        in_main_menu=activity_key == "not_in_game",
        commander="Jameson",
        game_mode="Open Play",
        legal_status="Clean",
        credits=1_420_000_000,
        system="Shinrarta Dezhra",
        station="Jameson Memorial",
        station_type="Orbis",
        body="Founders World",
        ship_type="Mandalay",
        ship_name="Horizon Drift",
        ship_ident="EX-042",
        fuel_level=28.4,
        fuel_capacity=32.0,
        hull_pct=98,
        cargo_tons=12,
        cargo_capacity=64,
        route_destination="Colonia",
        jumps_left=14,
        jumping_to="Pleiades Sector IR-W d1-55",
        carrier_name="Starlight Anchor",
        carrier_callsign="V1X-2TY",
        carrier_fuel=840,
        carrier_destination="Sagittarius A*",
        session_start=time.time() - 7005,
        session_jumps=18,
        session_distance=1042.6,
        session_earned=14_500_000,
        session_kills=7,
        session_bodies=24,
    )
    now = time.time()
    if activity_key == "jumping":
        st.jumping_until = now + 60
        st.fsd_jump = True
    elif activity_key == "interdicted":
        st.interdicted_until = now + 60
        st.being_interdicted = True
    elif activity_key == "combat":
        st.combat_until = now + 60
        st.in_danger = True
        st.hull_pct = 74
    elif activity_key == "on_foot":
        st.on_foot = True
    elif activity_key == "srv":
        st.in_srv = True
        st.landed = True
    elif activity_key == "fighter":
        st.in_fighter = True
    elif activity_key == "multicrew":
        st.in_multicrew = True
        st.crew_is_guest = True
        st.crew_captain = "CMDR Astra"
        st.crew_role = "Gunner"
        st.crew_members = ["Nova"]
    elif activity_key == "docked_carrier":
        st.docked = True
        st.station = "Starlight Anchor (V1X-2TY)"
        st.station_type = "FleetCarrier"
        st.docked_on_own_carrier = True
    elif activity_key == "docked":
        st.docked = True
    elif activity_key == "landed":
        st.landed = True
    elif activity_key == "mining":
        st.mining_until = now + 60
        st.body = "Borann A 2 Ring B"
        st.cargo_tons = 48
    elif activity_key == "surface_mining":
        st.surface_mining_until = now + 60
        st.in_srv = True
        st.body = "Hyades Sector DB-X d1-112 2"
        st.cargo_tons = 4
    elif activity_key == "exobiology":
        st.exobiology_until = now + 90
        st.on_foot = True
        st.body = "Dryau Ausms KG-Y e3390 3 a"
    elif activity_key == "exploring":
        st.exploring_until = now + 60
        st.system = "Dryau Ausms KG-Y e3390"
        st.body = "Dryau Ausms KG-Y e3390 3"
    elif activity_key == "supercruise":
        st.supercruise = True
    elif activity_key == "normal_space":
        pass
    elif activity_key == "not_in_game":
        st.in_game = False
        st.in_main_menu = True
    return st


class JournalWatcher:
    def __init__(self, journal_dir: str) -> None:
        self.journal_dir = Path(journal_dir)
        self.state = GameState()
        self._current_file: Path | None = None
        self._file_pos: int = 0
        self._status_mtime: float = 0.0
        self._navroute_mtime: float = 0.0
        self._route_systems: list[str] = []
        self._events_lock = threading.Lock()
        self._events: list[dict[str, object]] = []
        self._emit_enabled: bool = False
        self._last_proc_check: float = 0.0
        self._proc_running_cache: bool = False
        self._carrier_backfilled: bool = False
        self._personal_carrier_id: int | None = None
        self._sq_carrier_id: int | None = None
        self._carrier_jump_pending: bool = False
        self._last_carrier_arrived_ts: float = 0.0
        self._visited_systems: set[str] = set()
        self._low_fuel_alerted: bool = False
        self._cargo_full_alerted: bool = False
        self._onfoot_danger_alerted: bool = False
        self._no_limpets_alerted: bool = False
        self._credits: int | None = None
        self._fuel_pct: float = 100.0
        self._cargo_capacity: int = 0
        self._cargo_used: int = 0

    def set_journal_dir(self, journal_dir: str) -> None:
        new_path = Path(journal_dir)
        if new_path != self.journal_dir:
            self.journal_dir = new_path
            self._current_file = None
            self._file_pos = 0
            self._status_mtime = 0.0
            self._navroute_mtime = 0.0
            self._carrier_backfilled = False

    def is_dir_valid(self) -> bool:
        return self.journal_dir.exists() and self.journal_dir.is_dir()

    def _emit(self, kind: str, **data: object) -> None:
        if not self._emit_enabled:
            return
        with self._events_lock:
            self._events.append({"kind": kind, **data})

    def pop_events(self) -> list[dict[str, object]]:
        with self._events_lock:
            if not self._events:
                return []
            out = self._events
            self._events = []
            return out

    def is_game_process_running(self, force: bool = False) -> bool:
        """Check if EliteDangerous64.exe is running on Windows (cached every 3s)."""
        now = time.time()
        if not force and (now - self._last_proc_check) < 3.0:
            return self._proc_running_cache
        self._last_proc_check = now
        if sys.platform != "win32":
            return False
        try:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            out = subprocess.check_output(
                ["tasklist", "/FI", "IMAGENAME eq EliteDangerous64.exe", "/NH"],
                creationflags=creationflags,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=2.0,
            )
            self._proc_running_cache = "elitedangerous64.exe" in out.lower()
        except Exception:
            self._proc_running_cache = False
        return self._proc_running_cache

    def poll(self) -> GameState:
        proc_running = self.is_game_process_running()
        if not self.is_dir_valid():
            self.state.in_game = proc_running
            self.state.in_main_menu = not proc_running
            return self.state

        self._poll_journal_files()
        self._poll_status_json()
        self._poll_navroute_json()
        if proc_running and not self.state.in_game:
            self.state.in_game = True
        elif sys.platform == "win32" and not proc_running and self.state.in_game:
            # Game was force-closed or crashed (no Shutdown line written to Journal)
            self.state.in_game = False
            self.state.in_main_menu = True
            self.state.in_wing = False
            self.state.wing_members.clear()
            self.state.in_multicrew = False
            self.state.crew_is_guest = False
            self.state.crew_members.clear()
            self.state.crew_captain = ""
            self.state.crew_role = ""
            self.state.docked = False
            self.state.landed = False
            self.state.supercruise = False
            self.state.on_foot = False
            self.state.in_srv = False
            self.state.in_fighter = False
            self.state.fsd_jump = False
            self.state.combat_until = 0.0
            self.state.interdicted_until = 0.0
            self.state.mining_until = 0.0
            self.state.surface_mining_until = 0.0
            self.state.exploring_until = 0.0
            self.state.exobiology_until = 0.0
            self._emit("sound", key="game_close")
        return self.state

    def _find_latest_journal(self) -> Path | None:
        try:
            logs = sorted(
                self.journal_dir.glob("Journal.*.log"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            return logs[0] if logs else None
        except Exception:
            return None

    def _backfill_carrier_stats(self) -> None:
        """Scan recent Journal logs once on startup to populate personal & squadron carrier ownership."""
        if self._carrier_backfilled:
            return
        self._carrier_backfilled = True
        try:
            logs = sorted(
                self.journal_dir.glob("Journal.*.log"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )[:15]
        except Exception:
            return

        found_personal = False
        found_sq = False
        for log_path in logs:
            if found_personal and found_sq:
                break
            try:
                lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue
            for line in reversed(lines):
                if '"CarrierStats"' not in line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                if ev.get("event") != "CarrierStats":
                    continue
                ctype = str(ev.get("CarrierType", "FleetCarrier"))
                cid = ev.get("CarrierID")
                if ctype == "SquadronCarrier":
                    if not found_sq:
                        self.state.sq_carrier_callsign = str(ev.get("Callsign", "") or self.state.sq_carrier_callsign)
                        self.state.sq_carrier_name = str(ev.get("Name", "") or self.state.sq_carrier_name)
                        if ev.get("FuelLevel") is not None:
                            self.state.sq_carrier_fuel = int(ev["FuelLevel"])
                        if isinstance(cid, int):
                            self._sq_carrier_id = cid
                        found_sq = True
                else:
                    if not found_personal:
                        self.state.carrier_callsign = str(ev.get("Callsign", "") or self.state.carrier_callsign)
                        self.state.carrier_name = str(ev.get("Name", "") or self.state.carrier_name)
                        if ev.get("FuelLevel") is not None:
                            self.state.carrier_fuel = int(ev["FuelLevel"])
                        if ev.get("DockingAccess"):
                            self.state.carrier_docking_access = str(ev["DockingAccess"])
                        if ev.get("AllowNotorious") is not None:
                            self.state.carrier_allow_notorious = bool(ev["AllowNotorious"])
                        if isinstance(cid, int):
                            self._personal_carrier_id = cid
                        found_personal = True
                if found_personal and found_sq:
                    break
        self._update_own_carrier_flag()

    def _poll_journal_files(self) -> None:
        self._backfill_carrier_stats()
        latest = self._find_latest_journal()
        if not latest:
            return
        if self._current_file != latest:
            self._current_file = latest
            self._file_pos = 0
            self.state.last_journal_file = latest.name
            # Reset per-session counters when starting a fresh log
            self.state.session_start = time.time()
            self.state.session_jumps = 0
            self.state.session_distance = 0.0
            self.state.session_earned = 0
            self.state.session_kills = 0
            self.state.session_bodies = 0

        try:
            with latest.open("r", encoding="utf-8", errors="ignore") as f:
                f.seek(self._file_pos)
                lines = f.readlines()
                self._file_pos = f.tell()
        except Exception:
            return

        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            self._handle_event(ev)
            self._emit_instant_sound_event(ev)
        if not self._emit_enabled:
            self._emit_enabled = True

    def _handle_event(self, ev: dict[str, Any]) -> None:
        etype = ev.get("event", "")
        now = time.time()
        self.state.last_event_ts = now

        if etype == "Commander":
            self.state.commander = ev.get("Name", self.state.commander)
        elif etype == "LoadGame":
            self.state.in_game = True
            self.state.in_main_menu = False
            self.state.commander = ev.get("Commander", self.state.commander)
            self.state.game_mode = GAME_MODE_MAP.get(
                ev.get("GameMode", ""), ev.get("GameMode", "")
            )
            self.state.credits = int(ev.get("Credits", self.state.credits))
            if ev.get("Ship"):
                self.state.ship_type = format_ship_type(ev["Ship"])
            self.state.ship_name = ev.get("ShipName", self.state.ship_name)
            self.state.ship_ident = ev.get("ShipIdent", self.state.ship_ident)
            if ev.get("FuelLevel") is not None:
                self.state.fuel_level = float(ev["FuelLevel"])
            if ev.get("FuelCapacity") is not None:
                self.state.fuel_capacity = float(ev["FuelCapacity"])
        elif etype == "Music":
            track = ev.get("MusicTrack", "")
            if track == "MainMenu":
                self.state.in_main_menu = True
            elif track:
                self.state.in_main_menu = False
        elif etype == "Shutdown":
            self.state.in_game = False
            self.state.in_main_menu = True
            self.state.in_wing = False
            self.state.wing_members.clear()
            self.state.in_multicrew = False
            self.state.crew_is_guest = False
            self.state.crew_members.clear()
            self.state.crew_captain = ""
            self.state.crew_role = ""
        elif etype == "Loadout":
            if ev.get("Ship"):
                self.state.ship_type = format_ship_type(ev["Ship"])
            self.state.ship_name = ev.get("ShipName", self.state.ship_name)
            self.state.ship_ident = ev.get("ShipIdent", self.state.ship_ident)
            self.state.hull_pct = int(round(float(ev.get("HullHealth", 1.0)) * 100))
            if ev.get("CargoCapacity") is not None:
                self.state.cargo_capacity = int(ev["CargoCapacity"])
            fuel_cap = ev.get("FuelCapacity", {})
            if isinstance(fuel_cap, dict) and fuel_cap.get("Main") is not None:
                self.state.fuel_capacity = float(fuel_cap["Main"])
        elif etype == "HullDamage":
            if ev.get("PlayerPilot"):
                self.state.hull_pct = int(round(float(ev.get("Health", 1.0)) * 100))
        elif etype == "Location":
            self.state.in_game = True
            self.state.in_main_menu = False
            self.state.system = ev.get("StarSystem", self.state.system)
            self.state.body = ev.get("Body", self.state.body)
            self.state.station = ev.get("StationName", "")
            self.state.station_type = ev.get("StationType", "")
            self.state.docked = bool(ev.get("Docked", False))
            if isinstance(ev.get("StarPos"), list) and len(ev["StarPos"]) == 3:
                self.state.star_pos = tuple(float(x) for x in ev["StarPos"])  # type: ignore
            sec = str(ev.get("SystemSecurity_Localised") or ev.get("SystemSecurity") or "").strip()
            if sec:
                self.state.system_security = sec
            self._update_own_carrier_flag()
        elif etype == "StartJump":
            if ev.get("JumpType") == "Hyperspace":
                self.state.jumping_to = ev.get("StarSystem", "")
                sc = str(ev.get("StarClass", "")).strip()
                if sc:
                    self.state.star_class = sc
                self.state.jumping_until = now + 45
        elif etype == "FSDJump":
            new_sys = ev.get("StarSystem", self.state.system)
            new_pos = ev.get("StarPos")
            jump_dist = float(ev.get("JumpDist", 0.0))
            if jump_dist <= 0 and isinstance(new_pos, list) and self.state.star_pos:
                jump_dist = math.dist(self.state.star_pos, tuple(float(x) for x in new_pos))
            self.state.system = new_sys
            if isinstance(new_pos, list) and len(new_pos) == 3:
                self.state.star_pos = tuple(float(x) for x in new_pos)  # type: ignore
            self.state.station = ""
            self.state.station_type = ""
            self.state.docked = False
            self.state.landed = False
            self.state.supercruise = True
            self.state.jumping_to = ""
            self.state.jumping_until = 0.0
            self.state.session_jumps += 1
            self.state.session_distance += jump_dist
            sec = str(ev.get("SystemSecurity_Localised") or ev.get("SystemSecurity") or "").strip()
            if sec:
                self.state.system_security = sec
            self._update_route_progress(new_sys)
        elif etype == "Docked":
            self.state.docked = True
            self.state.supercruise = False
            self.state.system = ev.get("StarSystem", self.state.system)
            self.state.station = ev.get("StationName", self.state.station)
            self.state.station_type = ev.get("StationType", self.state.station_type)
            self._update_own_carrier_flag()
        elif etype == "Undocked":
            self.state.docked = False
            self.state.docked_on_own_carrier = False
            self.state.station = ""
            self.state.station_type = ""
        elif etype == "Touchdown":
            self.state.landed = True
            self.state.body = ev.get("Body", self.state.body)
        elif etype == "Liftoff":
            self.state.landed = False
        elif etype == "SupercruiseEntry":
            self.state.supercruise = True
            self.state.docked = False
            self.state.landed = False
        elif etype == "SupercruiseExit":
            self.state.supercruise = False
            self.state.body = ev.get("Body", self.state.body)
        elif etype == "LaunchSRV":
            self.state.in_srv = True
        elif etype == "DockSRV":
            self.state.in_srv = False
        elif etype == "LaunchFighter":
            self.state.in_fighter = True
        elif etype == "DockFighter":
            self.state.in_fighter = False
        elif etype == "Interdicted":
            self.state.interdicted_until = now + 45
        elif etype == "UnderAttack":
            self.state.combat_until = now + 60
        elif etype == "Bounty":
            reward = int(ev.get("TotalReward", ev.get("Reward", 0)))
            self.state.session_earned += reward
            self.state.session_kills += 1
            self.state.combat_until = now + 60
        elif etype == "FactionKillBond":
            self.state.session_earned += int(ev.get("Reward", 0))
            self.state.session_kills += 1
            self.state.combat_until = now + 60
        elif etype in ("ProspectedAsteroid", "MiningRefined"):
            self.state.mining_until = now + 60
        elif etype == "MaterialCollected":
            if str(ev.get("Category", "")).lower() == "raw":
                self.state.surface_mining_until = now + 60
        elif etype == "ScanOrganic":
            if str(ev.get("ScanType", "")).lower() == "analyse":
                self.state.session_organics += 1
            self.state.exobiology_until = now + 90
        elif etype in ("Scan", "FSSDiscoveryScan", "SAAScanComplete"):
            if etype == "Scan" and ev.get("StarType"):
                self.state.star_class = str(ev.get("StarType", "")).strip()
            if etype in ("Scan", "SAAScanComplete"):
                self.state.session_bodies += 1
            self.state.exploring_until = now + 45
        elif etype == "MarketSell":
            self.state.session_earned += int(ev.get("TotalSale", 0))
        elif etype == "MissionCompleted":
            self.state.session_earned += int(ev.get("Reward", 0))
        elif etype == "CarrierStats":
            ctype = str(ev.get("CarrierType", "FleetCarrier"))
            cid = ev.get("CarrierID")
            if ctype == "SquadronCarrier":
                self.state.sq_carrier_callsign = str(ev.get("Callsign", self.state.sq_carrier_callsign))
                self.state.sq_carrier_name = str(ev.get("Name", self.state.sq_carrier_name))
                if ev.get("FuelLevel") is not None:
                    self.state.sq_carrier_fuel = int(ev["FuelLevel"])
                if isinstance(cid, int):
                    self._sq_carrier_id = cid
            else:
                self.state.carrier_callsign = str(ev.get("Callsign", self.state.carrier_callsign))
                self.state.carrier_name = str(ev.get("Name", self.state.carrier_name))
                if ev.get("FuelLevel") is not None:
                    self.state.carrier_fuel = int(ev["FuelLevel"])
                if ev.get("DockingAccess"):
                    self.state.carrier_docking_access = str(ev["DockingAccess"])
                if ev.get("AllowNotorious") is not None:
                    self.state.carrier_allow_notorious = bool(ev["AllowNotorious"])
                if isinstance(cid, int):
                    self._personal_carrier_id = cid
            self._update_own_carrier_flag()
        elif etype == "CarrierDepositFuel":
            ctype = str(ev.get("CarrierType", ""))
            cid = ev.get("CarrierID")
            is_sq = ctype == "SquadronCarrier" or (isinstance(cid, int) and cid == self._sq_carrier_id)
            if ev.get("Total") is not None:
                if is_sq:
                    self.state.sq_carrier_fuel = int(ev["Total"])
                else:
                    self.state.carrier_fuel = int(ev["Total"])
        elif etype == "CarrierJumpRequest":
            ctype = str(ev.get("CarrierType", ""))
            cid = ev.get("CarrierID")
            is_sq = ctype == "SquadronCarrier" or (isinstance(cid, int) and cid == self._sq_carrier_id)
            dest = str(ev.get("SystemName", "")).strip()
            dest_body = str(ev.get("Body", "")).strip()
            if is_sq:
                self.state.sq_carrier_destination = dest
            else:
                self.state.carrier_destination = dest
                self.state.carrier_dest_body = dest_body
                self._carrier_jump_pending = True
                self._emit(
                    "carrier_jump_request",
                    name=self.state.carrier_name,
                    callsign=self.state.carrier_callsign,
                    depart_system=self.state.system,
                    dest_system=dest,
                    departure_iso=str(ev.get("DepartureTime", "")),
                    owner=self.state.commander,
                )
                self._emit("sound", key="carrier_jump")
        elif etype == "CarrierJumpCancelled":
            ctype = str(ev.get("CarrierType", ""))
            cid = ev.get("CarrierID")
            is_sq = ctype == "SquadronCarrier" or (isinstance(cid, int) and cid == self._sq_carrier_id)
            if is_sq:
                self.state.sq_carrier_destination = ""
            else:
                self.state.carrier_destination = ""
                self.state.carrier_dest_body = ""
                self._carrier_jump_pending = False
                self._emit(
                    "carrier_jump_cancelled",
                    name=self.state.carrier_name,
                    callsign=self.state.carrier_callsign,
                    system=self.state.system,
                    owner=self.state.commander,
                )
        elif etype == "CarrierLocation":
            ctype = str(ev.get("CarrierType", ""))
            cid = ev.get("CarrierID")
            is_sq = ctype == "SquadronCarrier" or (isinstance(cid, int) and cid == self._sq_carrier_id)
            if not is_sq and self._carrier_jump_pending:
                new_sys = str(ev.get("StarSystem", self.state.carrier_destination or self.state.system)).strip()
                dest_body = self.state.carrier_dest_body
                self._carrier_jump_pending = False
                self.state.carrier_destination = ""
                self.state.carrier_dest_body = ""
                if (now - self._last_carrier_arrived_ts) >= 30.0:
                    self._last_carrier_arrived_ts = now
                    self._emit(
                        "carrier_jump_arrived",
                        name=self.state.carrier_name,
                        callsign=self.state.carrier_callsign,
                        system=new_sys,
                        body=dest_body,
                        fuel_level=self.state.carrier_fuel if self.state.carrier_fuel >= 0 else None,
                        docking_access=self.state.carrier_docking_access,
                        allow_notorious=self.state.carrier_allow_notorious,
                        owner=self.state.commander,
                    )
                    self._emit("sound", key="carrier_jump")
        elif etype == "CarrierJump":
            ctype = str(ev.get("CarrierType", ""))
            cid = ev.get("CarrierID")
            is_sq = ctype == "SquadronCarrier" or (isinstance(cid, int) and cid == self._sq_carrier_id)
            new_sys = str(ev.get("StarSystem", self.state.system)).strip()
            self.state.system = new_sys
            if ev.get("Docked"):
                self.state.docked = True
                self.state.station_type = "FleetCarrier"
                self.state.station = ev.get("StationName", self.state.station)
                self._update_own_carrier_flag()
            if not is_sq:
                self._carrier_jump_pending = False
                self.state.carrier_destination = ""
                self.state.carrier_dest_body = ""
                if (now - self._last_carrier_arrived_ts) >= 30.0:
                    self._last_carrier_arrived_ts = now
                    self._emit(
                        "carrier_jump_arrived",
                        name=self.state.carrier_name,
                        callsign=self.state.carrier_callsign,
                        system=new_sys,
                        body=str(ev.get("Body", "")),
                        fuel_level=self.state.carrier_fuel if self.state.carrier_fuel >= 0 else None,
                        docking_access=self.state.carrier_docking_access,
                        allow_notorious=self.state.carrier_allow_notorious,
                        owner=self.state.commander,
                    )
                    self._emit("sound", key="carrier_jump")
        elif etype == "NavRouteClear":
            self._route_systems = []
            self.state.route_destination = ""
            self.state.jumps_left = 0
        elif etype == "WingJoin":
            self.state.in_wing = True
            others = ev.get("Others")
            if isinstance(others, list):
                self.state.wing_members = [str(n) for n in others if n]
        elif etype == "WingAdd":
            self.state.in_wing = True
            name = str(ev.get("Name", "")).strip()
            if name and name not in self.state.wing_members:
                self.state.wing_members.append(name)
        elif etype == "WingLeave":
            self.state.in_wing = False
            self.state.wing_members.clear()
        elif etype == "JoinACrew":
            self.state.in_multicrew = True
            self.state.crew_is_guest = True
            self.state.crew_captain = str(ev.get("Captain", "")).strip()
            self.state.crew_role = "Crew"
            self.state.crew_members.clear()
        elif etype in ("QuitACrew", "EndCrewSession"):
            self.state.in_multicrew = False
            self.state.crew_is_guest = False
            self.state.crew_captain = ""
            self.state.crew_role = ""
            self.state.crew_members.clear()
        elif etype == "CrewMemberJoins":
            self.state.in_multicrew = True
            self.state.crew_is_guest = False
            crew_name = str(ev.get("Crew", "")).strip()
            if crew_name and crew_name not in self.state.crew_members:
                self.state.crew_members.append(crew_name)
        elif etype == "CrewMemberQuits":
            crew_name = str(ev.get("Crew", "")).strip()
            if crew_name in self.state.crew_members:
                self.state.crew_members.remove(crew_name)
            if not self.state.crew_members and not self.state.crew_is_guest:
                self.state.in_multicrew = False
        elif etype == "CrewMemberRoleChange":
            role = str(ev.get("Role", "")).strip()
            crew_name = str(ev.get("Crew", "")).strip()
            if role and (self.state.crew_is_guest or crew_name == self.state.commander):
                self.state.crew_role = role

    def _update_own_carrier_flag(self) -> None:
        is_fc = self.state.station_type == "FleetCarrier"
        self.state.docked_on_own_carrier = bool(
            is_fc and self.state.carrier_callsign and self.state.carrier_callsign in self.state.station
        )
        self.state.docked_on_sq_carrier = bool(
            is_fc and self.state.sq_carrier_callsign and self.state.sq_carrier_callsign in self.state.station
        )

    def _poll_status_json(self) -> None:
        status_path = self.journal_dir / "Status.json"
        if not status_path.exists():
            return
        try:
            mtime = status_path.stat().st_mtime
            if mtime == self._status_mtime:
                return
            self._status_mtime = mtime
            with status_path.open("r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
        except Exception:
            return

        flags = int(data.get("Flags", 0))
        flags2 = int(data.get("Flags2", 0))

        self.state.docked = bool(flags & FLAG_DOCKED)
        self.state.landed = bool(flags & FLAG_LANDED)
        self.state.shields_up = bool(flags & FLAG_SHIELDS_UP)
        self.state.supercruise = bool(flags & FLAG_SUPERCRUISE)
        self.state.hardpoints_deployed = bool(flags & FLAG_HARDPOINTS)
        self.state.scooping_fuel = bool(flags & FLAG_SCOOPING_FUEL)
        self.state.in_danger = bool(flags & FLAG_IN_DANGER)
        self.state.being_interdicted = bool(flags & FLAG_BEING_INTERDICTED)
        self.state.in_fighter = bool(flags & FLAG_IN_FIGHTER)
        self.state.in_srv = bool(flags & FLAG_IN_SRV)
        self.state.fsd_jump = bool(flags & FLAG_FSD_JUMP)
        if flags & FLAG_IN_WING:
            self.state.in_wing = True
        if flags2 & FLAG2_IN_MULTICREW:
            self.state.in_multicrew = True
        self.state.on_foot = bool(
            flags2
            & (
                FLAG2_ON_FOOT
                | FLAG2_ON_FOOT_IN_STATION
                | FLAG2_ON_FOOT_ON_PLANET
                | FLAG2_ON_FOOT_SOCIAL
            )
        )

        if data.get("LegalState"):
            self.state.legal_status = str(data["LegalState"])
        if data.get("Cargo") is not None:
            self.state.cargo_tons = int(data["Cargo"])
        fuel = data.get("Fuel")
        if isinstance(fuel, dict) and fuel.get("FuelMain") is not None:
            self.state.fuel_level = float(fuel["FuelMain"])

    def _poll_navroute_json(self) -> None:
        nav_path = self.journal_dir / "NavRoute.json"
        if not nav_path.exists():
            return
        try:
            mtime = nav_path.stat().st_mtime
            if mtime == self._navroute_mtime:
                return
            self._navroute_mtime = mtime
            with nav_path.open("r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
        except Exception:
            return
        route = data.get("Route")
        if isinstance(route, list) and len(route) >= 2:
            self._route_systems = [
                str(node.get("StarSystem", "")) for node in route if node.get("StarSystem")
            ]
            if self._route_systems:
                self.state.route_destination = self._route_systems[-1]
                self._update_route_progress(self.state.system)
        else:
            self._route_systems = []
            self.state.route_destination = ""
            self.state.jumps_left = 0

    def _update_route_progress(self, current_system: str) -> None:
        if not self._route_systems or not current_system:
            return
        if current_system in self._route_systems:
            idx = self._route_systems.index(current_system)
            remaining = len(self._route_systems) - 1 - idx
            self.state.jumps_left = max(0, remaining)
            if remaining == 0:
                self.state.route_destination = ""

    def _emit_instant_sound_event(self, ev: dict[str, Any]) -> None:
        etype = ev.get("event", "")
        if not etype:
            return
        if etype == "LoadGame":
            cred = ev.get("Credits")
            if isinstance(cred, (int, float)):
                self._credits = int(cred)
            self._emit("sound", key="game_start")
        elif etype == "Loadout":
            rebuy = ev.get("Rebuy")
            cap = ev.get("CargoCapacity")
            if isinstance(cap, (int, float)):
                self._cargo_capacity = int(cap)
            if isinstance(rebuy, (int, float)) and self._credits is not None and rebuy > self._credits:
                self._emit("sound", key="critical", trigger="crit_no_rebuy")
        elif etype == "FSDJump":
            sys_name = str(ev.get("StarSystem", "")).strip()
            if sys_name:
                if ev.get("Visited") is False or (
                    self._emit_enabled and sys_name not in self._visited_systems
                ):
                    self._emit("sound", key="new_system")
                self._visited_systems.add(sys_name)
                if self.state.route_destination and sys_name.lower() == self.state.route_destination.lower():
                    self._emit("sound", key="route_arrived")
        elif etype == "StartJump" and ev.get("JumpType") == "Hyperspace":
            self._emit("sound", key="fsd_jump")
            star_class = str(ev.get("StarClass", "")).strip().upper()
            if star_class and star_class not in ("K", "G", "B", "F", "O", "A", "M"):
                if self._fuel_pct < 50.0:
                    self._emit("sound", key="warning", trigger="warn_non_scoopable")
        elif etype == "SupercruiseEntry":
            self._emit("sound", key="supercruise_entry")
        elif etype == "SupercruiseExit":
            self._emit("sound", key="supercruise_exit")
        elif etype == "Docked":
            self._cargo_full_alerted = False
            self._emit("sound", key="docked")
        elif etype == "Undocked":
            self._emit("sound", key="undocked")
        elif etype == "Touchdown":
            self._emit("sound", key="landing")
        elif etype == "Liftoff":
            self._emit("sound", key="takeoff")
        elif etype == "MissionCompleted":
            self._emit("sound", key="mission_completed")
        elif etype in ("Rank", "Promotion"):
            self._emit("sound", key="rank_up")
        elif etype == "Shutdown":
            self._emit("sound", key="game_close")
        # Critical sub-triggers
        elif etype == "UnderAttack":
            self._emit("sound", key="critical", trigger="crit_attacked")
        elif etype == "HullDamage":
            self._emit("sound", key="critical", trigger="crit_hull_damage")
        elif etype == "Died":
            self._emit("sound", key="critical", trigger="crit_died")
        elif etype == "ShieldState":
            if ev.get("ShieldsUp") is False:
                self._emit("sound", key="critical", trigger="crit_shield_down")
            elif ev.get("ShieldsUp") is True:
                self._emit("sound", key="notification", trigger="notif_shield_up")
        # Warning sub-triggers
        elif etype in ("HeatWarning", "HeatDamage"):
            self._emit("sound", key="warning", trigger="warn_heat")
        elif etype == "Interdicted":
            self._emit("sound", key="warning", trigger="warn_interdicted")
        elif etype == "DockingDenied":
            self._emit("sound", key="warning", trigger="warn_docking_denied")
        elif etype == "Scanned":
            self._emit("sound", key="warning", trigger="warn_scanned")
        elif etype == "CommitCrime":
            self._emit("sound", key="warning", trigger="warn_crime")
        elif etype == "ProspectedAsteroid":
            if ev.get("MotherlodeMaterial"):
                self._emit("sound", key="notification", trigger="notif_motherlode")
        elif etype == "Scan":
            pclass = str(ev.get("PlanetClass", "")).lower()
            if any(k in pclass for k in ("earthlike", "water world", "ammonia world")):
                self._emit("sound", key="notification", trigger="notif_high_value_body")
        elif etype == "DockingGranted":
            self._emit("sound", key="notification", trigger="notif_docking_granted")
        elif etype == "ReceiveText":
            ch = str(ev.get("Channel", "")).lower()
            if ch in ("player", "wing", "squadron"):
                self._emit("sound", key="notification", trigger="notif_message")
        elif etype in ("WingJoin", "WingAdd", "CrewMemberJoins"):
            self._emit("sound", key="notification", trigger="notif_wing_crew")
        elif etype in ("Bounty", "FactionKillBond"):
            self._emit("sound", key="notification", trigger="notif_bounty")
        elif etype in ("FSSAllBodiesFound", "SAAScanComplete"):
            self._emit("sound", key="notification", trigger="notif_scan_complete")
        elif etype == "Cargo":
            count = ev.get("Count")
            if isinstance(count, (int, float)):
                self._cargo_used = int(count)
                if (
                    self._cargo_capacity > 0
                    and self._cargo_used >= self._cargo_capacity
                    and not self.state.docked
                    and not self._cargo_full_alerted
                ):
                    self._cargo_full_alerted = True
                    self._emit("sound", key="warning", trigger="warn_cargo_full")
                elif self._cargo_used < self._cargo_capacity:
                    self._cargo_full_alerted = False
