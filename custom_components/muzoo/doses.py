"""Reminders that wait for "Done": medicine, feeding a pet, anything. No Home Assistant in here."""

from __future__ import annotations

from datetime import datetime, timedelta
import re

KINDS = {"pill": "Time for medicine", "food": "Feeding time", "other": "Reminder"}
AGAIN = 10 * 60  # nobody pressed "Done": it is told again so often
CALL = 30 * 60  # and the phones hear a second time after so long
LAST = 60 * 60  # then the pet gives up, and it is on the list of what was missed
MOST, TIMES = 20, 6
TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
ID = re.compile(r"[a-z0-9]{4,12}")


def clean(value) -> list[dict] | None:
    """Keep what makes sense: a name, one to six times, and the days of the week (0 is Monday)."""
    if not isinstance(value, list):
        return None
    out, ids = [], set()
    for d in value:
        if not isinstance(d, dict) or d.get("k") not in KINDS or not isinstance(d.get("n"), str) or not (name := " ".join(d["n"].split())[:40]):
            continue
        id_, at, on = d.get("id"), d.get("at"), d.get("on")
        times = sorted({t for t in at if isinstance(t, str) and TIME.fullmatch(t)})[:TIMES] if isinstance(at, list) else []
        week = sorted({n for n in on if type(n) is int and 0 <= n <= 6}) if isinstance(on, list) else []
        if isinstance(id_, str) and ID.fullmatch(id_) and id_ not in ids and times and week:
            ids.add(id_)
            out.append({"id": id_, "n": name, "k": d["k"], "at": times, "on": week})
    return out[:MOST]


def now_due(rules: list[dict], now: datetime) -> dict[str, tuple[dict, float]]:
    """Give what began within the last hour, also over midnight: its mark, the reminder, and how long ago in seconds."""
    out = {}
    for rule in rules:
        for day in (now - timedelta(days=1), now):
            if day.weekday() not in rule["on"]:
                continue
            for at in rule["at"]:
                begun = day.replace(hour=int(at[:2]), minute=int(at[3:]), second=0, microsecond=0)
                if 0 <= (ago := now.timestamp() - begun.timestamp()) < LAST:
                    out[f"{rule['id']}|{begun:%m%d}|{at}"] = (rule, ago)
    return out


def step(rules: list[dict], log: dict[str, dict], now: datetime) -> list[tuple[str, str, dict]]:
    """Tell what has to be said now: the first time, again, again with the phones, or that nobody did it. The log is kept up to date."""
    out, t, due = [], now.timestamp(), now_due(rules, now)
    by = {r["id"]: r for r in rules}
    for mark, (rule, ago) in due.items():
        seen = log.get(mark)
        if seen is None:
            log[mark] = {"at": t - ago, "last": t, "done": 0, "call": 0}
            out.append(("first", mark, rule))
        elif not seen["done"] and t - seen["last"] >= AGAIN:
            seen["last"] = t
            out.append(("call" if ago >= CALL and not seen["call"] else "again", mark, rule))
            if ago >= CALL:
                seen["call"] = 1
    for mark, seen in list(log.items()):
        rule = by.get(mark.split("|")[0])
        if t - seen["at"] > 26 * 60 * 60 or (not seen["done"] and mark not in due and (not rule or t - seen["at"] < LAST)):  # long ago, or it was moved or removed
            log.pop(mark)
        elif not seen["done"] and mark not in due:
            seen["done"] = 2
            out.append(("missed", mark, rule))
    return out


def skip(old: list[dict], new: list[dict], log: dict[str, dict], now: datetime) -> None:
    """What people set up or move now does not begin for an hour that is over already."""
    before = now_due(old, now)
    for mark, (_, ago) in now_due(new, now).items():
        if mark not in before and mark not in log and ago >= 60:
            log[mark] = {"at": now.timestamp() - ago, "last": 0, "done": 1, "call": 0}


def kept(value) -> dict[str, dict]:
    """Read what was saved."""
    fit = lambda v: isinstance(v, dict) and all(isinstance(v.get(k), int | float) for k in ("at", "last", "done", "call"))  # noqa: E731
    return {k: v for k, v in value.items() if isinstance(k, str) and k.count("|") == 2 and fit(v)} if isinstance(value, dict) else {}
