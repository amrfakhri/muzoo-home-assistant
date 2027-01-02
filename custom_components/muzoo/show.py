"""The pet on an Echo Show that runs TECHO5. Its add-on "muzoo" draws the pet there; this side finds it, makes it a screen like any other, and hands it the news."""

from __future__ import annotations

import asyncio
import base64
from contextlib import suppress
from datetime import datetime
import io
import json
import logging
import re
import shutil
import subprocess
import time
import wave

from homeassistant.const import EVENT_STATE_CHANGED, STATE_UNAVAILABLE
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from . import days, orders, settings, tune
from .const import DOMAIN
from .words import say

LOG = logging.getLogger(__name__)
ADDON = "muzoo"
CLOCK = "muzoo-clock"  # its second add-on: the pet as the clock itself. TECHO5 lets no add-on be both that and a live picture
ENDS = "_addon_command"  # the action TECHO5 gives every device
EVENT = "esphome.techo5_addon"
LIVELY = ("rain", "storm", "snow", "wind")  # weather the pet comes out for
LOOK_AGAIN, STILL_THERE = 5 * 60, 2 * 60  # seconds: a device without the add-on, and one that has it
AT_ONCE = float("-inf")
FIRST = "echoshow-"  # how the name of such a screen begins


ROOM, PAGE = 900, 5  # the add-on takes 1024 characters at once, and shows five lines of a list


def weight(what: dict) -> int:
    return len(json.dumps(what, ensure_ascii=False, separators=(",", ":")).encode())


def is_show(screen: str) -> bool:
    return screen.startswith(FIRST)


# ---- what the add-on cannot open by itself: pictures as PNG, voices as plain sound


def picture(files: dict[str, bytes], pet: str) -> bytes:
    """Give the pet as PNG."""
    from PIL import Image  # noqa: PLC0415  comes with Home Assistant

    out = io.BytesIO()
    with Image.open(io.BytesIO(files[f"pet/{pet}.webp"])) as img:
        img.convert("RGBA").save(out, "PNG")
    return out.getvalue()


def suit(places: dict[str, dict[str, bytes]], name: str, keep: str = "") -> bool:
    """Give the clothes of a season as PNG too. Only today's and the ones that were looked at last stay."""
    from PIL import Image  # noqa: PLC0415  comes with Home Assistant

    for files in list(places.values()):
        if f"season/{name}.webp" not in files or f"season/{name}.json" not in files:
            continue
        for old in [n for n in files if n.startswith("show/suit_") and n not in (f"show/suit_{name}.png", f"show/suit_{keep}.png")]:
            del files[old]
        if f"show/suit_{name}.png" not in files:
            out = io.BytesIO()
            with Image.open(io.BytesIO(files[f"season/{name}.webp"])) as img:
                img.convert("RGBA").save(out, "PNG")
            files[f"show/suit_{name}.png"] = out.getvalue()
        return True
    return False


# An add-on before 0.17 refuses more than 40. These it never says, or only now and then
UNSAID = ("soon", "dose", "praise", "guard", "party", "suit", "room", "habit", "look", "home", "treat", "silent", "dizzy")


def voice(files: dict[str, bytes], lang: str) -> bytes:
    """Give one line that says what is inside, then the sound."""
    if not (tool := shutil.which("ffmpeg")):
        raise OSError("ffmpeg is not installed")
    about, sound = [], []
    for name, clip in json.loads(files[f"voice/{lang}.json"]).items():
        if name in UNSAID:
            continue
        done = subprocess.run([tool, "-v", "error", "-i", "pipe:0", "-ar", "24000", "-c:a", "pcm_s16le", "-f", "wav", "pipe:1"], input=base64.b64decode(clip["sound"]), capture_output=True, timeout=60, check=True)
        with wave.open(io.BytesIO(done.stdout)) as w:
            raw, channels = w.readframes(w.getnframes()), w.getnchannels()
        frames = len(raw) // channels // 2
        about.append({"name": name, "frames": frames, "channels": channels, "mouth": clip["mouth"]})
        sound.append(raw[: frames * channels * 2])
    return json.dumps(about, separators=(",", ":")).encode() + b"\n" + b"".join(sound)


