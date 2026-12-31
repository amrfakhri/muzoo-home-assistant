"""Timers people start on a screen. No Home Assistant in here."""

from __future__ import annotations

KINDS = {"timer": "Timer", "wash": "Laundry", "dish": "Dishwasher", "cook": "Cooking"}
MOST = 5  # so many at once
LONGEST = 240  # minutes
LATE = 60 * 60  # over while Home Assistant was off: still worth telling for so long


def clean(value) -> list[dict]:
    """Keep what makes sense of what was saved."""
    out = []
    for t in value if isinstance(value, list) else []:
        if isinstance(t, dict) and t.get("what") in KINDS and isinstance(t.get("id"), str) and all(isinstance(t.get(k), int | float) and not isinstance(t.get(k), bool) for k in ("end", "min")):
            out.append({k: t[k] for k in ("id", "what", "min", "end")})
    return out[:MOST]


def minutes(value) -> int:
    """Read a number of minutes, also from text. 0 when it makes no sense."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return 0
    return n if 1 <= n <= LONGEST else 0


def due(timers: list[dict], now: float) -> tuple[list[dict], list[dict]]:
    """Split them: what is over and has to be told, and what still runs. Long over is forgotten."""
    return [t for t in timers if now - LATE < t["end"] <= now], [t for t in timers if t["end"] > now]


def left(timers: list[dict], now: float) -> list[dict]:
    """Give the screens the seconds that are left, for their clocks may be wrong."""
    return [{"id": t["id"], "what": t["what"], "left": max(0, round(t["end"] - now, 1))} for t in sorted(timers, key=lambda t: t["end"])]
