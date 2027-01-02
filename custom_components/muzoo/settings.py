"""What people chose. Everything has a good starting value. No Home Assistant in here."""

from __future__ import annotations

from calendar import isleap
from datetime import date
import re

from . import doses
from .words import LANGS

# The pets and a first name for each. The same list is in setup.js.
PETS = {"fluffy": "Muzoo", "astronaut": "Nova", "cat": "Mimi", "puppy": "Biscuit", "bunny": "Momo", "panda": "Bao", "dino": "Rex", "robot": "Bip", "lantern": "Nour", "jelly": "Lulu", "dragon": "Ember", "fox": "Rowan", "owl": "Sage", "crane": "Tsuru", "shadow": "Shadow", "mira": "Mira", "radio": "Walt", "detective": "Otto", "stones": "Petra", "armour": "Hugo", "cactus": "Olive", "espresso": "Gino"}
GROWN = {"astronaut": "w", "mira": "w", "radio": "m", "detective": "m", "stones": "w", "armour": "m", "cactus": "w", "espresso": "m"}  # they speak like people: whose voice it is when nobody chose one
CLEAR = ("en", "ar")  # the languages these voices speak
FREE = ("fluffy", "astronaut", "cat", "puppy")  # the others come with the Plus package
WALLS = ("blue", "plum", "berry", "clay", "stone", "night", "hills")  # the wallpapers, and empty for the green one. The same list is in setup.js
ART = re.compile(r"art-[a-z0-9]{1,20}")  # one by an artist, see art.py
WALLS_PLUS = ("dunes", "sea", "aurora", "city")  # these come with Plus
START = {
    "lang": "",  # empty until the setup has asked: English
    "pet": "fluffy",
    "wall": "",  # the wallpaper behind the character
    "petName": "",  # what people call it, empty for the first name
    "done": False,  # the setup was finished once
    "on": {},  # device: watched or not, where it differs from the suggestion
    "kind": {},  # smart plug: what is plugged in
    "wait": {},  # door: minutes to wait
    "quietOne": {},  # device: no voice
    "gone": {},  # device: replaced by another one
    "as": {},  # device: what people say it is, where that differs
    "name": {},  # device: what people call it
    "skip": {},  # one battery or person that does not matter
    "known": {},  # device: what it was called, to name it when it is missing
    "mine": [],  # own alerts
    "act": {},  # lock or garage: a button on the alert locks or closes it
    "limit": {},  # fridge: too warm above this, in °C
    "cold": 5,  # a room is too cold below this, in °C
    "hot": 35,  # and too hot above this
    "phones": {},  # phone: gets messages
    "phoneFor": {"smoke": 1, "leak": 1, "left": 1, "camera": 1, "guard": 1, "silent": 1, "room": 1, "doses": 1},  # kind: reaches the phones
    "phoneOwn": {},  # "phone|kind": where one phone differs from the others
    "phoneLoud": True,  # smoke and water ring on a phone, also when it is silent
    "phonePic": True,  # a visitor comes with a picture of the camera at the door
    "hush": False,  # quiet until somebody switches it off
    "look": "float",  # how the pet appears on a screen that has no choice of its own yet
    "after": 2,  # and there, minutes until the screensaver
    "vol": 80,
    "cap": True,
    "calm": False,
    "h24": False,
    "f": False,
    "q": True,
    "from": "22:00",
    "to": "07:00",
    "urgent": True,
    "season": {},  # feast: the pet dresses up for it
    "moon": 0,  # Ramadan and Eid begin a day earlier or later here
    "xmas": "dec",
    "easter": "west",  # or "east", the Orthodox one
    "bday": [],  # birthdays: name and month-day
    "bye": False,  # "Good night" on the screens
    "bedLights": True,  # then all lights go off
    "bed": {},  # device: also at bedtime, or not
    "hear": True,  # a voice assistant of Home Assistant can ask the pet, by its name
    "sky": True,  # the pet reacts to the weather
    "talker": "",  # who speaks for a grown-up character: w, m, or empty for its own
    "talk": "voice",  # voice, sounds, or silent: then only smoke and leaks are heard
    "worry": True,  # the pet looks worried while something is open or wet
    "dance": False,  # and dances to music: people decide, for not every home wants that
    "greet": True,  # notices who comes home: a small movement, without words or names
    "kids": False,  # the screens offer the kids' corner
    "timer": True,  # the screens offer a timer
    "chores": {},  # to-do list: shown on the screens, and the pet is happy about what is done
    "choresAt": "",  # and reminds once a day at this time, empty for never
    "doses": [],  # medicine, feeding and the like: the pet asks until somebody says "Done"
    "morn": "",  # the pet says good morning by itself from this time on, empty for never
    "mornBy": "",  # at the first movement of this sensor, empty for at the time
    "notes": True,  # the screens can send each other a few words
    "cals": {},  # calendar: the pet reminds of what is in it
    "orders": {},  # where orders are read from: a to-do list, or a parcel tracker
    "orderWhat": False,  # the screens name what is inside, not only the shop: it may be a present
    "calBefore": 30,  # so many minutes before something starts, 0 at the start, -1 never
    "calEve": "",  # and names the day before what is on tomorrow, at this time, empty for never
    "pray": {},  # prayer: the pet prays when its time comes. Off for everybody who does not ask for it
    "prayFrom": "",  # which prayer times, empty for the first ones
    "prayQuiet": False,  # also in quiet hours, it makes no sound
    "skyFrom": "",  # which weather, empty for the first one
    "share": None,  # anonymous numbers for the makers: None until somebody answered, and only True sends any
    "nap": None,  # asleep or awake for now, whatever the quiet hours say
}
SEASONS = ("christmas", "newyear", "lunar", "ramadan", "eid", "halloween", "easter", "diwali")  # their dates are in seasons.js
DATE = re.compile(r"(0[13578]|1[02])-(0[1-9]|[12]\d|3[01])|(0[469]|11)-(0[1-9]|[12]\d|30)|02-(0[1-9]|1\d|2\d)")
PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")
TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
FEELINGS = ("happy", "worried", "alarmed", "sleepy")


