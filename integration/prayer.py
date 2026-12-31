"""The prayer times a home already has, from the integration "Islamic Prayer Times" or one like it. No Home Assistant in here."""

from __future__ import annotations

from datetime import datetime
import re

LATE = 4 * 60  # so long after the call the pet still begins
NAMES = {
    "fajr": ("Fajr", r"fajr|fadjr|fadschr|subuh|sabah|الفجر"),
    "dhuhr": ("Dhuhr", r"dhuhr|duhr|zuhr|dhohr|zohr|dohr|öğle|ogle|الظهر"),
    "asr": ("Asr", r"asr|ikindi|العصر"),
    "maghrib": ("Maghrib", r"maghrib|magrib|maghreb|akşam|aksam|المغرب"),
    "isha": ("Isha", r"isha|ishaa|ischa|icha|yatsı|yatsi|العشاء"),
}
NOT = re.compile(r"iqama|iqamah|jamaat|jamaah|angle|next|reminder|minutes|الإقامة|اقامة", re.I)


def which(name: str) -> str:
    """Tell which prayer a sensor means."""
    if NOT.search(name):
        return ""
    found = [k for k, (_, words) in NAMES.items() if re.search(rf"(?<![^\W_])(?:{words})(?![^\W_])", name, re.I)]
    return found[0] if len(found) == 1 else ""


def sources(things: list) -> dict[str, dict]:
    """List where prayer times come from: each with its sensors. Only those that know at least four of the five."""
    out: dict[str, dict] = {}
    for t in sorted(things, key=lambda t: t.eid):
        if t.domain != "sensor" or t.cls != "timestamp" or t.hidden or t.copy:
            continue
        if k := which(t.name) or which(t.eid.partition(".")[2]):
            box = out.setdefault(t.device or "home", {"n": t.device_name or t.name, "at": {}})
            box["at"].setdefault(k, t)
    return {k: v for k, v in out.items() if len(v["at"]) > 3}


def chosen(things: list, settings: dict) -> dict:
    """Give the sensors of the one people chose, or of the first."""
    all_ = sources(things)
    here = all_.get(settings["prayFrom"]) or next(iter(all_.values()), None)
    return here["at"] if here else {}


def listed(times: dict[str, datetime | None], now: datetime) -> str:
    """Write the times down for a clock that finds the next one by itself. Those of a sensor that has stopped are left out."""
    return ";".join(f"{k} {int(at.timestamp())}" for k, at in times.items() if at and abs((at - now).total_seconds()) < 36 * 3600)


def moment(state: str | None) -> datetime | None:
    """Read what a sensor says."""
    try:
        at = datetime.fromisoformat(state or "")
    except ValueError:
        return None
    return at if at.tzinfo else None


def due(times: dict[str, datetime | None], settings: dict, now: datetime, told: dict) -> str:
    """Tell which prayer has just begun, once a day each."""
    for k in NAMES:
        at = times.get(k)
        if at and settings["pray"].get(k) and 0 <= (now - at).total_seconds() < LATE and mark(k, at.astimezone(now.tzinfo)) not in told:
            return k
    return ""


def mark(name: str, at: datetime) -> str:
    """Name it for this day. When the time moves by a minute, it is still the same one."""
    return f"pray|{name}|{at.date().isoformat()}"