def prepare(files: dict[str, bytes], pet: str, lang: str, speaks: bool, wear: str = "", who: str = "") -> None:
    """Make the picture and the voice out of a package, each only once. Like all of Plus they stay in memory, and only the ones in use."""
    who = who or lang  # the recordings of a person lie under the name of the language too, so an add-on only knows one address
    want = {f"show/{pet}.png"} if f"pet/{pet}.webp" in files else set()
    if speaks:
        want.add(f"show/{lang}.pcm")
        if files.get("show/who") == who.encode():
            want.add("show/who")
        else:
            files.pop(f"show/{lang}.pcm", None)
    if wear:
        want.add(f"show/suit_{wear}.png")
    for old in [n for n in files if n.startswith("show/") and n not in want]:
        del files[old]
    if f"pet/{pet}.webp" in files and f"show/{pet}.png" not in files:  # the voice may be in one package, the pet in another
        files[f"show/{pet}.png"] = picture(files, pet)
    if speaks and f"show/{lang}.pcm" not in files:
        try:
            files[f"show/{lang}.pcm"] = voice(files, who)
            files["show/who"] = who.encode()
        except (OSError, KeyError, ValueError, EOFError, wave.Error, subprocess.SubprocessError) as err:
            LOG.warning("The voice could not be made ready for the Echo Show, it uses its own sounds: %s", err)


def prepare_all(places: dict[str, dict[str, bytes]], pet: str, lang: str, speaks: bool, wear: str = "", who: str = "") -> None:
    for files in list(places.values()):
        prepare(files, pet, lang, speaks and f"voice/{who or lang}.json" in files, wear, who)
    if wear:
        suit(places, wear, wear)


