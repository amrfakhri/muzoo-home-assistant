"""The settings on an Echo Show: small pages of buttons, put together here and only drawn there. Whoever stands in front of the screen can press them, so the owner allows it first, and what protects a home is not among them."""

from __future__ import annotations

from . import chores, days, discover, orders, prayer, settings
from .words import say

ROWS, TILES = 5, 8  # what fits on one page: lines, or tiles in two columns
ALLOW, SOON = (0, 1, 10), 600  # not at all, always, or for ten minutes; and that in seconds
PETS = {"fluffy": "Fluffy", "cat": "Cat", "puppy": "Puppy", "bunny": "Bunny", "panda": "Panda", "dino": "Dino", "dragon": "Dragon", "astronaut": "Astronaut", "mira": "Mira", "detective": "Detective", "armour": "Suit of armour", "radio": "Radio", "espresso": "Espresso machine", "fox": "Fox", "owl": "Owl", "crane": "Paper crane", "stones": "Three stones", "cactus": "Cactus", "robot": "Robot", "lantern": "Lantern", "jelly": "Jelly", "shadow": "Shadow"}
LANGUAGES = {"en": "English", "de": "Deutsch", "ar": "العربية", "es": "Español", "fr": "Français", "nl": "Nederlands", "it": "Italiano", "pl": "Polski"}
TALK = {"voice": "Voice", "sounds": "Sounds only", "silent": "Silent"}
LOUD = (20, 40, 60, 80, 100)
# The kinds of alerts that can be chosen here. Smoke and leaks are missing on purpose.
KINDS = {"door": "Doors and windows", "battery": "Low batteries", "washer": "Laundry", "stuck": "Robot vacuum and mower", "camera": "Visitors", "welcome": "Welcome home", "raining": "Rain and open windows", "air": "Fresh air", "warm": "Fridge and freezer", "room": "Cold and hot rooms", "guard": "While you are away", "silent": "Devices that stop answering", "left": "When everyone leaves"}
NEEDS_PLUS = ("camera", "welcome", "guard")
DOES = {"sky": "Feel the weather", "worry": "Look worried", "greet": "Greet who comes home", "dance": "Dance to music", "timer": "Timer", "notes": "Messages between rooms", "cap": "Show what I say as text", "calm": "Less movement"}
SEASONS = {"christmas": "Christmas", "easter": "Easter", "diwali": "Diwali", "newyear": "New Year", "lunar": "Lunar New Year", "ramadan": "Ramadan", "eid": "Eid", "halloween": "Halloween"}
PRAYERS = {"fajr": "Fajr", "dhuhr": "Dhuhr", "asr": "Asr", "maghrib": "Maghrib", "isha": "Isha"}
TIMES = [f"{h:02}:{m}" for h in range(24) for m in ("00", "30")]
BEFORE = {-1: "Never", 0: "At the start", 10: "10 min", 30: "30 min", 60: "1 hour"}
PLUGS = {"Washing machine": "Washing machine", "Dryer": "Dryer", "Dishwasher": "Dishwasher", "none": "Something else"}
HOURS = {"calEve": "The evening before", "choresAt": "Remind us once a day", "morn": "Good morning"}  # what happens once a day, at a time or never
TWO = ("home", "pet", "lang", "from", "to", *HOURS)  # pages of tiles
UP = {"home": "", "vol": "talk", "from": "quiet", "to": "quiet", "season": "does", "pray": "does", "cals": "does", "todo": "does", "orders": "does", "morn": "does", "calBefore": "cals", "calEve": "cals", "choresAt": "todo", "where": "here", "near": "here"}  # what is behind "Back", the first page for all others


def _switch(id_: str, name: str, on) -> list:
    return [id_, name, "", "1" if on else "0"]


def _choice(id_: str, name: str, on) -> list:
    return [id_, name, "", "*" if on else "o"]


