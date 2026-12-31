"""Decides when Muzoo says something, and with which feeling. No Home Assistant in here."""

from __future__ import annotations

from dataclasses import replace

from .discover import AWAY, DONE, DOORS, Item, Thing, called, cell, ends, level, low, watched
from .settings import quiet
from .words import say

OPEN = {"on", "open", "opening", "unlocked", "unlocking"}
SAFE = ("smoke", "leak")
CAPTION = {
    "door": "Oh no… the door is still open!",
    "battery": "So tired… the battery is low.",
    "smoke": "Smoke! Smoke! Check the house, now!",
    "leak": "Water! Oh no, water is leaking!",
    "washer": "Ding! The laundry is done!",
    "camera": "Ooh… who’s there?",
    "welcome": "Welcome home! I missed you!",
    "relief": "Phew! The door is closed.",
    "stuck": "I can’t move! Please help the robot.",
    "warm": "Phew… it is getting too warm in here!",
    "air": "So stuffy… please open a window.",
    "raining": "It’s raining! Please close the window.",
    "left": "Wait! Something is still on or open.",
}
FEEL = {"happy": "washer", "worried": "door", "alarmed": "smoke", "sleepy": "battery"}
SOUND = {"happy": {"tune": "washer"}, "worried": {"voice": "look"}, "alarmed": {"voice": "look"}, "sleepy": {"tune": "battery"}}  # what an own alert sounds like: a tune, or words that fit it
PLUS = ("camera", "welcome", "guard")  # these, and own alerts, need the Plus package
STARTS, STOPS = 10, 5  # watts: a machine at work, and one that is done
AGAIN = 30 * 60  # a door that is still open is mentioned once more
DANGER = 5 * 60  # smoke and water: again and again
LASTS = {"stuck": 60, "warm": 20 * 60, "air": 10 * 60}  # so long before it counts: a fridge is opened, a robot frees itself
STALE, FRESH = 1400, 1000  # ppm of CO2
RAIN = {"rainy", "pouring", "lightning-rainy", "snowy-rainy", "hail"}
DRY = 30 * 60  # a break this long, and the next rain is a new one
REST = ("door", "washer", "stuck", "warm", "air", "room", "guard")  # "Not today" is possible for these, never for smoke, water or visitors
EMPTY = 3 * 60  # nobody at home for so long: they really left
ENTRY = 60  # whoever comes home opens the door before their phone is known here
AGAINST = 5 * 60  # in an empty home: so long until the same door or sensor counts again
MUTE = 24 * 60 * 60  # a device that does not answer for so long needs somebody
ROOM = 30 * 60  # a room is too cold or too hot for so long


