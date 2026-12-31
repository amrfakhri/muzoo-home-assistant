"""Remembers what was told today, for whoever was out or asleep. No Home Assistant in here."""

from __future__ import annotations

DAY = 24 * 60 * 60
MOST = 60  # as many are kept
BOARD = 12  # and so many fit on a screen
KINDS = ("door", "battery", "smoke", "leak", "washer", "stuck", "camera", "welcome", "raining", "air", "warm", "left", "guard", "silent", "room", "mine", "doses", "orders")  # no timers, greetings or questions


def worth(alert: dict) -> bool:
    """Tell whether somebody may want to read it later. That a door was closed again is no news."""
    return alert.get("k") in KINDS and alert.get("k") != "doses" and alert.get("clip") != "relief"  # a reminder only when nobody did it


def today(past: list[dict], now: float) -> list[dict]:
    return [p for p in reversed(past) if 0 <= now - p["at"] < DAY]


def add(past: list[dict], now: float, kind: str, head: str, detail: str) -> list[dict]:
    """Put it on the list. The same thing again within an hour, such as smoke every five minutes, stays one line."""
    new = {"at": now, "k": kind, "t": head[:80], "d": detail[:120]}
    old = [p for p in past if now - p["at"] < DAY]
    if any(p["k"] == kind and p["t"] == new["t"] and p["d"] == new["d"] and now - p["at"] < 60 * 60 for p in old):
        return old
    return [*old, new][-MOST:]


def clean(value) -> list[dict]:
    """Read what was saved."""
    good = lambda p: isinstance(p, dict) and isinstance(p.get("at"), int | float) and all(isinstance(p.get(k), str) for k in ("k", "t", "d"))  # noqa: E731
    return [p for p in value if good(p)][-MOST:] if isinstance(value, list) else []