class Pages:
    """The pages for one screen, as the home is now."""

    def __init__(self, muzoo, screen: str) -> None:
        self.muzoo, self.screen, self.coming = muzoo, screen, False
        self.s, self.mine = muzoo.settings, settings.FACTS | muzoo.screens.get(screen, {})
        self.t = lambda text, *v: say(self.s["lang"], text, *v)

    def clock(self, at: str) -> str:
        from datetime import datetime  # noqa: PLC0415

        return days.clock(datetime.strptime(at, "%H:%M"), self.s["h24"], self.t("AM"), self.t("PM"))

    def items(self, kind: str = "") -> list:
        """What is watched and can be switched here. A plug nobody has named yet is asked about on the settings pages."""
        s = self.s
        return [
            i
            for i in self.muzoo.items
            if i.k in KINDS and (not kind or i.k == kind) and not s["gone"].get(i.id) and (self.muzoo.plus or i.k not in NEEDS_PLUS) and not (i.ask and s["kind"].get(i.id, "none") == "none")
        ]

    def plugs(self) -> list:
        """Name the smart plugs nobody has told the pet about yet."""
        return [i for i in self.muzoo.items if i.ask and not self.s["kind"].get(i.id) and not self.s["gone"].get(i.id)]

    def at(self, clock: str) -> str:
        return self.clock(clock) if clock else self.t("Never")

    def names(self, item) -> str:
        return self.s["name"].get(item.id) or item.n

    def rows(self, at: str) -> tuple[str, list[list]] | None:
        """Give the title and all lines of a page: id, name, what is chosen, and what it is: "" leads on, 1 and 0 are switches, * and o choices. None for a page that is not there."""
        s, t, muzoo = self.s, self.t, self.muzoo
        on = lambda v: t("On" if v else "Off")  # noqa: E731
        if at == "home":
            quiet = t("Quiet now") if s["hush"] else on(s["q"])
            return "Settings", [
                ["pet", t("My character"), t(PETS[s["pet"]]), ""],
                ["talk", t("Sound"), t(TALK[self.talk()]), ""],
                ["alerts", t("Alerts"), "", ""],
                ["quiet", t("Quiet hours"), quiet, ""],
                ["does", t("What I do"), "", ""],
                ["here", t("On this screen"), "", ""],
                ["lang", t("Language"), LANGUAGES[s["lang"] or "en"], ""],
                ["phone", t("On my phone"), "", ""],
            ]
        if at == "pet":
            return "My character", [_choice(k, t(PETS[k]), s["pet"] == k) for k in PETS if k in settings.FREE or k in muzoo.own]
        if at == "talk":
            return "Sound", [_choice(k, t(v), self.talk() == k) for k, v in TALK.items() if k != "voice" or muzoo.plus] + [["vol", t("Volume"), f"{round(s['vol'])} %", ""]]
        if at == "vol":
            near = min(LOUD, key=lambda v: abs(v - s["vol"]))
            return "Volume", [_choice(str(v), f"{v} %", v == near) for v in LOUD]
        if at == "alerts":
            out = [["ask:" + i.id, t("What is plugged in to {0}?", self.names(i)), "", ""] for i in self.plugs()]
            for k, name in KINDS.items():
                if have := self.items(k):
                    many = sum(discover.watched(i, s) for i in have)
                    out.append(_switch("i:" + have[0].id, t(name), many) if len(have) == 1 and have[0].members else ["k:" + k, t(name), f"{many}/{len(have)}", ""])
            return "Alerts", out
        if at.startswith("k:") and at[2:] in KINDS and (have := self.items(at[2:])):
            return KINDS[at[2:]], [_switch("i:" + i.id, self.names(i), discover.watched(i, s)) for i in have]
        if at.startswith("ask:") and (plug := next((i for i in self.plugs() if i.id == at[4:]), None)):
            return self.names(plug), [_choice(k, t(v), False) for k, v in PLUGS.items()]
        if at == "quiet":
            return "Quiet hours", [_switch("hush", t("Quiet now"), s["hush"]), _switch("q", t("Quiet hours"), s["q"]), ["from", t("From"), self.clock(s["from"]), ""], ["to", t("To"), self.clock(s["to"]), ""]]
        if at in ("from", "to"):
            return "From" if at == "from" else "To", [_choice(v, self.clock(v), s[at] == v) for v in TIMES]
        if at == "does":
            out = []
            if muzoo.plus:
                for id_, name, all_, mine in (("cals", "Calendar reminders", days.offers(muzoo.things), days.picked(muzoo.things, s)), ("todo", "Chores and praise", chores.offers(muzoo.things), chores.picked(muzoo.things, s))):
                    if all_:
                        out.append([id_, t(name), f"{len(mine)}/{len(all_)}", ""])
                if have := orders.offers(muzoo.things):
                    out.append(["orders", t("Deliveries"), f"{len(orders.picked(muzoo.things, s))}/{len(have)}", ""])
                out.append(["morn", t("Good morning"), self.at(s["morn"]), ""])
                out.append(["season", t("Seasons"), on(any(s["season"].values())), ""])
                if prayer.sources(muzoo.things):
                    out.append(["pray", t("Prayer times"), on(any(s["pray"].values())), ""])
            out += [_switch(k, t(name), s[k]) for k, name in DOES.items() if (k != "sky" or muzoo.sky is not None) and (k != "notes" or muzoo.plus)]
            return "What I do", out
        if at == "cals" and muzoo.plus and (all_ := days.offers(muzoo.things)):
            out = [_switch("c:" + c.key, c.name, s["cals"].get(c.key)) for c in all_]
            if days.picked(muzoo.things, s):
                out += [["calBefore", t("Remind us before it starts"), t(BEFORE[s["calBefore"]]), ""], ["calEve", t("The evening before"), self.at(s["calEve"]), ""]]
            return "Calendar reminders", out
        if at == "calBefore" and muzoo.plus:
            return "Remind us before it starts", [_choice(str(k), t(v), s["calBefore"] == k) for k, v in BEFORE.items()]
        if at == "todo" and muzoo.plus and (all_ := chores.offers(muzoo.things)):
            out = [_switch("d:" + c.key, c.name, s["chores"].get(c.key)) for c in all_]
            if chores.picked(muzoo.things, s):
                out.append(["choresAt", t("Remind us once a day"), self.at(s["choresAt"]), ""])
            return "Chores and praise", out
        if at == "orders" and muzoo.plus and (all_ := orders.offers(muzoo.things)):
            all_.sort(key=lambda o: not orders.likely(o))
            return "Deliveries", [_switch("o:" + o["id"], o["n"], s["orders"].get(o["id"])) for o in all_] + ([_switch("orderWhat", t("Say what is inside"), s["orderWhat"])] if orders.picked(muzoo.things, s) else [])
        if at in HOURS and muzoo.plus:
            own = [s[at]] if s[at] and s[at] not in TIMES else []  # a time typed on a phone, like 7:15
            return HOURS[at], [_choice("never", t("Never"), not s[at])] + [_choice(v, self.clock(v), s[at] == v) for v in sorted(TIMES + own)]
        if at == "season" and muzoo.plus:
            return "Seasons", [_switch(k, t(v), s["season"].get(k)) for k, v in SEASONS.items()]
        if at == "pray" and muzoo.plus and prayer.sources(muzoo.things):
            return "Prayer times", [_switch(k, t(v), s["pray"].get(k)) for k, v in PRAYERS.items()]
        if at == "here":
            out = [_switch("h24", t("24-hour clock"), s["h24"])]
            if muzoo.shows.hints(self.screen):
                out.append(["hi", t("How to play with me"), "", ""])
            if skies := discover.skies(muzoo.things):
                if len(skies) > 1:
                    out.append(["where", t("Weather"), next((w.name for w in skies if w.key == self.sky()), ""), ""])
                out.append(_switch("air", t("Weather on the screen"), self.mine["air"]))
                if muzoo.shows.face(self.screen):
                    out.append(_switch("warm", t("Temperature beside the time"), self.mine["warm"]))
            if muzoo.shows.face(self.screen) and (near := prayer.sources(muzoo.things)):
                out.append(["near", t("Next prayer beside the time"), on(self.mine["pray"] in near), ""])
            return "On this screen", out
        if at == "where" and len(skies := discover.skies(muzoo.things)) > 1:
            return "Weather", [_choice("w:" + w.key, w.name, w.key == self.sky()) for w in skies]
        if at == "near" and muzoo.shows.face(self.screen) and (near := prayer.sources(muzoo.things)):
            return "Next prayer beside the time", [_choice("off", t("Off"), self.mine["pray"] not in near)] + [_choice("p:" + k, v["n"], self.mine["pray"] == k) for k, v in near.items()]
        if at == "lang":
            return "Language", [_choice(k, v, (s["lang"] or "en") == k) for k, v in LANGUAGES.items()]
        return None

    def sky(self) -> str:
        """Which weather this screen shows."""
        if any(w.key == self.mine["where"] for w in discover.skies(self.muzoo.things)):
            return self.mine["where"]
        return found.key if (found := discover.weather(self.muzoo.things, self.s)) else ""

    def talk(self) -> str:
        return "sounds" if self.s["talk"] == "voice" and not self.muzoo.plus else self.s["talk"]

    def press(self, at: str, id_: str, value: str) -> str:
        """Do what was pressed, if the page offers it now, and give the page that comes next."""
        page = self.rows(at)
        row = next((r for r in page[1] if r[0] == id_), None) if page else None
        if not row:
            return at if page else "home"
        if not row[3]:
            return id_
        yes = value == "1"
        change, here = {}, {}
        if at == "pet":
            self.coming = id_ != self.s["pet"]  # it moves in when this page closes
            change = {"pet": id_}
        elif at == "talk":
            change = {"talk": id_}
        elif at == "vol":
            change = {"vol": int(id_)}
        elif at in ("from", "to"):
            change = {at: id_}
        elif at in HOURS:
            change = {at: "" if id_ == "never" else id_}
        elif at == "calBefore":
            change = {at: int(id_)}
        elif at in ("cals", "todo"):
            key = "cals" if at == "cals" else "chores"
            change = {key: self.s[key] | {id_[2:]: int(yes)}}
        elif at == "orders" and id_ != "orderWhat":
            change = {"orders": self.s["orders"] | {id_[2:]: int(yes)}}
        elif at.startswith("ask:"):
            change = {"kind": self.s["kind"] | {at[4:]: id_}, "on": self.s["on"] | {at[4:]: int(id_ != "none")}}
        elif at == "where":
            here = {"where": id_[2:]}
        elif at == "near":
            here = {"pray": "off" if id_ == "off" else id_[2:]}
        elif at == "lang":
            change = {"lang": id_}
        elif at in ("season", "pray"):
            change = {at: self.s[at] | {id_: int(yes)}}
        elif id_.startswith("i:"):
            item = next(i for i in self.items() if i.id == id_[2:])
            change = {"on": self.s["on"] | {item.id: int(yes)}}
            if yes and item.k in ("left", "guard") and not any(self.s["phones"].get(p) and settings.gets(self.s, p, item.k) for p in self.s["phones"]):
                change["phoneFor"] = self.s["phoneFor"] | {item.k: 1}  # as on the settings pages: both are of use on a phone only
        elif at == "here" and id_ != "h24":
            here = {id_: int(yes)}
        else:
            change = {id_: yes}
        self.muzoo.choose(change, {self.screen: here} if here else {})
        if at.startswith("ask:"):
            return "alerts"
        return UP[at] if at in ("from", "to", *HOURS) else at

    def page(self, at: str, first: int = 0, room: int = 900, weight=len) -> dict:
        """Give one page, short enough to be sent in one piece. Where one of many is chosen, the page it is on comes first."""
        if at == "phone":
            return {"k": "tune", "at": at, "t": self.t("On my phone"), "up": "home", "l": self.s["lang"] or "en", "text": self.t("Point your phone’s camera here to open all my settings.")}
        if not (found := self.rows(at)):
            at, found = "home", self.rows("home")
        title, rows = found
        title = self.t(title)
        if self.coming:
            title = self.t("{0} is on the way!", self.t(PETS[self.s["pet"]]))
        fits = TILES if at in TWO else ROWS
        if first < 0:
            first = next((i for i, r in enumerate(rows) if r[3] == "*"), 0) // fits * fits
        first = first if first < len(rows) else 0
        out = {"k": "tune", "at": at, "t": title, "up": UP.get(at, "alerts" if at.startswith(("k:", "ask:")) else "home"), "l": self.s["lang"] or "en", "two": at in TWO, "from": first, "many": len(rows)}
        for most in range(60, 6, -4):
            cut = lambda v, most=most: v if len(v) <= most else v[: most - 1].rstrip() + "…"  # noqa: E731
            out["m"] = [[r[0], cut(r[1]), cut(r[2]), r[3]] for r in rows[first : first + fits]]
            if weight(out) <= room:
                break
        return out


def locked(lang: str) -> dict:
    """Give the page for a screen that must not change anything."""
    return {"k": "tune", "at": "phone", "t": say(lang, "Settings"), "up": "", "l": lang or "en", "text": say(lang, "To change them here, allow it first: on your phone, open Muzoo, then Screens.")}
