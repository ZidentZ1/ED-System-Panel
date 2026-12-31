from __future__ import annotations

import re
import time
from typing import Any

from config_manager import ACTIVITY_LABELS, ConfigManager
from journal_watcher import GameState, format_credits, format_duration

MAX_DISCORD_STR = 128


def _clean_text(text: str) -> str:
    # Collapse repeated separators left behind when adjacent tokens are hidden/empty
    text = re.sub(r"(\s*[•|/\-]\s*){2,}", " • ", text)
    text = re.sub(r"^\s*[•|/\-]\s*", "", text)
    text = re.sub(r"\s*[•|/\-]\s*$", "", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    if len(text) > MAX_DISCORD_STR:
        text = text[: MAX_DISCORD_STR - 1].rstrip() + "…"
    return text


def get_token_values(state: GameState, privacy: dict[str, Any]) -> dict[str, str]:
    hide_loc = bool(privacy.get("hide_location", False))
    hide_ship = bool(privacy.get("hide_ship", False))
    hide_cmdr = bool(privacy.get("hide_commander", False))

    act_key = state.resolve_activity()
    act_label = ACTIVITY_LABELS.get(act_key, "In space")
    if act_key == "docked_carrier" and state.docked_on_own_carrier:
        act_label = "Aboard own fleet carrier"

    system = "Somewhere in the black" if hide_loc else (state.system or "")
    station = "" if hide_loc else (state.station or "")
    body = "" if hide_loc else (state.body or "")
    where = station or body or system

    ship_type = "" if hide_ship else (state.ship_type or "")
    ship_name = "" if hide_ship else (state.ship_name or "")
    ship_display = ship_name or ship_type

    commander = "" if hide_cmdr else (f"CMDR {state.commander}" if state.commander else "")

    fuel_str = ""
    if state.fuel_capacity > 0:
        pct = min(100, max(0, int(round(state.fuel_level / state.fuel_capacity * 100))))
        fuel_str = f"Fuel: {pct}%"
    hull_str = f"Hull: {state.hull_pct}%" if state.in_game else ""
    cargo_str = (
        f"Cargo: {state.cargo_tons}/{state.cargo_capacity}t"
        if state.cargo_capacity > 0
        else (f"Cargo: {state.cargo_tons}t" if state.cargo_tons > 0 else "")
    )

    jumping_to = "Unknown system" if hide_loc else (state.jumping_to or "")
    route_dest = "" if hide_loc else (state.route_destination or "")
    jumps_left = (
        f"{state.jumps_left} jump{'s' if state.jumps_left != 1 else ''} left"
        if state.jumps_left > 0
        else ""
    )

    carrier_name = "" if hide_ship else (state.carrier_name or "")
    carrier_callsign = "" if hide_ship else (state.carrier_callsign or "")
    carrier_fuel = f"Tritium: {state.carrier_fuel}t" if state.carrier_fuel > 0 else ""
    carrier_dest = "" if hide_loc else (state.carrier_destination or "")

    return {
        "activity": act_label,
        "system": system,
        "station": station,
        "body": body,
        "where": where,
        "star_class": f"Class {state.star_class}" if (not hide_loc and state.star_class) else "",
        "system_security": "" if hide_loc else (state.system_security or ""),
        "ship_display": ship_display,
        "ship_type": ship_type,
        "ship_name": ship_name,
        "ship_id": "" if hide_ship else (state.ship_ident or ""),
        "commander": commander,
        "game_mode": state.game_mode,
        "legal_status": state.legal_status,
        "session_jumps": f"{state.session_jumps} jump{'s' if state.session_jumps != 1 else ''}",
        "session_distance": f"{state.session_distance:,.1f} Ly",
        "session_earned": format_credits(state.session_earned),
        "session_kills": f"{state.session_kills} kill{'s' if state.session_kills != 1 else ''}",
        "session_bodies": f"{state.session_bodies} scanned",
        "session_organics": f"{state.session_organics} bio scanned",
        "session_time": format_duration(time.time() - state.session_start),
        "credits": format_credits(state.credits) if state.credits > 0 else "",
        "fuel": fuel_str,
        "hull": hull_str,
        "cargo": cargo_str,
        "shields": ("Shields up" if state.shields_up else "Shields down") if state.in_game else "",
        "jumping_to": jumping_to,
        "jumps_left": jumps_left,
        "route_destination": route_dest,
        "carrier_name": carrier_name,
        "carrier_callsign": carrier_callsign,
        "carrier_fuel": carrier_fuel,
        "carrier_destination": carrier_dest,
        "carrier_docking": {
            "all": "Open to all",
            "squadron": "Squadron only",
            "friends": "Friends only",
            "squadronfriends": "Squadron & friends",
            "none": "Closed",
        }.get((state.carrier_docking_access or "").strip().lower(), ""),
        "wing_status": f"In wing ({state.wing_count()}/4)" if state.in_wing else "Solo",
        "wing_size": f"{state.wing_count()}/4" if state.in_wing else "",
        "crew_status": (
            f"Crew ({state.crew_role or 'Guest'})"
            if state.crew_is_guest
            else (f"Multicrew host ({state.crew_count()}/3)" if state.in_multicrew else "")
        ),
        "crew_role": state.crew_role if (state.in_multicrew or state.crew_is_guest) else "",
        "crew_captain": "" if hide_cmdr else (state.crew_captain if state.crew_is_guest else ""),
    }


def render_chip_list(chips: list[dict[str, str]], token_map: dict[str, str]) -> str:
    parts: list[str] = []
    for chip in chips:
        ctype = chip.get("type", "text")
        val = str(chip.get("value", ""))
        if ctype == "token":
            parts.append(token_map.get(val, ""))
        else:
            parts.append(val)
    return _clean_text("".join(parts))


def resolve_slot_options(
    config: ConfigManager, activity: str, slot: str
) -> list[list[dict[str, str]]]:
    custom = config.get_slot_lines(activity, slot)
    if custom:
        return custom
    return config.get_slot_lines("every", slot)


def build_rpc_payload(
    config: ConfigManager, state: GameState, rotation_tick: int = 0
) -> dict[str, Any]:
    """Build a Discord-safe payload dictionary (omits empty image keys)."""
    activity = state.resolve_activity()
    privacy = config.data.get("privacy", {})
    tokens = get_token_values(state, privacy)

    def render_slot(slot: str) -> str:
        options = resolve_slot_options(config, activity, slot)
        if not options:
            return ""
        chosen = options[rotation_tick % len(options)]
        return render_chip_list(chosen, tokens)

    payload: dict[str, Any] = {}

    details = render_slot("top")
    state_line = render_slot("second")

    if not state.in_game:
        # Avoid showing "Main Menu" when Elite Dangerous is not running at all
        if not details or details.strip().lower() == "main menu":
            details = "Not in game"
        if not state_line or state_line.strip().lower() in ("waiting for launch", "selecting mode"):
            state_line = "Waiting for game launch"

    if len(details) >= 2:
        payload["details"] = details
    elif details:
        payload["details"] = f"{details} "

    if len(state_line) >= 2:
        payload["state"] = state_line

    large_image = config.resolve_image_key(activity, "large_image")
    if not state.in_game:
        large_image = config.get_image_key("every", "large_image") or large_image
    if large_image:
        payload["large_image"] = large_image
        large_text = render_slot("large_text")
        if len(large_text) >= 2:
            payload["large_text"] = large_text

    small_image = config.resolve_image_key(activity, "small_image")
    if state.in_multicrew or state.crew_is_guest:
        crew_override = config.get_special_image_key("crew_small_image")
        if crew_override:
            small_image = crew_override
    elif state.in_wing:
        wing_override = config.get_special_image_key("wing_small_image")
        if wing_override:
            small_image = wing_override
    if not state.in_game:
        small_image = ""
    if small_image:
        payload["small_image"] = small_image
        small_text = render_slot("small_text")
        if len(small_text) >= 2:
            payload["small_text"] = small_text

    if config.data.get("show_elapsed", True) and state.in_game:
        payload["start"] = int(state.session_start)

    hide_btns = bool(config.data.get("hide_buttons_in_menu", False)) and (
        not state.in_game or state.in_main_menu
    )
    buttons: list[dict[str, str]] = []
    for btn in ([] if hide_btns else config.data.get("buttons", [])[:2]):
        if (
            btn.get("enabled")
            and btn.get("label", "").strip()
            and btn.get("url", "").strip().startswith(("http://", "https://"))
        ):
            buttons.append(
                {
                    "label": btn["label"].strip()[:32],
                    "url": btn["url"].strip(),
                }
            )
    if buttons:
        payload["buttons"] = buttons

    # Discord native party_size display: e.g. "(2 of 4)" for Wing or "(2 of 3)" for Multicrew
    if config.data.get("show_party", True) and state.in_game:
        if state.in_multicrew or state.crew_is_guest:
            c_cnt = state.crew_count()
            if c_cnt >= 2:
                payload["party_size"] = [c_cnt, 3]
        elif state.in_wing:
            w_cnt = state.wing_count()
            if w_cnt >= 2:
                payload["party_size"] = [w_cnt, 4]

    # Extra metadata for GUI live preview (stripped before calling pypresence)
    payload["_preview"] = {
        "activity": activity,
        "large_text_raw": render_slot("large_text"),
        "small_text_raw": render_slot("small_text"),
        "large_image_raw": large_image,
        "small_image_raw": small_image,
    }
    return payload