def _map(value, check):
    if not isinstance(value, dict) or len(value) > 2000:
        return None
    return {str(k)[:255]: v for k, v in value.items() if check(v)}


def _number(low, high):
    return lambda v: isinstance(v, int | float) and not isinstance(v, bool) and low <= v <= high


def _flag(v):
    return isinstance(v, bool | int) and v in (0, 1)


def _mine(value):
    if not isinstance(value, list):
        return None
    out = []
    for rule in value[:50]:
        if not isinstance(rule, dict) or rule.get("feel") not in FEELINGS or not rule.get("dev"):
            continue
        out.append({"dev": str(rule["dev"])[:255], "to": str(rule.get("to", "on"))[:80], "feel": rule["feel"], "text": str(rule.get("text", ""))[:40]})
    return out


def _birthdays(value):
    if not isinstance(value, list):
        return None
    out = []
    for b in value[:30]:
        if isinstance(b, dict) and isinstance(b.get("n"), str) and b["n"].strip() and isinstance(b.get("d"), str) and DATE.fullmatch(b["d"]):
            out.append({"n": " ".join(b["n"].split())[:30], "d": b["d"]})
    return out


def clean(patch: dict) -> dict:
    """Keep the parts of a change that make sense."""
    out = {}
    for key, value in patch.items():
        if key in ("on", "quietOne", "gone", "skip", "act", "phones", "phoneFor", "phoneOwn", "bed", "chores", "cals", "orders"):
            value = _map(value, _flag)
        elif key == "as":
            value = _map(value, lambda v: v in ("door", "smoke", "leak", "camera", "washer", "stuck", "warm", "air", "room"))
        elif key == "limit":
            value = _map(value, _number(-40, 40))
        elif key == "cold":
            value = value if _number(-10, 18)(value) else None
        elif key == "hot":
            value = value if _number(20, 50)(value) else None
        elif key == "name":
            value = _map(value, lambda v: isinstance(v, str) and 0 < len(v.strip()) <= 60)
        elif key == "kind":
            value = _map(value, lambda v: isinstance(v, str) and len(v) <= 40)
        elif key == "wait":
            value = _map(value, _number(0, 240))
        elif key == "season":
            value = {k: v for k, v in (_map(value, _flag) or {}).items() if k in SEASONS} if isinstance(value, dict) else None
        elif key == "pray":
            value = {k: v for k, v in (_map(value, _flag) or {}).items() if k in PRAYERS} if isinstance(value, dict) else None
        elif key == "moon":
            value = value if type(value) is int and value in (-1, 0, 1) else None
        elif key == "xmas":
            value = value if value in ("dec", "jan") else None
        elif key == "easter":
            value = value if value in ("west", "east") else None
        elif key == "bday":
            value = _birthdays(value)
        elif key == "doses":
            value = doses.clean(value)
        elif key == "mine":
            value = _mine(value)
        elif key == "pet":
            value = value if isinstance(value, str) and value in PETS else None
        elif key == "lang":
            value = value if value in LANGS else None
        elif key == "petName":
            value = " ".join(value.split())[:20] if isinstance(value, str) else None
        elif key in ("skyFrom", "prayFrom", "mornBy"):
            value = value if isinstance(value, str) and len(value) <= 255 else None
        elif key == "look":
            value = value if value in ("card", "float", "full") else None
        elif key == "wall":
            value = value if value in ("", *WALLS, *WALLS_PLUS, "mine") or isinstance(value, str) and ART.fullmatch(value) else None
        elif key == "talker":
            value = value if value in ("", "w", "m") else None
        elif key == "talk":
            value = value if value in ("voice", "sounds", "silent") else None
        elif key == "after":
            value = value if _number(1, 120)(value) else None
        elif key == "vol":
            value = value if _number(0, 100)(value) else None
        elif key in ("done", "cap", "calm", "h24", "f", "q", "urgent", "hush", "bye", "bedLights", "hear", "sky", "worry", "greet", "dance", "kids", "timer", "prayQuiet", "phoneLoud", "phonePic", "notes", "orderWhat", "share"):
            value = bool(value) if _flag(value) else None
        elif key == "calBefore":
            value = value if type(value) is int and value in (-1, 0, 10, 30, 60) else None
        elif key in ("choresAt", "calEve", "morn"):
            value = value if isinstance(value, str) and (not value or TIME.fullmatch(value)) else None
        elif key in ("from", "to"):
            value = value if isinstance(value, str) and TIME.fullmatch(value) else None
        else:
            value = None
        if value is not None:
            out[key] = value
    return out


