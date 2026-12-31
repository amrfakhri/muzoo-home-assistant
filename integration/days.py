"""What the family's calendars say: what is on today and tomorrow, and what begins soon. No Home Assistant in here."""

from __future__ import annotations

from datetime import date, datetime, timedelta

MOST = 30  # so many a screen shows for one day
AGAIN = 15 * 60  # calendars are read this often, for some of them ask a server each time
LATE = 5 * 60  # so long after the start "It's time" still makes sense


def offers(things: list) -> list:
    """List the calendars people can choose from."""
    return sorted((t for t in things if t.domain == "calendar" and not (t.hidden or t.copy)), key=lambda t: t.name.lower())


def picked(things: list, settings: dict) -> list:
    """List the ones they chose."""
    return [t for t in offers(things) if settings["cals"].get(t.key)]


def _when(value: object, zone) -> tuple[datetime, bool] | None:
    """Give the moment in the time of this home, and whether it is only a day."""
    try:
        text = str(value)
        if len(text) == 10:
            return datetime.combine(date.fromisoformat(text), datetime.min.time(), zone), True
        at = datetime.fromisoformat(text)
        return (at.astimezone(zone) if at.tzinfo else at.replace(tzinfo=zone)), False
    except ValueError:
        return None


def read(items: object, zone) -> list[dict]:
    """Read the events as Home Assistant gives them."""
    out = []
    for i in items if isinstance(items, list) else []:
        text = " ".join(str(i.get("summary") or "").split())
        start, end = _when(i.get("start"), zone), _when(i.get("end"), zone)
        if text and start:
            out.append({"t": text[:80], "start": start[0], "end": max(end[0], start[0]) if end else start[0], "all": start[1]})
    return out


def together(calendars: dict[str, list[dict]]) -> list[dict]:
    """Put the calendars in one row. What is in two of them counts once."""
    found = {(e["t"], e["start"]): e for events in calendars.values() for e in events}
    return sorted(found.values(), key=lambda e: (e["start"], not e["all"], e["t"]))


def on(events: list[dict], now: datetime) -> tuple[list[dict], list[dict]]:
    """Give what is on today and not over yet, and what begins tomorrow."""
    today, next_ = now.date(), now.date() + timedelta(days=1)
    here = [e for e in events if e["start"].date() <= today and (e["end"] > now or e["start"] >= now)]
    return sorted(here, key=lambda e: (not e["all"], e["start"])), [e for e in events if e["start"].date() == next_]


def mark(event: dict) -> str:
    """Name an event, so that it is told once. When it is moved, it is told again."""
    return f"{int(event['start'].timestamp())}|{event['t']}"


def soon(events: list[dict], before: int, now: datetime, told: dict) -> list[dict]:
    """Give what begins next and was not told yet: all that begins at the same minute. Whole days have no hour to wait for."""
    if before < 0:
        return []
    ahead = [e for e in events if not e["all"] and mark(e) not in told and (0 <= (now - e["start"]).total_seconds() < LATE if before == 0 else 0 < (e["start"] - now).total_seconds() <= before * 60)]
    return [e for e in ahead if e["start"] == ahead[0]["start"]]


def clock(at: datetime, h24: bool, am: str, pm: str) -> str:
    """Write the time the way people chose."""
    return at.strftime("%H:%M") if h24 else f"{at.hour % 12 or 12}:{at.minute:02} {am if at.hour < 12 else pm}"
