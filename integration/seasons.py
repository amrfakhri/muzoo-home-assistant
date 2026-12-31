"""Which clothes the pet wears today, for the screens that cannot work it out themselves. The same dates and rules as in www/seasons.js; the tests compare them. No Home Assistant in here."""

from __future__ import annotations

from datetime import date, timedelta

from . import settings as choices

# First days of the feasts that move, as in seasons.js.
DATES = {
    "ramadan": "260218 270208 280128 290116 300105 301226 311216 321204 331123 341112 351101 361021",
    "eid": "260320 270309 280226 290214 300204 310124 320114 330103 331223 341212 351201 361119",
    "adha": "260527 270516 280505 290424 300413 310402 320322 330312 340301 350219 360208",
    "diwali": "261108 271029 281017 291105 301026 311114 321102 331022 341110 351030",
    "lunar": "260217 270206 280126 290213 300203 310123 320211 330131 340219 350208 360128 370215 380204 390124 400212",
}
FIRST = ("newyear", "eid", "lunar", "diwali", "easter", "halloween", "christmas", "ramadan")  # in this order when two meet


def _list(name: str) -> list[date]:
    return [date(2000 + int(d[:2]), int(d[2:4]), int(d[4:])) for d in DATES[name].split()]


def easter(year: int, east: bool) -> date:
    """Give Easter Sunday; east is the Orthodox one."""
    if east:
        d = (19 * (year % 19) + 15) % 30
        n = d + (2 * (year % 4) + 4 * (year % 7) - d + 34) % 7 + 114
        return date(year, n // 31, n % 31 + 1) + timedelta(13)
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    n = h + k - 7 * ((a + 11 * h + 22 * k) // 451) + 114
    return date(year, n // 31, n % 31 + 1)


def _times(name: str, s: dict, year: int) -> list[tuple[date, date, str]]:
    """Give every time of this feast around a year: first day, last day, clothes."""
    d, moon, years = timedelta, timedelta(s["moon"] or 0), (year - 1, year, year + 1)
    if name == "ramadan":
        return [(a + moon, b + moon - d(1), name) for a, b in zip(_list(name), _list("eid"), strict=True)]
    if name == "eid":
        return [(a + moon, a + moon + d(2), "eid") for a in _list("eid")] + [(a + moon, a + moon + d(3), "adha") for a in _list("adha")]
    if name == "lunar":
        return [(a - d(3), a + d(6), name) for a in _list(name)]
    if name == "diwali":
        return [(a - d(2), a + d(2), name) for a in _list(name)]
    if name == "easter":
        return [(e - d(7), e + d(1), name) for e in (easter(y, s["easter"] == "east") for y in years)]
    if name == "halloween":
        return [(date(y, 10, 24), date(y, 10, 31), name) for y in years]
    if name == "newyear":
        return [(date(y, 12, 31), date(y + 1, 1, 1), name) for y in years]
    return [(e - d(24), e + d(1), name) for e in (date(y, 1, 7) if s["xmas"] == "jan" else date(y, 12, 25) for y in years)]


def suit(s: dict, day: date) -> str:
    """Name what the pet wears on this day, or nothing."""
    if choices.born(s, day):
        return "birthday"
    for name in FIRST:
        if s["season"].get(name):
            for start, end, clothes in _times(name, s, day.year):
                if start <= day <= end:
                    return clothes
    return ""