class Show:
    """One Echo Show."""

    def __init__(self, all_, service: str) -> None:
        self.all, self.muzoo, self.hass = all_, all_.muzoo, all_.muzoo.hass
        self.service = service
        self.short = service.removesuffix(ENDS)
        self.screen = (FIRST + self.short)[:40]
        self.device, self.name = self._device()
        self.here = False
        self.over = False  # this copy has gone, after a reload another one looks after the device
        self.clock = False  # the clock add-on is there,
        self.face = False  # and chosen as the clock
        self.sought = AT_ONCE  # when it was last asked for
        self.hung: dict | None = None  # what it was told
        self.asked = 0.0  # when it was last asked, whatever it answered
        self.told: dict | None = None
        self.news: list[tuple[float, int, dict]] = []  # until when, how often it was tried, what
        self.last: tuple[float, int, dict] | None = None
        self.asks: dict[tuple, str] = {}  # what a reminder was about: "OK" there means "Done", for this screen has no other button
        self.busy: asyncio.Task | None = None
        self.moving: asyncio.Task | None = None
        self.lock = asyncio.Lock()
        self.tunes = False  # it has pages of settings: since 0.13
        self.skies = False  # it can show any weather, to try it out: since 0.12
        self.looks = False  # and everything else there is to look at: since 0.14
        self.hints = False  # it dresses by itself, and shows how to play with it: since 0.15
        self.walls = False  # it can change its wallpaper: since 0.19
        self.arts = False  # and show one by an artist: since 0.20
        self.grown = False  # it knows the grown-up characters: since 0.17
        self.sky: str | None = None  # the weather it showed last,
        self.skied = 0.0  # and when

    def _device(self) -> tuple[str, str]:
        for entry in self.hass.config_entries.async_entries("esphome"):
            for known in (entry.data.get("device_name"), entry.title):
                if known and re.sub(r"[^a-z0-9]", "_", str(known).lower()) == self.short:
                    for device in dr.async_entries_for_config_entry(dr.async_get(self.hass), entry.entry_id):
                        if not device.via_device_id:
                            return device.id, device.name_by_user or device.name or entry.title
        return "", self.short.replace("_", " ").title()

    async def call(self, command: str, data: dict, addon: str = ADDON) -> str:
        """Ask the add-on, and give its answer."""
        text = json.dumps({"data": json.dumps(data, ensure_ascii=False, separators=(",", ":"))}, ensure_ascii=False)
        async with asyncio.timeout(12):
            got = await self.hass.services.async_call("esphome", self.service, {"addon": addon, "command": command, "args": text}, blocking=True, return_response=True)
        return str((got or {}).get("text", ""))

    def state(self) -> dict:
        """What this screen needs to know, all of it short."""
        now = self.muzoo.public(self.screen)
        out = {k: now[k] for k in ("lang", "pet", "talk", "vol", "quiet", "mood")} | {"on": bool(now["on"] and now["done"]), "name": str(now["name"])[:40], "cap": bool(now["cap"]), "h24": bool(now["h24"]), "card": now["look"] != "full" and not self.face}  # never over its own clock
        if now["wall"].startswith("art-"):
            if self.arts:
                with suppress(NoURLAvailableError):
                    out |= {"wall": now["wall"], "art": get_url(self.hass, allow_cloud=False, prefer_external=False) + now["photo"]}
        elif self.walls and now["wall"]:
            out["wall"] = now["wall"] + ("-" + self.muzoo.photo_mark if now["wall"] == "mine" else "")
        if now["pet"] in settings.GROWN:
            if self.grown:
                out["whose"] = now["talker"] or settings.GROWN[now["pet"]]
                if not settings.voice_of(now["pet"], now["lang"], now["talker"]) and out["talk"] == "voice":
                    out["talk"] = "sounds"  # not in this language
            else:  # an older add-on cannot draw it
                out["pet"] = "fluffy"
        out["tz"] = int(dt_util.now().utcoffset().total_seconds() // 60)
        out |= {k: v for k, v in self.muzoo.facts(self.screen).items() if k != "pray"}
        out["plus"] = out["den"] = ""  # where the voices are, and where this pet is when it was opened by a key
        if self.muzoo.plus or self.muzoo.own:
            with suppress(NoURLAvailableError):
                here = get_url(self.hass, allow_cloud=False, prefer_external=False)
                out["plus"] = self.muzoo.plus and here + self.muzoo.plus
                out["den"] = (den := self.muzoo.own.get(now["pet"] if self.grown or now["pet"] not in settings.GROWN else "fluffy", "")) and here + den
        out["wear"] = self.muzoo.wears() if self.hints else ""  # the clothes of today
        out["timer"] = bool(now["timer"])
        out["past"] = not now["quiet"] and not self.muzoo.screens.get(self.screen, {}).get("kid")  # the button stays, also on a calm day
        out["notes"] = "send" in now["asks"]
        if "orders" in now["asks"]:
            out["orders"] = True
        out["tune"] = not self.muzoo.screens.get(self.screen, {}).get("kid")  # always there: where it is not allowed, the page says how to allow it
        out["timers"] = ";".join(f"{t['id']} {t['what']} {t['end']:.1f}" for t in sorted(self.muzoo.timers, key=lambda t: t["end"]))
        return out

    async def tell(self, always: bool = False) -> None:
        """Bring it up to date. The first answer makes it a screen of this home."""
        async with self.lock:
            if self.over:
                return
            now = self.state()
            if self.here and not always and now == self.told:
                if self.clock:  # its line may have changed
                    await self._clock(now, False)
                return
            self.asked = time.monotonic()
            if now["on"] and (now["plus"] or now["den"]):
                try:
                    await self.hass.async_add_executor_job(prepare_all, self.muzoo.licence.places(), now["pet"], now["lang"], now["talk"] == "voice", now["wear"], settings.voice_of(now["pet"], now["lang"], now.get("whose", "")))
                except (OSError, KeyError, ValueError) as err:
                    LOG.warning("The character could not be made ready for the Echo Show: %s", err)
            try:
                answer = await self.call("state", now | {"at": time.time()})  # its clock may be wrong
                have = int((said := json.loads(answer))["have"])
                now_ = tuple(int(n) for n in re.findall(r"\d+", str(said.get("version", "")))[:2])
                self.skies, self.looks = now_ >= (0, 12), now_ >= (0, 14)
                self.tunes, self.hints = now_ >= (0, 13), now_ >= (0, 15)
                self.grown, self.walls, self.arts = now_ >= (0, 17), now_ >= (0, 19), now_ >= (0, 20)
            except (HomeAssistantError, TimeoutError, ValueError, KeyError, TypeError) as err:
                LOG.debug("%s shows no character: %s", self.service, err)
                self.leave()
                return
            if self.over:
                return
            self.told = now
            await self._clock(now, always)
            if self.over:  # it went while it was asking: it must not sign in again
                return
            if not self.here or self.screen not in self.muzoo.screens:  # new, or forgotten in the settings
                self.here = True
                self.muzoo.join(self.screen, self.name, self.send)
                if self.state() != now:
                    self.hass.async_create_task(self.tell())
            elif self.state() != now:  # it has become the clock, or is it no more
                self.hass.async_create_task(self.tell())
            if now["on"] and not self.muzoo.screens.get(self.screen, {}).get("home") and not (self.moving and not self.moving.done()):
                self.moving = self.hass.async_create_background_task(self.move(have), "the pet moves in")

    async def _clock(self, now: dict, always: bool) -> None:
        """Tell the clock add-on the same, where there is one. Where there is none it is asked for now and then."""
        said = {k: v for k, v in now.items() if k != "card"} | {"pray": self.muzoo.facts(self.screen)["pray"]}
        if self.clock:
            if not always and said == self.hung:
                return
        elif time.monotonic() - self.sought < LOOK_AGAIN:
            return
        self.sought = time.monotonic()
        try:
            self.face = bool(json.loads(await self.call("state", said | {"at": time.time()}, CLOCK))["face"])
            self.clock, self.hung = True, said
        except (HomeAssistantError, TimeoutError, ValueError, KeyError, TypeError) as err:
            LOG.debug("%s has no clock of ours: %s", self.service, err)
            self.clock, self.face, self.hung = False, False, None

    @callback
    def clock_event(self, name: str, data: dict) -> None:
        """Take what happened on the clock."""
        if name == "ready":
            self.sought = AT_ONCE
            self.hass.async_create_task(self.tell(always=True))
        elif name == "face":
            self.face = str(data.get("chosen")).lower() == "true"
            self.hass.async_create_task(self.tell(always=not self.here))
        elif name == "tap" and self.here and data.get("what") in ("pet", "play", "timer", "more"):
            self.hass.async_create_task(self._tap(data["what"]))

    def plays(self) -> bool:
        """Tell whether the device itself plays something: music, a recitation, a call to prayer."""
        return any(
            e.domain == "media_player" and (state := self.hass.states.get(e.entity_id)) and state.state == "playing"
            for e in er.async_entries_for_device(er.async_get(self.hass), self.device)
        )

    async def _tap(self, what: str) -> None:
        """Let the live one answer a finger on the clock. While the device plays something, a pat is only answered by the clock's own smile, and the rest is silent."""
        busy = bool(self.device) and self.plays()
        if busy and what == "pet":
            return
        with suppress(HomeAssistantError, TimeoutError):
            await self.call("alert", {"tap": what} | ({"quiet": True} if busy else {}))

    @callback
    def weather(self) -> None:
        """Let the living pet show the weather when it changes, and once an hour while it lasts. Never at night, over something that plays, or on a screen that is only for news."""
        now = self.told
        if not self.here or not now or not now["on"]:
            return
        if self.sky is None:  # it was like this before anybody looked
            self.sky, self.skied = now["sky"], time.monotonic()
        if now["sky"] not in LIVELY:
            self.sky = now["sky"]
            return
        if now["sky"] == self.sky and time.monotonic() - self.skied < 3600:
            return
        if now["quiet"] or not (self.face or now["card"]) or self.news or self.device and self.plays():
            return
        if not self.lock.locked():
            self.hass.async_create_task(self._weather(now["sky"]))

    async def _weather(self, sky: str) -> None:
        """Come out only from the clock: whoever is using the screen for something else is not disturbed, and it is tried again later."""
        async with self.lock:
            if self.face and self.hung:
                try:
                    if not json.loads(await self.call("state", self.hung | {"at": time.time()}, CLOCK)).get("shown", True):
                        return
                except (HomeAssistantError, TimeoutError, ValueError, TypeError, AttributeError):
                    return
            self.sky, self.skied = sky, time.monotonic()
            await self._tap("sky")

    @callback
    def leave(self) -> None:
        if self.here:
            self.here, self.told = False, None
            self.muzoo.listeners.pop(self.send, None)
            self.muzoo._last.pop(self.send, None)

    async def move(self, have: int) -> None:
        """Follow the pet and its voice on their way in, then let it say hello."""
        screens, waking = self.muzoo.screens, self.muzoo.waking
        for _ in range(150):
            if not self.here or not screens.get(self.screen, {}).get("on"):
                break
            waking[self.screen] = min(99, have)
            if have >= 100:
                s = self.muzoo.settings
                hello = say(s["lang"], "Hi, I’m {0}!", settings.pet_name(s))
                self.send({"type": "alert", "alert": {"clip": "hello", "head": hello, "detail": "", "quiet": False}})
                if self.hints and not screens[self.screen].get("hi"):  # the very first time it shows what fingers can do
                    screens[self.screen]["hi"] = 1
                    self.add({"tap": "hi", "clip": "", "detail": "hi", "urgent": False}, 0)
                screens[self.screen]["home"] = 1
                self.muzoo.save()
                break
            await asyncio.sleep(2)
            try:
                have = int(json.loads(await self.call("state", self.told or self.state()))["have"])
            except (HomeAssistantError, TimeoutError, ValueError, KeyError, TypeError):
                have = -1
        waking.pop(self.screen, None)
        self.muzoo.show()

    @callback
    def send(self, data: dict) -> None:
        """Take what every screen is told."""
        if data["type"] == "state":
            self.hass.async_create_task(self.tell())
        elif data["type"] == "alert":
            a = data["alert"]
            if a.get("try"):
                self.news = [n for n in self.news if not n[2].get("try")]  # only the newest one that is tried out
                if look := a.get("look"):
                    if self.looks and look["k"] == "wear":  # its picture has to be made ready first
                        self.hass.async_create_task(self._dressed(look["v"], self._look(look, a)))
                        return
                    a = self._look(look, a)
                    if not a:
                        return
            self._tell(a)

    async def _dressed(self, name: str, a: dict) -> None:
        """Show the clothes of a season."""
        if await self.hass.async_add_executor_job(suit, self.muzoo.licence.places(), name, (self.told or {}).get("wear", "")):
            self._tell(a)

    @callback
    def _tell(self, a: dict) -> None:
        """Take one alert for this screen."""
        news = {k: a.get(k) or "" for k in ("clip", "head", "detail", "cap")} | {k: bool(a.get(k)) for k in ("quiet", "bare", "urgent")} | ({"quiet": True} if a.get("voice") and not a.get("bare") else {}) | {"ring": bool(a.get("again"))}
        news |= {"head": news["head"][:90], "detail": news["detail"][:160], "cap": news["cap"][:120]}
        if (a.get("do") or {}).get("ok"):
            news["do"] = a["do"]["id"]  # newer add-ons have a button for it
            self.asks = dict(list(self.asks.items())[-9:]) | {(news["clip"], news["detail"]): a["do"]["id"]}
        if a.get("try"):
            news |= {"try": True} | {k: a[k] for k in ("sky", "look") if a.get(k)}
        self.add(news, 0)

    def _look(self, look: dict, a: dict) -> dict | None:
        """Turn what other screens only look at into a scene of this one, where it has one."""
        kind, what = look["k"], look["v"]
        if self.looks:
            return a | {"clip": "hello", "head": a["head"] if kind != "sky" or what == "sun" else "", "look": f"{kind}:{what}", "bare": True, "quiet": a["quiet"] or kind != "game"}
        if kind == "sky" and what in ("cold", "hot") or kind == "wear" and what == "birthday":
            return a | {"clip": what, "head": "", "bare": True, "quiet": True}
        if kind == "sky" and what in LIVELY and self.skies:
            return a | {"clip": "rain", "head": "", "sky": what, "quiet": True}
        return None

    async def _off(self) -> None:
        with suppress(HomeAssistantError, TimeoutError):
            await self.call("state", self.told | {"on": False})
            if self.clock and self.hung:
                await self.call("state", self.hung | {"on": False}, CLOCK)

    @callback
    def add(self, news: dict, tried: int) -> None:
        self.news = [n for n in self.news if (n[2]["clip"], n[2]["detail"]) != (news["clip"], news["detail"])][-9:]
        self.news.append((time.monotonic() + (300 if news["urgent"] or news.get("tap") else 90), tried, news))
        if not self.busy or self.busy.done():
            self.busy = self.hass.async_create_background_task(self.work(), "news for the Echo Show")

    async def work(self) -> None:
        """One after the other: the screen shows one thing at a time, and what is urgent goes first."""
        while self.news and self.here:
            self.news.sort(key=lambda n: (not n[2]["urgent"], n[0]))
            until, tried, news = self.news.pop(0)
            if time.monotonic() > until:
                continue
            try:
                answer = await self.call("alert", news)
            except (HomeAssistantError, TimeoutError) as err:
                LOG.debug("%s: %s", self.service, err)
                answer, tried = "busy", tried + 1
            if answer == "busy" and tried < 4:
                self.news.append((until, tried, news))
                await asyncio.sleep(1 if news["urgent"] else 4)
            elif answer != "busy":
                self.last = (until, tried, news)
                await asyncio.sleep(1)

    async def reply(self, name: str, data: dict) -> None:
        """Give a page on the Echo Show what it asks for, and only what this screen offers now."""
        may, want = self.state(), str(data.get("what", ""))
        number = lambda k: int(v) if (v := str(data.get(k, ""))).isdecimal() and len(v) < 9 else 0  # noqa: E731
        if name == "note":
            got = {"k": "sent", "ok": bool(may["on"] and may["notes"]) and not self.muzoo.pass_on(self.screen, str(data.get("to", ""))[:40], str(data.get("text", ""))[:200])}
        elif (want == "tune" or name == "set") and may["on"] and may["tune"]:
            got = self.tune(name, data, number("from"))
        elif want == "past" and may["on"] and may["past"]:
            got = self.list_past(number("from"), may["lang"], may["h24"])
        elif want == "orders" and may["on"] and may.get("orders"):
            got = self.list_orders(number("from"), may["lang"])
        elif want == "rooms" and may["on"] and may["notes"]:
            got = {"k": "rooms", "to": []}
            for r in self.muzoo.rooms(self.screen):
                got["to"].append([r["id"], r["n"][:24]])
                if weight(got) > ROOM:
                    got["to"].pop()
                    break
        else:
            got = {"k": "no"}
        with suppress(HomeAssistantError, TimeoutError):
            await self.call("alert", {"list": got | {"n": number("n")}})

    def tune(self, name: str, data: dict, first: int) -> dict:
        """Give a page of settings, after doing what was pressed on the last one."""
        lang, at = self.muzoo.settings["lang"], str(data.get("at", ""))[:300]
        if not self.muzoo.may_tune(self.screen):
            return tune.locked(lang) | self.address(lang, "screens")
        pages = tune.Pages(self.muzoo, self.screen)
        if self.hints and (name == "set" and at == "here" and data.get("id") == "hi"):
            return {"k": "hi"}
        if name == "set":
            to = pages.press(at, str(data.get("id", ""))[:300], str(data.get("v", "")))
            at, first = to, first if to == at else -1
        got = pages.page(at, first, ROOM, weight)
        return got | self.address(self.muzoo.settings["lang"], "") if got["at"] == "phone" else got

    def address(self, lang: str, tab: str) -> dict:
        """Where the settings are for a phone: as a picture for its camera, or in words where that does not work."""
        with suppress(NoURLAvailableError):
            url = f"{get_url(self.hass, prefer_external=True)}/{DOMAIN}" + (f"?tab={tab}" if tab else "")
            if len(url.encode()) <= 134:
                return {"url": url}
        return {} if tab else {"text": say(lang, "On your phone, open Home Assistant and then Muzoo.")}

    def list_orders(self, first: int, lang: str) -> dict:
        """Write five orders: which one, how far it is, and what is known besides."""
        all_, dot = self.muzoo.board(), lambda *t: " · ".join(x for x in t if x)
        rows = []
        for o in all_[first : first + PAGE]:
            when = say(lang, {"today": "Coming today", "tomorrow": "Coming tomorrow"}[o["due"]]) if o["due"] in ("today", "tomorrow") else ""
            rows.append([say(lang, orders.NAMES[o["s"]]), o["n"], dot(when, o["by"], o["step"])])
        for most in range(70, 10, -6):
            cut = lambda t, most=most: t if len(t) <= most else t[: most - 1].rstrip() + "…"  # noqa: E731
            got = {"k": "orders", "rows": [[r[0], cut(r[1]), cut(r[2])] for r in rows], "more": len(all_) > first + PAGE}
            if weight(got) <= ROOM:
                break
        return got

    def list_past(self, first: int, lang: str, h24: bool) -> dict:
        """Write five lines of what was told, short enough to be sent in one piece."""
        all_ = self.muzoo.happened()
        am, pm, before = say(lang, "AM"), say(lang, "PM"), say(lang, "Yesterday")
        when = lambda p: (f"{before} " if p["y"] else "") + days.clock(datetime.strptime(p["at"], "%H:%M"), h24, am, pm)  # noqa: E731
        for most in range(70, 10, -6):
            cut = lambda t, most=most: t if len(t) <= most else t[: most - 1].rstrip() + "…"  # noqa: E731
            got = {"k": "past", "rows": [[when(p), cut(p["t"]), cut(p["d"])] for p in all_[first : first + PAGE]], "more": len(all_) > first + PAGE}
            if weight(got) <= ROOM:
                break
        return got

    @callback
    def event(self, name: str, data: dict) -> None:
        if name == "ready":
            self.hass.async_create_task(self.tell(always=True))
        elif name in ("touched", "ok"):
            if name == "ok" and self.last and data.get("clip") == self.last[2]["clip"] and (button := self.asks.pop((self.last[2]["clip"], self.last[2]["detail"]), "")):
                self.hass.async_create_task(self.muzoo.act(button, None))
            self.muzoo.hear(name, {"screen": self.muzoo.screens.get(self.screen, {}).get("name", self.name)})
        elif name == "done":
            button = str(data.get("do", ""))
            if mine := [k for k, v in self.asks.items() if v == button]:
                self.asks.pop(mine[0])
                self.hass.async_create_task(self.muzoo.act(button, None))
        elif name in ("want", "note", "set") and self.here:
            self.hass.async_create_task(self.reply(name, data))
        elif name == "timer":
            screen = self.muzoo.screens.get(self.screen, {})
            if self.here and screen.get("on"):
                self.muzoo.set_timer(str(data.get("start", "")), str(data.get("min", "")), str(data.get("stop", "")))
        elif name == "missed" and self.last and self.last[2]["clip"] == data.get("clip"):  # a call or a ring was on the screen
            until, tried, news = self.last
            self.last = None
            if tried < 4 and time.monotonic() < until:

                @callback
                def again() -> None:
                    self.add(news, tried + 1)

                self.hass.loop.call_later(5, again)


class Shows:
    """All of them."""

    def __init__(self, muzoo) -> None:
        self.muzoo = muzoo
        self.known: dict[str, Show] = {}
        self._stop: list = []
        self._soon: dict = {}  # devices that have just come back

    @callback
    def start(self) -> None:
        self._stop = [self.muzoo.hass.bus.async_listen(EVENT, self._event), self.muzoo.hass.bus.async_listen(EVENT_STATE_CHANGED, self._back, event_filter=self._is_back)]

    @staticmethod
    @callback
    def _is_back(data) -> bool:
        old, new = data.get("old_state"), data.get("new_state")
        return bool(old and new and old.state == STATE_UNAVAILABLE != new.state)

    @callback
    def _back(self, event) -> None:
        """A device that has come back is asked at once, not at the next look."""
        entry = er.async_get(self.muzoo.hass).async_get(event.data["entity_id"])
        if not entry or entry.platform != "esphome" or not entry.device_id or entry.device_id in self._soon:
            return
        device = entry.device_id

        @callback
        def now() -> None:
            self._soon.pop(device, None)
            for show in self.known.values():
                if show.device == device and not show.lock.locked():
                    show.sought = AT_ONCE
                    self.muzoo.hass.async_create_task(show.tell(always=True))
            self.look()

        self._soon[device] = self.muzoo.hass.loop.call_later(3, now)  # all its entities come one by one

    def skies(self, screen: str) -> int:
        """Tell whether this Echo Show can show any weather to try it out."""
        return int(any(s.screen == screen and s.here and s.skies for s in self.known.values()))

    def looks(self, screen: str) -> int:
        """Tell whether this Echo Show can show everything there is to look at."""
        return int(any(s.screen == screen and s.here and s.looks for s in self.known.values()))

    def hints(self, screen: str) -> int:
        """Tell whether this Echo Show can show how to play with the pet."""
        return int(any(s.screen == screen and s.here and s.hints for s in self.known.values()))

    def tunes(self, screen: str) -> int:
        """Tell whether settings can be changed on this Echo Show at all."""
        return int(any(s.screen == screen and s.here and s.tunes for s in self.known.values()))

    def face(self, screen: str) -> int:
        """Tell whether the pet is the clock itself on this one."""
        return int(any(s.face for s in self.known.values() if s.screen == screen))

    @callback
    def facts(self) -> None:
        """Tell the screens what is outside, where it is another thing now."""
        for show in self.known.values():
            if show.here and not show.lock.locked():
                self.muzoo.hass.async_create_task(show.tell())

    @callback
    def look(self) -> None:
        """Find new ones, and see whether the others are still there."""
        there = {s for s in self.muzoo.hass.services.async_services_for_domain("esphome") if s.endswith(ENDS)}
        for gone in set(self.known) - there:
            show = self.known.pop(gone)
            show.over = True
            show.leave()
        now = time.monotonic()
        for service in there:
            show = self.known.get(service)
            if show:
                show.weather()
            if not show:
                show = self.known[service] = Show(self, service)
            elif show.lock.locked() or now - show.asked < (STILL_THERE if show.here else LOOK_AGAIN):
                continue
            self.muzoo.hass.async_create_task(show.tell(always=True))

    @callback
    def _event(self, event) -> None:
        if (addon := event.data.get("addon")) not in (ADDON, CLOCK):
            return
        device, name = event.data.get("device_id"), str(event.data.get("name", ""))
        shows = [s for s in self.known.values() if s.device and s.device == device] or (list(self.known.values()) if len(self.known) == 1 else [])
        if not shows:
            self.look()
        for show in shows:
            (show.event if addon == ADDON else show.clock_event)(name, event.data)

    async def stop(self) -> None:
        for stop in self._stop:
            stop()
        for soon in self._soon.values():
            soon.cancel()
        self._stop, self._soon = [], {}
        for show in self.known.values():
            show.over = True
            for task in (show.busy, show.moving):
                if task:
                    task.cancel()
            if show.here and show.told and show.told["on"]:
                await show._off()
            show.leave()