class Watch:
    """Follows the states. `told` holds what must be remembered over a restart."""

    def __init__(self, told: dict | None = None) -> None:
        self.told: dict = told if told is not None else {}
        self.items: list[Item] = []
        self.settings: dict = {}
        self.plus = True
        self.things: dict[str, Thing] = {}
        self.since: dict[str, float] = {}  # open, wet or on since
        self.said: dict[str, tuple[float, int]] = {}  # last time and how often
        self.power: dict[str, dict] = {}
        self.work: dict[str, str] = {}  # the last thing a machine said
        self.rang: dict[str, float] = {}
        self.dry: float | None = None  # it stopped raining at
        self.empty: float | None = None  # everybody is out since
        self.steps: list[tuple[float, dict]] = []  # what moved in an empty home, told in a minute unless somebody is back by then
        self.out: float | None = None  # the same, but it goes on until somebody is back
        self.home: bool | None = None  # somebody was at home the last time I looked

    def set(self, items: list[Item], settings: dict, things: list[Thing], now: float, since: dict[str, float] | None = None) -> None:
        """Take over a new list or new choices, and keep what is going on."""
        self.items, self.settings = [i for i in items if self.plus or i.k not in PLUS], settings
        self.things = {t.key: t for t in things}
        for item in items:
            if item.k in ("door", *SAFE):
                for key in item.keys:
                    t = self.things[key]
                    if t.state in OPEN:
                        self.since.setdefault(key, (since or {}).get(key, now))
                    elif t.state not in AWAY:
                        self.since.pop(key, None)
                        self.said.pop(key, None)
            elif item.k == "room":
                for key in item.keys:
                    self._goes(item, self.things[key], now)
            elif item.k in LASTS:
                for key in item.keys:
                    self._goes(item, self.things[key], now, (since or {}).get(key) if item.k == "stuck" else None)
            elif item.k == "washer" and item.keys:  # none while a known plug is missing, such as just after a restart
                t = self.things[item.keys[0]]
                self._power(t, now)
                if ends(t) and t.state not in AWAY:
                    self.work[t.key] = t.state

    def keys(self) -> set[str]:
        """List what has to be followed."""
        out = {k for i in self.items for k in i.keys}
        return out | {r["dev"] for r in self._mine() if r["dev"] in self.things}

    def on(self, item: Item, now: float) -> bool:
        """Tell whether it is watched, and nobody asked for peace today."""
        return watched(item, self.settings) and not self.resting(item, now)

    def resting(self, item: Item, now: float) -> bool:
        return item.k in REST and now < self.told.get("rest", {}).get(item.id, 0)

    def rest(self, key: str, until: float, now: float) -> None:
        """Be quiet about this until then. With a time in the past it is told again."""
        rest = {k: v for k, v in self.told.get("rest", {}).items() if v > now} | {key: until}
        self.told["rest"] = {k: v for k, v in rest.items() if v > now}

    def _mine(self) -> list[dict]:
        return self.settings.get("mine", []) if self.plus else []

    def _goes(self, item: Item, t: Thing, now: float, since: float | None = None) -> None:
        """Note since when something is not as it should be."""
        if t.state in AWAY:
            return
        bad = t.state == "error"
        if item.k == "room":
            n = self._celsius(t)
            if n is None:
                return
            edge = 1 if t.key in self.since else 0
            bad = n < self.settings["cold"] + edge or n > self.settings["hot"] - edge
        if item.k in ("warm", "air"):
            n = level(t.state)
            if n is None:
                return
            on = t.key in self.since
            if item.k == "warm":
                n = (n - 32) / 1.8 if t.unit == "°F" else n
                bad = n > item.limit - (1 if on else 0)  # a degree less before it is good again
            else:
                bad = n >= (FRESH if on else STALE)
        if bad:
            self.since.setdefault(t.key, since or now)
        else:
            self.since.pop(t.key, None)
            self.said.pop(t.key, None)

    def _celsius(self, t: Thing) -> float | None:
        n = level(t.state)
        return (n - 32) / 1.8 if n is not None and t.unit == "°F" else n

    def _people(self, item: Item) -> list[str]:
        """Give where everybody is. Somebody without a phone is never known, and does not count."""
        seen, ever = [self.things[k] for k in item.keys if k in self.things], self.told.setdefault("seen", {})
        for t in seen:
            if t.domain == "person" and t.state not in AWAY:
                ever[t.key] = 1
        return [t.state for t in seen if t.domain == "person" and t.key in ever]

    def _gone(self, item: Item, now: float) -> bool:
        """Tell whether the home is empty for sure: everybody is known to be out, for a few minutes."""
        people = self._people(item)
        if "home" in people or not people:
            self.out = None
        elif not any(s in AWAY for s in people):  # a phone that is lost for a moment changes nothing
            self.out = now if self.out is None else self.out
        return self.out is not None and now - self.out >= EMPTY

    def _guard(self, item: Item, t: Thing, was: str | None, now: float) -> None:
        """Something moved or opened in an empty home. The phones hear of it, also at night."""
        if not self._gone(item, now) or t.domain in ("person", "vacuum") or was in AWAY or t.state not in OPEN or was in OPEN:
            return
        door = t.domain in ("lock", "cover") or t.cls in DOORS
        if not door and any(self.things[k].domain == "vacuum" and self.things[k].state in ("cleaning", "returning") for k in item.keys if k in self.things):  # that was the robot
            return
        if now - self.rang.get(at := f"guard:{t.key}", -1e9) < AGAINST:
            return
        self.rang[at] = now
        self.steps.append((now, self._alert(item, "camera", "Something opened, and nobody is home!" if door else "Movement, and nobody is home!", self.settings["name"].get(t.key, t.name), voice="guard", away=True, at=t.key)))

    def _strangers(self, item: Item, now: float, on: bool) -> list[dict]:
        """Tell what moved a minute ago, if nobody came home since."""
        if not self._gone(item, now) or not on:
            self.steps = []
        out = [a for at, a in self.steps if now - at >= ENTRY]
        self.steps = [(at, a) for at, a in self.steps if now - at < ENTRY]
        return out

    def _silent(self, item: Item, now: float, may: bool) -> list[dict]:
        """Name what has not answered for a day, once. What is kept survives a restart, when everything is new."""
        mute, new = self.told.setdefault("mute", {}), []
        for key in [k for k in mute if k in self.things and self.things[k].state != "unavailable"]:
            del mute[key]
        for t in self.things.values():
            if t.state == "unavailable" and t.key in item.keys:
                since = mute.setdefault(t.key, [now, 0])
                if may and not since[1] and now - since[0] >= MUTE:
                    since[1] = 1
                    new.append(t)
        if not new:
            return []
        return [self._alert(item, "battery", "No answer for a day!", self._list([replace(t, name=item.where.get(t.key, t.name)) for t in new]), voice="silent", bare=True)]

    def _rooms(self, item: Item, now: float, may: bool) -> list[dict]:
        out = []
        for key in item.keys:
            if may and key in self.since and key not in self.said and now - self.since[key] >= ROOM:
                self.said[key] = (now, 1)
                t, n = self.things[key], self._celsius(self.things[key])
                name = f"{self.settings['name'].get(key) or t.area or called(t)}, {level(t.state) or 0:.0f} {t.unit}"
                out.append(self._alert(item, "door", "Too cold in here!", name, voice="room", bare=True) if n is not None and n < self.settings["cold"] + 1 else self._alert(item, "warm", "", name))
        return out

    def _list(self, things: list[Thing]) -> str:
        names = [self.settings["name"].get(t.key, t.name) for t in things]
        return say(self.settings["lang"], "{0} and {1} more", names[0], len(names) - 1) if len(names) > 2 else ", ".join(names)

    def _rain(self, item: Item, now: float, may: bool) -> list[dict]:
        sky, *panes = [self.things[k] for k in item.keys if k in self.things]
        if sky.state in AWAY:
            return []
        if sky.state not in RAIN:
            self.dry = now if self.dry is None else self.dry
            if now - self.dry >= DRY:
                self.told.pop("rain", None)  # kept over a restart
            return []
        self.dry = None
        wide = [t for t in panes if t.state in OPEN]
        if not wide or not may or "rain" in self.told:
            return []
        self.told["rain"] = 1
        return [self._alert(item, "raining", "", self._list(wide))]

    def _left(self, item: Item, now: float, on: bool) -> list[dict]:
        """Everybody went out: what is still on or open? Nobody sees a screen now, so this is for the phones."""
        seen = [self.things[k] for k in item.keys if k in self.things]
        people = self._people(item)
        if "home" in people:
            self.home, self.empty = True, None
            return []
        if not people or any(s in AWAY for s in people) or not self.home:  # not sure, or nobody was here before either
            return []
        self.empty = now if self.empty is None else self.empty
        if now - self.empty < EMPTY:
            return []
        self.home, self.empty = False, None
        still = [t for t in seen if t.domain != "person" and t.state in OPEN]
        return [self._alert(item, "left", "", self._list(still), away=True)] if on and still else []

    def _alert(self, item: Item | None, clip: str, head: str = "", detail: str = "", **more) -> dict:
        silent = bool(item and self.settings["quietOne"].get(item.id))
        lang = self.settings["lang"]
        return {"k": item.k if item else "", "id": item.id if item else "", "clip": clip, "head": say(lang, head), "detail": detail, "quiet": silent, "cap": "" if silent or "voice" in more else say(lang, CAPTION.get(clip, "")), "urgent": clip in SAFE, **more}

    def _name(self, item: Item) -> str:
        return self.settings["name"].get(item.id) or say(self.settings["lang"], self.settings["kind"].get(item.id, item.n)) if item.ask else item.n

    def _door(self, item: Item) -> dict:
        out = self._open(item)
        if item.can and self.settings["act"].get(item.id):
            out["do"] = {"key": item.keys[0], "can": item.can, "label": say(self.settings["lang"], "Lock it" if item.can == "lock" else "Close it")}
        return out

    def _open(self, item: Item) -> dict:
        if item.window:
            return self._alert(item, "door", "Window still open!", item.n, voice="look")
        if item.lock:
            return self._alert(item, "door", "Door not locked!", item.n, voice="look")
        return self._alert(item, "door", "", item.n)

    def state(self, key: str, value: str | None, now: float, clock: str) -> list[dict]:
        """Take in one change."""
        t = self.things.get(key)
        if not t:
            return []
        was, t.state = t.state, value
        if value in AWAY or value == was:
            return []
        night, out = quiet(self.settings, clock), []
        for item in self.items:
            if key not in item.keys:
                continue
            on = self.on(item, now)
            if item.k in ("door", *SAFE):
                if value in OPEN:
                    self.since.setdefault(key, now)
                else:
                    self.since.pop(key, None)
                    if self.said.pop(key, None) and item.k == "door" and on and not night:
                        same = not (item.window or item.lock)
                        out.append(self._alert(item, "relief", "" if same else "All good now!", item.n, **({} if same else {"voice": "fine"})))
            elif item.k == "washer" and ends(t):
                before, self.work[key] = self.work.get(key), value
                if value in DONE and before and before not in DONE and on and not night:  # nothing before means that it was done long ago
                    out.append(self._alert(item, "washer", "", self._name(item)))
            elif item.k == "washer":
                self._power(t, now)
            elif item.k in LASTS or item.k == "room":
                self._goes(item, t, now)
            elif item.k == "guard":
                self._guard(item, t, was, now)
            elif item.k == "camera" and on and not night and was not in ("unavailable", None) and (t.domain == "event" or value == "on") and now - self.rang.get(key, -1e9) > 30:
                self.rang[key] = now
                out.append(self._alert(item, "camera", "", item.n))
            elif item.k == "welcome" and on and not night and value == "home" and was not in AWAY:
                out.append(self._alert(item, "welcome", "", t.name))
        for rule in self._mine():
            if rule["dev"] == key and rule["to"] == value and was not in AWAY and not night:
                head = rule["text"].strip()
                out.append({"k": "mine", "clip": FEEL[rule["feel"]], "head": head or t.name, "detail": t.name if head else "", "quiet": False, "bare": True, **SOUND[rule["feel"]], "cap": "", "urgent": False})
        return out + self.tick(now, clock)

    def _power(self, t: Thing, now: float) -> None:
        w = level(t.state)
        if w is None:
            return
        w *= 1000 if t.unit == "kW" else 1
        p = self.power.setdefault(t.key, {"runs": False, "high": None, "low": None})
        p["high"] = (p["high"] if p["high"] is not None else now) if w >= STARTS else None
        p["low"] = (p["low"] if p["low"] is not None else now) if w <= STOPS else None

    def tick(self, now: float, clock: str) -> list[dict]:
        """Look at the time: what has gone on for long enough?"""
        night, out = quiet(self.settings, clock), []
        for item in self.items:
            on = self.on(item, now)
            if item.k in SAFE:
                for key in item.keys:
                    if not on or key not in self.since or (night and not self.settings["urgent"]):
                        continue
                    last = self.said.get(key)
                    if last is None or now - last[0] >= DANGER:
                        self.said[key] = (now, (last[1] if last else 0) + 1)
                        gas = self.things[key].cls in ("gas", "carbon_monoxide")
                        out.append(self._alert(item, item.k, "Dangerous gas!" if gas else "", item.n, **({"voice": "gas"} if gas else {})))
            elif item.k == "door" and on and not night:
                for key in item.keys:
                    if key not in self.since:
                        continue
                    last = self.said.get(key)
                    long = now - self.since[key] >= 60 * self.settings["wait"].get(item.id, 5)
                    if (last is None and long) or (last and last[1] == 1 and now - last[0] >= AGAIN):
                        self.said[key] = (now, (last[1] if last else 0) + 1)
                        out.append(self._door(item))
            elif item.k == "washer":
                p = self.power.get(item.id)
                if not p:
                    continue
                if not p["runs"] and p["high"] is not None and now - p["high"] >= 60:
                    p["runs"] = True
                elif p["runs"] and p["low"] is not None and now - p["low"] >= 180:
                    p["runs"] = False
                    if on and not night:
                        out.append(self._alert(item, "washer", "", self._name(item)))
            elif item.k in LASTS:
                for key in item.keys:
                    if on and not night and key in self.since and key not in self.said and now - self.since[key] >= LASTS[item.k]:
                        self.said[key] = (now, 1)
                        out.append(self._alert(item, item.k, "", self._name(item)))
            elif item.k == "raining":
                out += self._rain(item, now, on and not night)
            elif item.k == "left":
                out += self._left(item, now, on)
            elif item.k == "guard":
                out += self._strangers(item, now, on)
            elif item.k == "silent":
                out += self._silent(item, now, on and not night)
            elif item.k == "room":
                out += self._rooms(item, now, on and not night)
            elif item.k == "battery":
                out += self._cells(item, on and not night)
        return sorted(out, key=lambda a: not a["urgent"])

    def _cells(self, item: Item, may: bool) -> list[dict]:
        told, new = self.told.setdefault("batteries", {}), []
        for key in item.keys:
            t = self.things[key]
            if t.state in AWAY:
                continue
            if low(t):
                if key not in told and may:
                    told[key] = 1
                    new.append(t)
            elif t.state == "off" or (level(t.state) or 0) >= 30:  # charged or changed, not just swinging around 20
                told.pop(key, None)
        if not new:
            return []
        text = say(self.settings["lang"], "{0} and {1} more", called(new[0]), len(new) - 1) if len(new) > 1 else cell(new[0])
        return [self._alert(item, "battery", "", text)]
