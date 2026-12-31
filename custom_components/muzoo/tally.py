"""Anonymous numbers for the makers, only after somebody said yes: how far the setup got, and whether the pet is still in use. Nothing that tells one home from another is sent, so each home remembers itself what it has told. No Home Assistant in here."""

from __future__ import annotations

DAY = 86400
AGES = {"day1": 1, "day7": 7, "day30": 30}  # still in use after so many days
STEPS = ("open", "screen", "done", "alert")
REAL = ("door", "battery", "smoke", "leak", "washer", "stuck", "raining", "air", "warm", "room")  # alerts that need a device and no Plus
WORDS = (*STEPS, *AGES, "week")


def clean(saved) -> dict:
    """Read what this home remembers. since: when it said yes during its first setup, 0 when it was set up before."""
    saved = saved if isinstance(saved, dict) else {}
    number = lambda k: saved[k] if type(saved.get(k)) in (int, float) and saved[k] >= 0 else 0  # noqa: E731
    told = saved.get("told")
    return {"since": number("since"), "week": number("week"), "told": [w for w in told if w in WORDS] if isinstance(told, list) else []}


def due(mine: dict, now: float, *, screen: bool, done: bool, alert: bool, used: bool) -> list[str]:
    """Tell what is new. used: the pet is on a screen at this moment."""
    out = []
    if mine["since"]:  # else the setup was over before anybody was asked: these numbers would be wrong
        reached = {"open": True, "screen": screen, "done": done, "alert": done and alert} | {k: done and used and now - mine["since"] >= n * DAY for k, n in AGES.items()}
        out = [k for k, v in reached.items() if v and k not in mine["told"]]
    if done and used and not 0 <= now - mine["week"] < 7 * DAY:
        out.append("week")
    return out


def told(mine: dict, words: list[str], now: float) -> None:
    """Remember what arrived."""
    mine["told"] += [w for w in words if w != "week" and w not in mine["told"]]
    if "week" in words:
        mine["week"] = now