def gets(settings: dict, phone: str, kind: str) -> bool:
    """Tell whether this phone hears of it: what was chosen for it alone, or else what counts for all."""
    if not settings["phones"].get(phone):
        return False
    return bool(settings["phoneOwn"].get(f"{phone}|{kind}", settings["phoneLoud"] if kind == "loud" else settings["phoneFor"].get(kind, 0)))


def wall_of(settings: dict, plus: bool, photo: str = "", arts=()) -> str:
    """Give the wallpaper for the screens. One of Plus waits while there is no Plus, and "mine" and those by artists need their picture."""
    wall = settings["wall"]
    if wall.startswith("art-"):
        return wall if wall[4:] in arts else ""
    return "" if wall == "mine" and not photo or wall in (*WALLS_PLUS, "mine") and not plus else wall


def voice_of(pet: str, lang: str, talker: str) -> str:
    """Give the recordings a character speaks with, or nothing when it has none in this language."""
    if pet not in GROWN:
        return lang
    return f"{lang}_{talker or GROWN[pet]}" if lang in CLEAR else ""


def pet_name(settings: dict) -> str:
    """Give the name people chose, or the first name of their pet."""
    return settings["petName"] or PETS[settings["pet"]]


def born(settings: dict, day: date) -> list[dict]:
    """Tell whose birthday it is. In a year without 29 February it is the day before."""
    days = {day.strftime("%m-%d")}
    if "02-28" in days and not isleap(day.year):
        days.add("02-29")
    return [b for b in settings["bday"] if b["d"] in days]


def party(settings: dict, day: date, clock: str) -> list[str]:
    """Give the names to congratulate now: in the daytime, never in quiet hours."""
    return [b["n"] for b in born(settings, day)] if "09:00" <= clock < "21:00" and not quiet(settings, clock) else []


def quiet(settings: dict, clock: str) -> bool:
    """Tell whether it is quiet time at HH:MM."""
    if settings["hush"]:
        return True
    if settings["nap"]:
        return bool(settings["nap"]["on"])
    start, end = settings["from"], settings["to"]
    return bool(settings["q"]) and start != end and during(start, end, clock)


def during(start: str, end: str, clock: str) -> bool:
    """Tell whether HH:MM lies between two times, also over midnight."""
    return start <= clock < end if start < end else clock >= start or clock < end


KID = {"kid": 0, "kidFrom": "08:00", "kidTo": "19:00", "kidMin": 0}  # a screen for the children: when songs and games are allowed, and minutes a day


def kid(change: dict) -> dict:
    """Keep the parts of a change to a children's screen that make sense."""
    good = {"kid": lambda v: v in (0, 1), "kidFrom": lambda v: isinstance(v, str) and TIME.fullmatch(v), "kidTo": lambda v: isinstance(v, str) and TIME.fullmatch(v), "kidMin": lambda v: type(v) is int and v in (0, 15, 30, 60)}
    return {k: int(change[k]) if k == "kid" else change[k] for k, check in good.items() if k in change and not isinstance(change[k], list | dict) and check(change[k])}


FACTS = {"where": "", "warm": 1, "air": 1, "pray": "off"}  # for an Echo Show: which weather is outside, empty for the one of this home, whether its clock tells how warm it is, whether the weather is on the screen, and which prayer times, or "off"


def facts(change: dict) -> dict:
    """Keep the parts of a change to what the clock tells."""
    good = {k: change[k] for k in ("where", "pray") if isinstance(change.get(k), str) and len(change[k]) <= 255 and (change[k] or k == "where")}
    return good | {k: int(change[k]) for k in ("warm", "air") if _flag(change.get(k))}


def playtime(screen: dict, clock: str, corner: bool) -> dict:
    """Tell a screen whether it belongs to the children, and whether they may play now. The kids' corner comes with Plus."""
    mine = KID | {k: v for k, v in screen.items() if k in KID}
    if not corner or not mine["kid"] or not screen.get("on"):
        return {"kid": False, "play": True, "again": "", "mins": 0}
    start, end = mine["kidFrom"], mine["kidTo"]
    now = start == end or during(start, end, clock)
    return {"kid": True, "play": now, "again": "" if now else start, "mins": mine["kidMin"]}
