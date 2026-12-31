"""The family's to-do lists: what is open, and what somebody has just finished. No Home Assistant in here."""

from __future__ import annotations

MOST = 40  # so many a screen shows
UPDATE = 4  # the list can be ticked off from outside


def offers(things: list) -> list:
    """List the to-do lists people can choose from."""
    return sorted((t for t in things if t.domain == "todo" and not (t.hidden or t.copy) and t.can == "tick"), key=lambda t: t.name.lower())


def picked(things: list, settings: dict) -> list:
    """List the ones they chose."""
    return [t for t in offers(things) if settings["chores"].get(t.key)]


def read(items: object) -> dict[str, dict]:
    """Read a list as Home Assistant gives it: by its mark, or by its words where it has none."""
    out = {}
    for i in items if isinstance(items, list) else []:
        text = " ".join(str(i.get("summary") or "").split())
        if text:
            out[str(i.get("uid") or text)] = {"t": text[:80], "done": i.get("status") == "completed", "due": str(i.get("due") or "")[:10]}
    return out


def finished(before: dict[str, dict], now: dict[str, dict]) -> dict[str, str]:
    """Give what was open and is done now. What disappeared was perhaps only deleted, so it does not count."""
    return {k: v["t"] for k, v in now.items() if v["done"] and k in before and not before[k]["done"]}


def still(lists: dict[str, dict[str, dict]], today: str) -> list[dict]:
    """Give what is open today, the late ones first. What is due later waits for its day."""
    out = []
    for key, items in lists.items():
        for uid, i in items.items():
            if not i["done"] and i["due"] <= today:  # no date comes before every date
                out.append((not i["due"], i["due"], {"id": f"{key}|{uid}", "t": i["t"], "when": "" if not i["due"] else "today" if i["due"] == today else "late"}))
    return [x[2] for x in sorted(out, key=lambda x: x[:2])]


def remind(at: str, clock: str) -> bool:
    """Tell whether it is time for the reminder: in the half hour after the time people chose."""
    if not at:
        return False
    minutes = lambda t: int(t[:2]) * 60 + int(t[3:])  # noqa: E731
    return 0 <= minutes(clock) - minutes(at) < 30
