"""Muzoo, a small friend on your screens that tells you what your home needs."""

from __future__ import annotations

import asyncio
from contextlib import suppress
import copy
from dataclasses import replace
from datetime import timedelta
import logging
from pathlib import Path
import secrets
import time

from aiohttp import ClientError
import voluptuous as vol

from homeassistant.components import frontend, panel_custom, persistent_notification, websocket_api
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify

from . import art, cast, chores, days, discover, doses, news, night, orders, parcel, past, photo, phone as mobile, prayer, seasons, settings, tally, timer, tune
from .const import COUNT, DOMAIN, FILES, VERSION
from .licence import Licence, PlusFiles, forget
from .show import Shows, is_show
from .voice import Voice
from .watch import DANGER, FEEL, SAFE, SOUND, Watch, REST
from .words import HEADS, say

LOG = logging.getLogger(__name__)
PLUS_DIR = "muzoo_plus"  # in the configuration folder: the locked package
SCREENS = 100  # the most that are remembered
LOOKS = ("card", "float", "full")
PLATFORMS = ["button", "event", "switch", "update"]
SHOWN = ("clip", "head", "detail", "quiet", "bare", "cap", "urgent", "tune", "voice", "again")  # all that a screen learns of an alert
SEEN = 15 * 60  # a phone that comes and goes is greeted once
OFFER = 10 * 60  # so long a button on an alert works
ACTS = {"lock": ("lock", "lock"), "close": ("cover", "close_cover")}  # nothing here ever opens or unlocks


class Muzoo:
    """Joins Home Assistant with the decisions."""

    def __init__(self, hass) -> None:
        self.hass = hass
        self.store = Store(hass, 1, DOMAIN)
        self.settings: dict = copy.deepcopy(settings.START)
        self.screens: dict[str, dict] = {}
        self.watch = Watch()
        self.things: list[discover.Thing] = []
        self.sky: str | None = None  # what the pet feels of the weather
        self.mood = ""  # and how things are at home
        self.items: list[discover.Item] = []
        self.keys: dict[str, str] = {}  # entity: key
        self.people: set[str] = set()  # those of them the pet greets
        self.listeners: dict[object, str] = hass.data.setdefault(DOMAIN + "_listeners", {})  # callback: screen, kept over a reload
        self.ready = False
        self.offers: dict[str, tuple[float, str, str]] = {}  # button: until, device, what it does
        self.seen: dict[str, float] = {}  # smoke or water somebody knows of: since when it lasts
        self.hears: list = []  # the entities: told what happens
        self.did: dict[tuple, float] = {}  # screen and what was done: last time
        self.kids: set[str] = set()  # screens where the kids' corner is open
        self.shows = Shows(self)  # the Echo Shows with TECHO5
        self.voice = Voice(self)  # sentences for the voice assistant
        self.greeted: dict[str, float] = {}  # person: when the pet last noticed them
        self.waking: dict[str, int] = {}  # screen: how far the pet is with moving in, -1 when it cannot
        self.licence = Licence.of(self, PLUS_DIR)  # whether Plus belongs to this home
        self.timers: list[dict] = []  # what is counted down now
        self._stop_timer = None
        self.wish = ""  # the Plus pet that waits for Plus to come back
        self.busy = False  # it is saying good night
        self.own: dict[str, str] = {}  # the pets a key opened, and where they are
        self.photo, self.photo_mark = b"", ""  # people's own wallpaper
        self.art = art.Art(self)  # the one by an artist
        self.plus = ""  # where the voices and outfits are, empty without Plus
        self.lists: dict[str, dict] = {}  # to-do list: what is on it
        self.ticked: dict[str, tuple[float, str]] = {}  # what was ticked off on a screen: when and where
        self.reminded = ""  # the day of the last reminder of what is still to do
        self._chores: set[str] = set()
        self._stop_chores = None
        self.events: dict[str, list[dict]] = {}  # calendar: what is in it for the next days
        self.minded: dict[str, int] = {}  # what people were reminded of: when it begins
        self.past: list[dict] = []  # what was told in the last day
        self.dosed: dict[str, dict] = {}  # reminders of the last day: told when, and done or not
        self.hailed = ""  # the day of the last good morning
        self.sent: dict[str, float] = {}  # screen: when it last sent a word to another one
        self.eved = ""  # the day of the last word about tomorrow
        self._cals: dict[str, str] = {}
        self._read_at: dict[str, float] = {}
        self._stop_cals = None
        self.parcels: dict[str, dict[str, dict]] = {}  # where orders are read from: the orders there
        self.known: dict[str, dict[str, str]] = {}  # and how far each was when the pet last looked
        self._orders: list[dict] = []
        self._asked: dict[str, float] = {}
        self._stop_orders = None
        self.numbers = tally.clean(None)  # which anonymous numbers were sent, see tally.py
        self._sending = False
        self._send_after = 0.0
        self.partied = ""  # the day of the last birthday wishes
        self.ran: dict = hass.data.setdefault(DOMAIN + "_ran", {})  # callback: the version its page came with
        self._last: dict = {}  # callback: what it was told
        self._stop_states = None
        self._followed: set[str] = set()
        self._stops: list = []
        self.over = False  # this copy has gone
        self.waiting = ""  # the new version that is here and waits for a restart
        self.news = news.News(self, None)  # whether there is a newer version
        self.danger: dict[str, tuple[float, dict]] = {}  # smoke and water: when the screens heard of it, and what

    async def load(self) -> None:
        saved = await self.store.async_load() or {}
        self.settings |= settings.clean(saved.get("settings", {}))
        self.settings["phoneFor"] = settings.START["phoneFor"] | self.settings["phoneFor"]  # kinds that are newer than the choices
        self.settings["known"] = saved.get("settings", {}).get("known", {})
        self.settings["nap"] = night.nap(saved.get("settings", {}).get("nap"))
        if saved.get("settings", {}).get("since"):
            self.settings["since"] = 1
        self.screens = saved.get("screens", {})
        for screen in self.screens.values():
            screen.setdefault("home", int(bool(screen.get("on"))))  # it lived there before it could move in
        self.watch = Watch(saved.get("told"))
        self.partied = saved.get("partied", "")
        self.numbers = tally.clean(saved.get("numbers"))
        self.reminded = saved.get("reminded", "")
        self.minded = saved.get("minded", {})
        self.eved = saved.get("eved", "")
        self.past = past.clean(saved.get("past"))
        self.dosed, self.hailed = doses.kept(saved.get("dosed")), saved.get("hailed", "")
        self.wish = saved.get("wish", "") if saved.get("wish") in settings.PETS else ""
        self.timers = timer.clean(saved.get("timers"))
        self.known = orders.clean(saved.get("orders"))
        self.news.told = news.told(saved.get("news"))
        self._photo(await self.hass.async_add_executor_job(photo.read, photo.where(self.hass)))
        self.art.load(await self.hass.async_add_executor_job(photo.read, art.where(self.hass)), saved.get("art"))
        await self.licence.load()
        self._plus()

    def _photo(self, data: bytes) -> None:
        self.photo, self.photo_mark = data, photo.mark(data)

    @property
    def corner(self) -> bool:
        """Tell whether the kids' corner is here. It lies in the Plus package, since 2.9."""
        return bool(self.plus and "pic/kids_room.json" in self.licence.places().get(self.plus, {}))

    def photo_at(self) -> str:
        """Tell where the screens find the picture."""
        return f"{self.plus}{photo.NAME}?v={self.photo_mark}" if self.plus and self.photo else ""

    async def hang(self, data: bytes) -> None:
        """Keep a new picture, or remove the one there is."""
        await self.hass.async_add_executor_job(photo.write, photo.where(self.hass), data)
        self._photo(data)
        if not data and self.settings["wall"] == "mine":
            self.settings["wall"] = ""
            self.save()
        self.show()

    @callback
    def plus_changed(self) -> None:
        """Plus was switched on, renewed or switched off."""
        if self.over or self.licence.at == self.plus and self.licence.own == self.own:
            return
        self._plus()
        self.save()
        self.look()
        self.feel()
        self.voice.look()
        self.show()

    def _plus(self) -> None:
        self.plus, self.own = self.licence.at, self.licence.own
        self.watch.plus = bool(self.plus)
        self.fit()

    def fit(self) -> None:
        """Without its key one of the free pets has to do. The other one comes back with the key."""
        if self.settings["pet"] not in settings.FREE and self.settings["pet"] not in self.own:
            self.wish = self.settings["pet"]
            self.settings["pet"] = settings.START["pet"]
        elif self.wish in self.own:
            self.settings["pet"], self.wish = self.wish, ""

    def save(self) -> None:
        self.store.async_delay_save(self._kept, 2)

    def _kept(self) -> dict:
        return {"settings": self.settings, "screens": self.screens, "told": self.watch.told, "numbers": self.numbers, "partied": self.partied, "reminded": self.reminded, "minded": self.minded, "eved": self.eved, "past": self.past, "dosed": self.dosed, "hailed": self.hailed, "timers": self.timers, "wish": self.wish, "orders": self.known, "news": self.news.told, "art": self.art.kept()}

    # ---- what is in this home

    @callback
    def look(self) -> None:
        """Read the home again."""
        entities, devices, areas = er.async_get(self.hass), dr.async_get(self.hass), ar.async_get(self.hass)
        things, since = [], {}
        for state in self.hass.states.async_all():
            entry = entities.async_get(state.entity_id)
            if entry and entry.platform == DOMAIN:
                continue
            device = devices.async_get(entry.device_id) if entry and entry.device_id else None
            area = areas.async_get_area((entry and entry.area_id) or (device and device.area_id) or "")
            a = state.attributes
            t = discover.Thing(
                key=entry.id if entry else state.entity_id,
                eid=state.entity_id,
                name=str(a.get("friendly_name") or state.entity_id),
                state=state.state,
                cls=a.get("device_class") or (a.get("source_type") if state.domain == "device_tracker" else None),
                unit=a.get("unit_of_measurement"),
                area=area.name if area else "",
                device=device.id if device else "",
                device_name=(device.name_by_user or device.name or "") if device else "",
                hidden=bool(entry and (entry.hidden_by or (state.domain == "light" and entry.entity_category))),  # the little lamp on a device is no light
                can=self._can(state),
                many=bool(a.get("entity_id") or a.get("is_hue_group") or a.get("is_deconz_group") or (entry and entry.platform == "group")),  # a group that does not answer lists nobody
                aside=bool(entry and entry.entity_category),
                copy=bool(entry and entry.platform == "remote_homeassistant"),
                service=bool(device and device.entry_type is dr.DeviceEntryType.SERVICE),
                says=tuple(a.get("options") or ()) if state.domain == "sensor" else (),
                phone=self._phone(entry, device),
                made=entry.platform if entry else "",
                entry=(entry.config_entry_id or "") if entry else "",
                unique=str(entry.unique_id) if entry else "",
                born=device.created_at.timestamp() if device and getattr(device, "created_at", None) else 0,
            )
            things.append(t)
            since[t.key] = state.last_changed.timestamp()
        self.things = things
        here = discover.weather(things, self.settings)
        now = self.hass.states.get(here.eid) if here else None
        before, self.sky = self.sky, discover.felt(now.state, now.attributes.get("temperature"), now.attributes.get("temperature_unit")) if now else None
        self._arrange(since)
        self._follow()
        self._follow_days()
        self._follow_orders()
        if self.ready and self.sky != before:
            self.show()

    def skies(self) -> list[dict]:
        """List the weather people can choose from, with the temperature to tell them apart."""
        here, out = discover.weather(self.things, self.settings), []
        for t in discover.skies(self.things):
            now = self.hass.states.get(t.eid)
            warm = now.attributes.get("temperature") if now else None
            out.append({"id": t.key, "n": t.name, "t": f"{round(warm)}°" if isinstance(warm, int | float) else "", "on": int(bool(here and here.key == t.key) or t.key == self.settings["skyFrom"])})
        return out

    @callback
    def please(self) -> None:
        """Ask for a restart: a note of Home Assistant leads to the page that asks, and the settings remind of it too. Nobody restarts but people."""
        lang = self.settings["lang"]
        persistent_notification.async_create(self.hass, say(lang, "A new version of me is here. To finish, Home Assistant has to restart once. You choose when.") + f" [{say(lang, 'Choose when')}](/{DOMAIN}?tab=restart)", settings.pet_name(self.settings), DOMAIN + "_restart")
        self.hear("changed")

    @callback
    def feel(self) -> None:
        """Tell how things are at home, in one word."""
        s, playing = self.settings, []
        now = [replace(t, state=here.state) for t in self.things if (here := self.hass.states.get(t.eid))]
        if not s["done"]:
            self.mood = ""
        elif s["worry"] and night.uneasy(now, self.items, s, self.watch.since, time.time()):
            self.mood = "worry"
        else:
            if s["dance"] and not settings.quiet(s, self._clock()):
                playing = [dict(self.hass.states.get(t.eid).attributes) for t in now if t.domain == "media_player" and t.state == "playing" and not t.copy]
            self.mood = "music" if discover.musical(playing) else ""

    def _phone(self, entry, device) -> str:
        """Tell whose phone this is a part of."""
        if not entry or not device or entry.platform != "mobile_app" or not entry.config_entry_id:
            return ""
        home = self.hass.config_entries.async_get_entry(entry.config_entry_id)
        return f"{home.data.get('user_id')} {device.model}" if home and home.data.get("user_id") else ""

    @staticmethod
    def _can(state) -> str:
        a = state.attributes
        if state.domain == "todo":
            return "tick" if int(a.get("supported_features") or 0) & chores.UPDATE else ""
        if state.domain == "lock":
            return "" if a.get("code_format") else "lock"  # with a code only a person can
        return "close" if state.domain == "cover" and int(a.get("supported_features") or 0) & 2 else ""

    @callback
    def _arrange(self, since=None) -> None:
        s, known = self.settings, self.settings["known"]
        self.items = discover.find(self.things, s)
        before = copy.deepcopy(known)
        for item in self.items:
            if not s["done"] or (item.lost and not item.keys):
                continue
            if item.id not in known and item.id not in s["on"] and item.k not in SAFE and s.get("since"):
                item.on, item.new = False, True  # came later: ask first
            else:
                known[item.id] = {"k": item.k, "n": item.n, "r": item.r, "on": item.on}
        if s["done"] and not s.get("since"):
            s["since"] = 1
        if known != before:
            self.save()
        self.watch.set(self.items, s, self.things, time.time(), since)
        self.people = {t.eid for t in discover.people(self.things, s)}
        mine = self.watch.keys()
        self.keys = {t.eid: t.key for t in self.things if t.key in mine or t.eid in self.people}
        if set(self.keys) != self._followed:
            if self._stop_states:
                self._stop_states()
            self._followed = set(self.keys)
            self._stop_states = async_track_state_change_event(self.hass, list(self.keys), self._changed) if self.keys else None

    # ---- what happens in it

    def _clock(self) -> str:
        return dt_util.now().strftime("%H:%M")

    @callback
    def _changed(self, event) -> None:
        new, key = event.data["new_state"], self.keys.get(event.data["entity_id"])
        if key:
            alerts = self.watch.state(key, new.state if new else None, time.time(), self._clock())
            self._tell(alerts)
            old = event.data["old_state"]
            if not alerts and event.data["entity_id"] in self.people and discover.comes(old and old.state, new and new.state):
                self._greet(key)

    @callback
    def _greet(self, key: str) -> None:
        """Have the pet notice that somebody came home. The screens do not learn who, and those that are busy leave it out."""
        now = time.time()
        if not self.settings["done"] or not self.ready or settings.quiet(self.settings, self._clock()) or now - self.greeted.get(key, 0) < SEEN:
            return
        self.greeted[key] = now
        for send, screen in list(self.listeners.items()):
            if self.screens.get(screen, {}).get("on"):
                send({"type": "moment", "what": "home"})

    @callback
    def _tick(self, _now=None) -> None:
        if night.over(self.settings, time.time()):
            self.save()
        if self.settings["done"] and self.ready:  # whatever is said before that is lost
            self._tell(self.watch.tick(time.time(), self._clock()))
            self._party()
            self._remind()
            self._soon()
            self._tomorrow()
            self._parcels()
            self._pray()
            self._doses()
            self._hail()
        self.feel()
        self.show()
        if self.ready:
            self.shows.look()
            self.voice.look()
            self.licence.tick()
            self._count()

    @callback
    def _count(self) -> None:
        """Send the anonymous numbers that are new. Without a yes this does nothing."""
        if self.settings["share"] is not True or self._sending or time.time() < self._send_after:
            return
        on = {k for k, v in self.screens.items() if v.get("on")}
        new = tally.due(self.numbers, time.time(), screen=any(self.screens[k].get("home") for k in on), done=self.settings["done"], alert=any(i.on and not i.lost and i.k in tally.REAL for i in self.items), used=bool(on & set(self.listeners.values())))
        if new:
            self._sending = True
            self.hass.async_create_background_task(self._send_count(new), "Pet: anonymous numbers")

    async def _send_count(self, words: list[str]) -> None:
        try:
            async with asyncio.timeout(20), async_get_clientsession(self.hass).post(COUNT, json={"home": words, "version": VERSION}, allow_redirects=False) as r:
                if r.status == 200:
                    tally.told(self.numbers, words, time.time())
                    self.save()
                    return
        except (ClientError, TimeoutError) as err:
            LOG.debug("The numbers were not sent: %s", err)
        finally:
            self._sending = False
        self._send_after = time.time() + 3600

    @callback
    def _party(self) -> None:
        """Say happy birthday once, as soon as a screen can show it."""
        today = dt_util.now().date()
        if not self.plus or not self.ready or self.partied == today.isoformat() or not (names := settings.party(self.settings, today, self._clock())):
            return
        if any(self.screens.get(screen, {}).get("on") for screen in self.listeners.values()):
            self.partied = today.isoformat()
            self._tell([{"clip": "washer", "head": say(self.settings["lang"], "Happy birthday, {0}!", ", ".join(names)), "detail": "", "quiet": False, "bare": True, "voice": "party", "cap": "", "urgent": False}])

    @callback
    def _tell(self, alerts: list[dict], only: set[str] | None = None) -> None:
        if not alerts or not self.settings["done"] or not self.ready:
            return
        for alert in alerts:
            seen = {k: alert[k] for k in SHOWN if k in alert}
            if offer := alert.get("do"):
                now, name = time.time(), secrets.token_urlsafe(12)
                self.offers = {k: v for k, v in self.offers.items() if v[0] > now} | {name: (now + OFFER, offer["key"], offer["can"])}
                seen["do"] = {"id": name, "label": offer["label"]} | ({"ok": 1} if offer["can"] == "done" else {})
            if alert.get("k") in REST and alert.get("id") and alert["clip"] != "relief":
                now, name = time.time(), secrets.token_urlsafe(12)
                self.offers = {k: v for k, v in self.offers.items() if v[0] > now} | {name: (now + OFFER, alert["id"], "rest")}
                seen["rest"] = {"id": name, "label": say(self.settings["lang"], "Not today")}
            if alert.get("k") in SAFE and alert.get("id"):
                self.danger[alert["id"]] = (time.time(), seen)
            for send, screen in list(self.listeners.items()):
                if not alert.get("away") and (self.screens.get(screen, {}).get("on") or alert["urgent"] and screen in self.kids) and (only is None or screen in only):
                    send({"type": "alert", "alert": seen})
            head = self.head(alert)
            self.hear("alert", {"kind": alert.get("k") or "other", "text": head, "detail": alert["detail"]})
            if past.worth(alert):
                self.past = past.add(self.past, time.time(), alert["k"], head, alert["detail"])
            if not alert.get("still"):
                self.write(head, alert)
        self.save()

    def catch_up(self, screen: str, send) -> None:
        """Tell a screen that was not connected of smoke or water that is still there. Without this it would hear of it minutes later."""
        if self.screens.get(screen, {}).get("on") or screen in self.kids:
            for about, (at, seen) in self.danger.items():
                if time.time() - at < DANGER and self._began(about):
                    send({"type": "alert", "alert": seen | {"again": 1}})

    def happened(self) -> list[dict]:
        """Give what was told in the last day, the newest first."""
        now = dt_util.now()
        out = []
        for p in past.today(self.past, time.time()):
            at = dt_util.as_local(dt_util.utc_from_timestamp(p["at"]))
            out.append({"at": at.strftime("%H:%M"), "y": int(at.date() < now.date()), "k": p["k"], "t": p["t"], "d": p["d"]})
        return out

    # ---- the timers

    @callback
    def set_timer(self, start: str = "", minutes: int | str = 0, stop: str = "") -> bool:
        """Start one or stop one, whichever screen it comes from. False when there are too many, or when it makes no sense."""
        if not self.settings["timer"]:
            return False
        if stop:
            self.timers = [t for t in self.timers if t["id"] != stop]
        else:
            many = timer.minutes(minutes)
            if start not in timer.KINDS or not many or len(self.timers) >= timer.MOST:
                return False
            self.timers = [*self.timers, {"id": secrets.token_hex(5), "what": start, "min": many, "end": time.time() + 60 * many}]
        self.count()
        self.save()
        self.show()
        return True

    @callback
    def count(self) -> None:
        """Wait for the next timer that is over."""
        if self._stop_timer:
            self._stop_timer()
            self._stop_timer = None
        if self.timers and self.ready:
            self._stop_timer = async_call_later(self.hass, max(0, min(t["end"] for t in self.timers) - time.time()), self._over)

    @callback
    def _over(self, _now=None) -> None:
        self._stop_timer = None
        over, self.timers = timer.due(self.timers, time.time())
        lang = self.settings["lang"]
        for t in over:
            wash = t["what"] == "wash"  # the voice knows this one
            text = say(lang, "{0} min", t["min"]) if t["what"] == "timer" else say(lang, timer.KINDS[t["what"]])
            self._tell([{"k": "timer", "clip": "washer", "head": "" if wash else say(lang, "Time’s up!"), "detail": "" if wash else text, "quiet": False, "bare": not wash, "tune": "washer", "voice": "" if wash else "timer", "again": 5, "cap": say(lang, "Ding! The laundry is done!") if wash else "", "urgent": False}])
        self.count()
        self.save()
        self.show()

    # ---- the to-do lists

    @callback
    def _follow(self) -> None:
        """Watch the lists people chose."""
        mine = {t.eid: t.key for t in chores.picked(self.things, self.settings)} if self.plus and self.settings["done"] else {}
        self.lists = {k: v for k, v in self.lists.items() if k in mine.values()}
        for eid, key in mine.items():
            if key not in self.lists:  # chosen just now, or it did not answer yet
                self.hass.async_create_task(self.read(eid))
        if set(mine) == self._chores:
            return
        if self._stop_chores:
            self._stop_chores()
        self._chores = set(mine)
        self._stop_chores = async_track_state_change_event(self.hass, list(mine), self._listed) if mine else None

    @callback
    def _listed(self, event) -> None:
        if event.data["new_state"]:
            self.hass.async_create_task(self.read(event.data["entity_id"]))

    async def read(self, eid: str) -> None:
        """Read a list, and be happy about what somebody has finished."""
        key = next((t.key for t in self.things if t.eid == eid), "")
        try:
            async with asyncio.timeout(12):
                got = await self.hass.services.async_call("todo", "get_items", {"entity_id": eid, "status": ["needs_action", "completed"]}, blocking=True, return_response=True)
        except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
            LOG.debug("The list %s did not answer: %s", eid, err)
            return
        if not key or eid not in self._chores or not isinstance(got.get(eid), dict):
            return
        now, before = chores.read(got[eid].get("items")), self.lists.get(key)
        self.lists[key] = now
        if before is None or not (done := chores.finished(before, now)) or settings.quiet(self.settings, self._clock()):
            return
        self.ticked = {k: v for k, v in self.ticked.items() if time.time() - v[0] < 30}
        lang, over = self.settings["lang"], not self.still()
        there = {self.ticked[f"{key}|{k}"][1] for k in done if f"{key}|{k}" in self.ticked}  # the list is open there, and the pet has nodded
        only = None if over or not there else set(self.listeners.values()) - there
        self._tell([{"k": "chores", "clip": "washer", "head": say(lang, "All done!" if over else "Well done!"), "detail": say(lang, "Everything on the list is done.") if over else self._line(list(done.values())), "quiet": False, "bare": True, "voice": "praise", "cap": "", "urgent": False}], only)

    def still(self) -> list[dict]:
        return chores.still(self.lists, dt_util.now().date().isoformat())

    @callback
    def _remind(self) -> None:
        """Name once a day what is still to do."""
        today = dt_util.now().date().isoformat()
        if not self.ready or self.reminded == today or not self._chores or settings.quiet(self.settings, self._clock()) or not chores.remind(self.settings["choresAt"], self._clock()):
            return
        self.reminded = today
        self.save()
        if open_ := self.still():
            self._tell([{"k": "chores", "clip": "hello", "head": say(self.settings["lang"], "Still to do"), "detail": self._line([i["t"] for i in open_]), "quiet": False, "bare": True, "voice": "dose", "cap": "", "urgent": False}])

    async def tick(self, screen: str, item: str, done: bool, context) -> None:
        """Tick something off, or take that back."""
        key, _, uid = item.partition("|")
        eid = next((t.eid for t in chores.picked(self.things, self.settings) if t.key == key), None)
        if not eid or uid not in self.lists.get(key, {}):
            raise HomeAssistantError("It is not on the list any more")
        self.ticked[item] = (time.time(), screen)
        async with asyncio.timeout(15):
            await self.hass.services.async_call("todo", "update_item", {"entity_id": eid, "item": uid, "status": "completed" if done else "needs_action"}, blocking=True, context=context)

    # ---- the orders

    @callback
    def _follow_orders(self) -> None:
        """Watch where people said their orders are."""
        mine = orders.picked(self.things, self.settings) if self.plus and self.settings["done"] else []
        if {(o["id"], *o["eids"]) for o in mine} != {(o["id"], *o["eids"]) for o in self._orders}:
            if self._stop_orders:
                self._stop_orders()
            here = {o["id"] for o in mine}
            self.parcels = {k: v for k, v in self.parcels.items() if k in here}
            self._asked = {k: v for k, v in self._asked.items() if k in here}
            eids = [e for o in mine for e in o["eids"]]
            self._stop_orders = async_track_state_change_event(self.hass, eids, self._shipped) if eids else None
        self._orders = mine
        self.known = {k: v for k, v in self.known.items() if self.settings["orders"].get(k)}
        self._parcels()

    @callback
    def _shipped(self, event) -> None:
        for o in self._orders:
            if event.data["entity_id"] in o["eids"]:
                self.hass.async_create_task(self.fetch(o))

    @callback
    def _parcels(self) -> None:
        """Read again what is due, and say what waited for the end of the quiet hours. A list does not tell when only the words in it change."""
        for o in self._orders:
            if time.time() - self._asked.get(o["id"], 0) >= (orders.AGAIN if o["kind"] == "seventeentrack" else 45):
                self.hass.async_create_task(self.fetch(o))
        self._arrived()

    async def fetch(self, source: dict) -> None:
        """Read the orders of one place."""
        id_, kind = source["id"], source["kind"]
        self._asked[id_] = time.time()
        states = {e: now for e in source["eids"] if (now := self.hass.states.get(e)) and now.state not in ("unavailable", "unknown")}
        if not states:
            return
        try:
            if kind == "todo":
                eid = source["eids"][0]
                async with asyncio.timeout(12):
                    got = await self.hass.services.async_call("todo", "get_items", {"entity_id": eid, "status": ["needs_action", "completed"]}, blocking=True, return_response=True)
                if not isinstance(got.get(eid), dict):
                    return
                found = orders.from_list(got[eid].get("items"))
            elif kind == "seventeentrack":
                async with asyncio.timeout(30):
                    got = await self.hass.services.async_call("seventeentrack", "get_packages", {"config_entry_id": source["entry"]}, blocking=True, return_response=True)
                found = orders.from_17track(got.get("packages"))
            elif kind == "mail_and_packages":
                names = {t.eid: t.unique for t in self.things if t.eid in states}
                found = orders.from_mail([(names.get(e, ""), now.state) for e, now in states.items()])
            else:
                found, whole = {}, any("deliveries" in now.attributes for now in states.values())
                for now in states.values():
                    a = dict(now.attributes)
                    if kind == "aftership" and "trackings" in a:
                        found |= orders.from_aftership(a["trackings"])
                    elif kind == "postnl" and ("enroute" in a or "delivered" in a):
                        found |= orders.from_postnl(a)
                    elif kind == "parcelapp" and ("deliveries" in a or not whole and "tracking_number" in a):
                        found |= orders.from_parcelapp(a)
        except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
            LOG.debug("No orders from %s: %s", source["n"], err)
            return
        if not any(o["id"] == id_ for o in self._orders):  # not chosen any more
            return
        self.parcels[id_] = found
        self._arrived()

    @callback
    def _arrived(self) -> None:
        """Tell what has moved since the last time. In quiet hours it waits until the morning."""
        s = self.settings
        if not self.ready or not self._orders:
            return
        fresh, seen = [], dict(self.known)
        for o in self._orders:
            if (now := self.parcels.get(o["id"])) is None:
                continue
            fresh += orders.news(self.known.get(o["id"]), now)
            seen[o["id"]] = orders.remember(self.known.get(o["id"]), now, o["kind"] == "mail_and_packages")
        if seen == self.known or fresh and settings.quiet(s, self._clock()):
            return
        self.known = seen
        self.save()
        lang = s["lang"]
        for st in dict.fromkeys(o["s"] for o in orders.first(fresh)):
            names = [orders.name(o, s["orderWhat"], say(lang, "An order")) for o in fresh if o["s"] == st]
            clip = orders.CLIP[st]
            plain = st != "pickup"  # the voice has no words for that one
            self._tell([{"k": "orders", "id": f"orders-{st}", "clip": clip, "head": "" if plain else say(lang, orders.HEAD[st]), "detail": self._line(names), "quiet": False, "bare": not plain, "tune": "" if plain else "washer", "cap": say(lang, orders.CAPTION[clip]) if plain else "", "urgent": False}])

    def board(self) -> list[dict]:
        """Give the page of orders, in words everybody at the screen may read."""
        s, today, out = self.settings, dt_util.now().date(), []
        for o in orders.board(self.parcels, time.time()):
            name = orders.name(o, s["orderWhat"], say(s["lang"], "An order"))
            out.append({"n": name, "s": o["s"], "by": "" if o["by"].lower() == name.lower() else o["by"], "step": "" if o["s"] in ("done", "ordered") else o["step"], "due": orders.due(o, today)})
        return out

    # ---- the calendars

    @callback
    def _follow_days(self) -> None:
        """Read the calendars people chose, now and then, and when something in them begins or ends."""
        mine = {t.eid: t.key for t in days.picked(self.things, self.settings)} if self.plus and self.settings["done"] else {}
        if mine != self._cals:
            if self._stop_cals:
                self._stop_cals()
            self._cals = mine
            self.events = {k: v for k, v in self.events.items() if k in mine.values()}
            self._read_at = {k: v for k, v in self._read_at.items() if k in mine}
            self._stop_cals = async_track_state_change_event(self.hass, list(mine), self._dated) if mine else None
        for eid in mine:
            if time.time() - self._read_at.get(eid, 0) >= days.AGAIN - 5:
                self.hass.async_create_task(self.dates(eid))

    @callback
    def _dated(self, event) -> None:
        if event.data["new_state"]:
            self.hass.async_create_task(self.dates(event.data["entity_id"]))

    async def dates(self, eid: str) -> None:
        """Read one calendar, from this morning on. When it does not answer, what it said before stays."""
        start = dt_util.start_of_local_day()
        try:
            async with asyncio.timeout(20):
                got = await self.hass.services.async_call("calendar", "get_events", {"entity_id": eid, "start_date_time": start.isoformat(), "end_date_time": (start + timedelta(days=3)).isoformat()}, blocking=True, return_response=True)
        except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
            LOG.debug("The calendar %s did not answer: %s", eid, err)
            return
        if (key := self._cals.get(eid)) and isinstance(got.get(eid), dict):
            self.events[key] = days.read(got[eid].get("events"), start.tzinfo)
            self._read_at[eid] = time.time()

    def _dates(self, events: list[dict]) -> str:
        """Write them in one line, each with its time."""
        s = self.settings
        am, pm = say(s["lang"], "AM"), say(s["lang"], "PM")
        return self._line([e["t"] if e["all"] else f"{days.clock(e['start'], s['h24'], am, pm)} {e['t']}" for e in events])

    @callback
    def _soon(self) -> None:
        """Remind once of what is about to begin."""
        if not self.ready or not self.events or settings.quiet(self.settings, self._clock()):
            return
        self.minded = {k: v for k, v in self.minded.items() if v > time.time() - 86400}
        if next_ := days.soon(days.together(self.events), self.settings["calBefore"], dt_util.now(), self.minded):
            self.minded |= {days.mark(e): int(e["start"].timestamp()) for e in next_}
            self._tell([{"k": "days", "clip": "hello", "head": say(self.settings["lang"], "Coming up" if self.settings["calBefore"] else "It’s time"), "detail": self._dates(next_), "quiet": False, "bare": True, "voice": "soon", "cap": "", "urgent": False}])

    # ---- the prayer times

    def prayers(self) -> dict:
        """Give the moments of today's prayers, as the sensors say them now."""
        return {k: prayer.moment(now.state if (now := self.hass.states.get(t.eid)) else None) for k, t in prayer.chosen(self.things, self.settings).items()}

    def outside(self, mine: dict) -> dict:
        """Give the weather a screen paints behind the clock, and whether it is dark. The sun may be up when the weather still says clear night, and the other way round."""
        mine = settings.FACTS | mine
        sun = self.hass.states.get("sun.sun")
        dark = bool(sun and sun.state == "below_horizon")
        here = next((t for t in discover.skies(self.things) if t.key == mine["where"]), None) if mine["where"] else discover.weather(self.things, self.settings)
        now = self.hass.states.get(here.eid) if here and mine["air"] else None
        kind = discover.PAINTED.get(now.state, "") if now else ""
        if sun and kind in ("sun", "stars"):
            kind = "stars" if dark else "sun"
        return {"air": kind, "dark": dark or kind == "stars"}

    def facts(self, screen: str) -> dict:
        """Give what one screen tells and shows of the world outside. It may stand elsewhere, so it has its own weather and prayer times."""
        mine, out = settings.FACTS | self.screens.get(screen, {}), {"warm": "", "sky": "", "pray": ""}
        here = next((t for t in discover.skies(self.things) if t.key == mine["where"]), None) if mine["where"] else discover.weather(self.things, self.settings)
        now = self.hass.states.get(here.eid) if here else None
        if now and now.state != "unavailable":
            warm = now.attributes.get("temperature")
            if mine["warm"] and isinstance(warm, int | float) and not isinstance(warm, bool):
                out["warm"] = f"{round(warm)}°"
            if mine["air"]:
                out["sky"] = discover.SEEN.get(now.state, "")
        if mine["pray"] != "off" and (here := prayer.sources(self.things).get(mine["pray"])):
            out["pray"] = prayer.listed({k: prayer.moment(now.state if (now := self.hass.states.get(t.eid)) else None) for k, t in here["at"].items()}, dt_util.now())
        return out

    @callback
    def _pray(self) -> None:
        """Pray when a prayer begins. It makes no sound, so people can allow it in quiet hours too."""
        s = self.settings
        if not self.plus or not self.ready or not any(s["pray"].values()) or s["hush"] or (settings.quiet(s, self._clock()) and not s["prayQuiet"]):
            return
        self.minded = {k: v for k, v in self.minded.items() if v > time.time() - 86400}
        now, times = dt_util.now(), self.prayers()
        if name := prayer.due(times, s, now, self.minded):
            self.minded[prayer.mark(name, times[name].astimezone(now.tzinfo))] = int(time.time())
            self._tell([{"k": "pray", "clip": "pray", "head": say(s["lang"], "Time to pray"), "detail": say(s["lang"], prayer.NAMES[name][0]), "quiet": True, "bare": True, "cap": "", "urgent": False}])

    @callback
    def _tomorrow(self) -> None:
        """Name in the evening what is on tomorrow."""
        today = dt_util.now().date().isoformat()
        if not self.ready or self.eved == today or not self._cals or set(self._cals.values()) - set(self.events) or settings.quiet(self.settings, self._clock()) or not chores.remind(self.settings["calEve"], self._clock()):
            return
        self.eved = today
        self.save()
        if next_ := days.on(days.together(self.events), dt_util.now())[1]:
            self._tell([{"k": "days", "clip": "hello", "head": say(self.settings["lang"], "Tomorrow"), "detail": self._dates(next_), "quiet": False, "bare": True, "voice": "soon", "cap": "", "urgent": False}])

    # ---- medicine, feeding and the like

    @callback
    def _doses(self) -> None:
        """Ask until somebody says "Done". People chose the hour themselves, so it is shown in quiet hours too, but without a sound."""
        if not self.plus or not (self.settings["doses"] or self.dosed):
            return
        lang, soft = self.settings["lang"], settings.quiet(self.settings, self._clock())
        for what, mark, rule in (told := doses.step(self.settings["doses"], self.dosed, dt_util.now())):
            if what == "missed":
                self.past = past.add(self.past, time.time(), "doses", say(lang, "Nobody pressed “Done”"), rule["n"])
                continue
            head = say(lang, "Not done yet" if what == "call" else doses.KINDS[rule["k"]])
            self._tell([{"k": "doses", "id": mark, "clip": "hello", "head": head, "detail": rule["n"], "quiet": soft, "bare": True, "tune": "washer", "voice": "dose", "again": 0 if soft else 1, "cap": "", "urgent": False, "still": what == "again", "do": {"key": mark, "can": "done", "label": say(lang, "Done")}}])
        if told:
            self.save()

    def done(self, mark: str) -> str:
        """Somebody did it. The phones stop showing it, so nobody does it twice."""
        if not (seen := self.dosed.get(mark)):
            return "gone"
        if seen["done"] != 1:
            if seen["done"] == 2:  # late, but it is done: no longer something that was missed
                name = next((d["n"] for d in self.settings["doses"] if d["id"] == mark.split("|")[0]), "")
                self.past = [p for p in self.past if p["k"] != "doses" or p["d"] != name or p["at"] < seen["at"]]
            seen["done"] = 1
            self.save()
            for phone in self.phones():
                if settings.gets(self.settings, phone, "doses"):
                    self.hass.async_create_task(self.unsend(phone, mark))
        return ""

    async def unsend(self, phone: str, about: str) -> None:
        with suppress(HomeAssistantError, vol.Invalid):
            await self.hass.services.async_call("notify", phone, mobile.gone(about), blocking=True)

    # ---- a few words from one screen to another

    def rooms(self, screen: str) -> list[dict]:
        """List the other screens that are on now. The one for the children gets nothing."""
        here = set(self.listeners.values())
        return [{"id": k, "n": v["name"]} for k, v in sorted(self.screens.items(), key=lambda s: s[1]["name"].lower()) if k != screen and k in here and v.get("on") and not v.get("kid")]

    def pass_on(self, screen: str, to: str, text: str) -> str:
        """Show it over there. Empty when it worked."""
        text, there = " ".join(text.split())[:60], {r["id"] for r in self.rooms(screen)}
        only = there if not to else there & {to}
        if not text or not only:
            return "gone"
        if time.time() - self.sent.get(screen, 0) < 2:
            return "wait"
        self.sent[screen] = time.time()
        soft = settings.quiet(self.settings, self._clock())
        self._tell([{"k": "note", "clip": "hello", "head": text, "detail": say(self.settings["lang"], "From: {0}", self.screens[screen]["name"]), "quiet": soft, "bare": True, "tune": "hello", "cap": "", "urgent": False}], only)
        return ""

    # ---- good night, good morning, and: is everything okay?

    async def ask(self, what: str, context=None, only: set[str] | None = None, *, spoken: bool = False) -> str:
        """Do it, show it on the screens, and give the answer in words. When a voice assistant says them, the pet makes no sound."""
        if self.busy:
            return ""
        self.busy = True
        try:
            text = await getattr(self, f"_{what}")(context, only, spoken)
        finally:
            self.busy = False
        self.save()
        self.show()
        return text

    def name(self) -> str:
        return settings.pet_name(self.settings)

    def _words(self, *parts: str) -> str:
        """Join what the pet would write into sentences to say."""
        return " ".join(p if p[-1] in ".!?…؟" else p + "." for p in parts if p)

    def _line(self, names: list[str]) -> str:
        comma = "، " if self.settings["lang"] == "ar" else ", "
        return say(self.settings["lang"], "{0} and {1} more", comma.join(names[:2]), len(names) - 2) if len(names) > 3 else comma.join(names)

    def _look_at(self, names: list[str]) -> str:
        return say(self.settings["lang"], "Have a look: {0}", self._line(names))

    def _say(self, clip: str, head: str, detail: str, only=None, *, bare: bool = True, quiet: bool = False, cap: str = "", voice: str = "") -> None:
        lang = self.settings["lang"]
        self._tell([{"k": "ask", "clip": clip, "head": say(lang, head), "detail": detail, "quiet": quiet, "bare": bare, "voice": voice, "cap": say(lang, cap), "urgent": False}], only)

    async def _night(self, context, only, spoken=False) -> str:
        """Switch off, lock and close what people chose, name what is still open, and fall asleep."""
        late = settings.quiet(self.settings, self._clock())
        self.look()
        jobs = night.todo(self.things, self.settings) if self.settings["bye"] else {}

        async def act(kind: str, ids: list[str]) -> None:
            domain, service = night.DO[kind]
            try:
                async with asyncio.timeout(12):
                    await self.hass.services.async_call(domain, service, {"entity_id": ids}, blocking=True, context=context)
            except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
                LOG.warning("Good night: %s did not work for all of %s: %s", service, ", ".join(ids), err)

        await asyncio.gather(*(act(kind, ids) for kind, ids in jobs.items()))
        for _ in range(16 if jobs else 0):  # some devices answer a moment later
            self.look()
            if not night.todo(self.things, self.settings):
                break
            await asyncio.sleep(0.5)
        open_ = night.left(self.things, self.items, self.settings)
        if open_:
            self._say("door", "Before you sleep", self._look_at(open_), only, quiet=late or spoken, voice="look")
        self._say("night", "", "", quiet=late or spoken, bare=False, cap="Good night… sleep tight.")
        night.sleep(self.settings, dt_util.now())
        return self._words(self._look_at(open_) if open_ else "", say(self.settings["lang"], "Good night… sleep tight."))

    async def _morning(self, context, only, spoken=False) -> str:
        night.wake(self.settings, dt_util.now())
        self.look()
        return await self._hello()

    async def _hello(self) -> str:
        """Say good morning, and what matters today: what needs somebody, the weather, the calendar and the lists."""
        self.hailed, lang = dt_util.now().date().isoformat(), self.settings["lang"]
        found, _ = self._found()
        news = [self._look_at(found) if found else "", await self._outside()]
        if today := days.on(days.together(self.events), dt_util.now())[0]:
            news.append(self._dates(today))
        if open_ := self.still():
            news.append(f"{say(lang, 'Still to do')}: {self._line([i['t'] for i in open_])}")
        if coming := [orders.name(o, self.settings["orderWhat"], say(lang, "An order")) for o in orders.board(self.parcels, time.time()) if o["s"] == "out" or orders.due(o, dt_util.now().date()) == "today"]:
            news.append(f"{say(lang, 'Coming today')}: {self._line(coming)}")
        news = [n for n in news if n]
        self._say("washer", "Good morning!", self._words(*news[:3]) if len(news) > 1 else "".join(news), quiet=settings.quiet(self.settings, self._clock()), voice="morning")
        return self._words(say(lang, "Good morning!"), *news)

    async def _outside(self) -> str:
        """Tell in a few words how the weather will be today."""
        here = discover.weather(self.things, self.settings)
        now = self.hass.states.get(here.eid) if here else None
        if not now or not int(now.attributes.get("supported_features") or 0) & 1:  # it gives no days
            return ""
        try:
            async with asyncio.timeout(8):
                got = await self.hass.services.async_call("weather", "get_forecasts", {"entity_id": here.eid, "type": "daily"}, blocking=True, return_response=True)
            day = got[here.eid]["forecast"][0]
        except (HomeAssistantError, vol.Invalid, TimeoutError, KeyError, IndexError, TypeError) as err:
            LOG.debug("The weather did not answer: %s", err)
            return ""
        lang, warm = self.settings["lang"], day.get("temperature")
        text = say(lang, "Up to {0} today", f"{round(warm)}°") if isinstance(warm, int | float) else ""
        sky = {"rain": "Take an umbrella!", "storm": "Take an umbrella!", "snow": "It will snow!"}.get(discover.SEEN.get(day.get("condition"), ""), "")
        return self._words(text, say(lang, sky)) if sky else text

    @callback
    def _hail(self) -> None:
        """Say good morning once a day, by itself: at the time people chose, or when somebody moves after it."""
        s, now = self.settings, dt_util.now()
        if not self.plus or not s["morn"] or s["hush"] or self.busy or self.hailed == now.date().isoformat() or self._clock() < s["morn"]:
            return
        if s["mornBy"]:
            t = next((t for t in self.things if t.key == s["mornBy"]), None)
            state = self.hass.states.get(t.eid) if t else None
            begun = now.replace(hour=int(s["morn"][:2]), minute=int(s["morn"][3:]), second=0, microsecond=0)
            if not state or (now - begun).total_seconds() > 5 * 60 * 60 or not (state.state == "on" or (state.state == "off" and state.last_changed > begun)):
                return
        elif not chores.remind(s["morn"], self._clock()):
            return
        self.hailed = now.date().isoformat()  # only once, also when it takes a while
        self.save()
        self.hass.async_create_task(self._hello())

    async def _check(self, context, only, spoken=False) -> str:
        self.look()
        found, seen = self._found()
        if found:
            clip, head, detail, voice = "door", "Please have a look", self._line(found), "look"
        elif seen:
            clip, head, detail, voice = "washer", "Nothing needs you!", say(self.settings["lang"], "I checked 1 device" if seen == 1 else "I checked {0} devices", seen), "fine"
        else:
            clip, head, detail, voice = "washer", "I watch nothing yet", "", ""
        self._say(clip, head, detail, only, quiet=spoken or settings.quiet(self.settings, self._clock()), voice=voice)
        return self._look_at(found) + "." if found else self._words(say(self.settings["lang"], head), detail)

    def _found(self) -> tuple[list[str], int]:
        return night.check(self.things, self.items, self.settings, set(self.watch.since))

    def head(self, alert: dict) -> str:
        return alert["head"] or say(self.settings["lang"], HEADS.get(alert["clip"], ""))

    @callback
    def hear(self, what: str, data: dict | None = None) -> None:
        for act in list(self.hears):
            act(what, data or {})

    # ---- phones, only the ones people chose

    def phones(self) -> dict[str, str]:
        """List the phones with the Home Assistant app that can get messages."""
        names = {f"mobile_app_{slugify(n)}": n for e in self.hass.config_entries.async_entries("mobile_app") if (n := e.data.get("device_name"))}
        return {s: names.get(s) or s.removeprefix("mobile_app_").replace("_", " ").capitalize() for s in sorted(self.hass.services.async_services_for_domain("notify")) if s.startswith("mobile_app_")}

    def holders(self) -> list[dict]:
        """List the phones for people to choose from: what each one is, whose it is, and which cannot get messages yet."""
        whose = {s.attributes.get("user_id"): s.attributes.get("friendly_name") or "" for s in self.hass.states.async_all("person")}
        can, more = self.phones(), {}
        for e in self.hass.config_entries.async_entries("mobile_app"):
            if name := e.data.get("device_name"):
                more[f"mobile_app_{slugify(name)}"] = {"n": name, "t": mobile.kind(e.data), "w": whose.get(e.data.get("user_id")) or ""}
        out = [{"id": k, "n": n, "t": "", "w": ""} | more.get(k, {}) for k, n in can.items()]
        out += [{"id": k, "off": 1} | v for k, v in more.items() if k not in can and v["t"]]  # its app may not show messages yet
        return sorted(out, key=lambda p: ("off" in p, p["n"].casefold()))

    def _system(self, phone: str) -> str:
        """Tell whether it is an iPhone or an Android phone."""
        return next((mobile.system(e.data.get("os_name", "")) for e in self.hass.config_entries.async_entries("mobile_app") if (n := e.data.get("device_name")) and f"mobile_app_{slugify(n)}" == phone), "")

    def _began(self, item_id: str) -> float:
        """Tell since when it is wet or burning there. 0 when it is over."""
        return max((self.watch.since.get(k, 0) for i in self.items if i.id == item_id for k in i.keys), default=0)

    @callback
    def write(self, head: str, alert: dict) -> None:
        """Tell the phones, with what can be done about it."""
        k, about = alert.get("k", ""), alert.get("id") or alert["clip"]
        to = [p for p in self.phones() if settings.gets(self.settings, p, k) or (alert.get("phone") and self.settings["phones"].get(p))]
        if not to:
            return
        if k in SAFE:
            if (began := self._began(about)) and self.seen.get(about) == began:  # somebody said that they know
                return
            self.seen.pop(about, None)
        lang, wants = self.settings["lang"], []
        if offer := alert.get("do"):
            wants.append((offer["key"], offer["can"], offer["label"], offer["can"] != "done"))
        if about and k in SAFE:
            wants.append((about, "seen", say(lang, "I know, thank you"), False))
        if k in REST and alert.get("id") and alert["clip"] != "relief":
            wants.append((alert["id"], "rest", say(lang, "Not today"), False))
        now, buttons = time.time(), []
        for key, can, label, safe in wants:
            name = secrets.token_urlsafe(12)
            self.offers = {n: v for n, v in self.offers.items() if v[0] > now} | {name: (now + mobile.LIVES, key, can)}
            buttons.append((name, label, safe))
        camera = mobile.eye(self.things, alert.get("at") or about) if k in ("camera", "guard") and self.settings["phonePic"] else ""
        for phone in to:
            self.hass.async_create_task(self.send(phone, head, alert["detail"], about, k, urgent=alert["urgent"], loud=settings.gets(self.settings, phone, "loud"), camera=camera, buttons=tuple(buttons)))

    async def send(self, phone: str, head: str, detail: str, about: str, kind: str = "", **more) -> bool:
        what = mobile.message(settings.pet_name(self.settings), head, detail, about, kind, on=self._system(phone), **more)
        try:
            await self.hass.services.async_call("notify", phone, what, blocking=True)
        except (HomeAssistantError, vol.Invalid) as err:
            LOG.warning("A message did not reach the phone %s: %s", phone, err)
            return False
        return True

    async def act(self, name: str, context) -> str:
        """Do what a button promised, with the rights of whoever pressed it. Empty when it worked."""
        until, key, can = self.offers.get(name, (0, "", ""))
        if not can or time.time() > until:
            return "gone"
        if can == "seen":
            self.seen[key] = self._began(key)
            return ""
        if can == "done":
            return self.done(key)
        if can == "rest":
            self.watch.rest(key, _morning().timestamp(), time.time())
            self.save()
            self.hear("changed")
            return ""
        eid = next((t.eid for t in self.things if t.key == key), None)
        state = self.hass.states.get(eid) if eid else None
        if not self.settings["act"].get(key) or not state or state.state in ("unavailable", "unknown"):
            return "gone"
        domain, service = ACTS[can]
        try:
            await self.hass.services.async_call(domain, service, {"entity_id": eid}, blocking=True, context=context)
        except (HomeAssistantError, vol.Invalid) as err:
            LOG.warning("%s did not work for %s: %s", service, eid, err)
            return "failed"
        return ""

    async def pressed(self, event) -> None:
        """Somebody pressed a button in a message on a phone."""
        action = str(event.data.get("action", ""))
        if not action.startswith(mobile.ACTION):
            return
        name = action.removeprefix(mobile.ACTION)
        key, can = self.offers.get(name, (0, "", ""))[1:]
        if await self.act(name, event.context) and can != "seen":  # whoever is away must not believe that the door is locked
            lang = self.settings["lang"]
            for phone in self.phones():
                if self.settings["phones"].get(phone):
                    await self.send(phone, say(lang, "That did not work. Please check it yourself."), "", key or "button", "", urgent=True)

    # ---- the screens

    def public(self, screen: str) -> dict:
        """Give a screen what it needs, and nothing about the home."""
        mine = self.screens.get(screen, {})
        s = self.settings
        out = {k: s[k] for k in ("vol", "talk", "talker", "cap", "calm", "h24", "after", "done", "pet", "season", "moon", "xmas", "easter")} | {"kids": s["kids"] and self.corner, "lang": s["lang"] or "en", "wall": settings.wall_of(s, bool(self.plus), self.photo_mark, self.art.here), "photo": self.photo_at() if s["wall"] == "mine" else (self.art.public(s["wall"]) or {}).get("at", "")}
        today = dt_util.now().date()
        out |= {"day": today.isoformat(), "bday": settings.born(s, today) if self.plus else [], "plus": self.plus or None, "own": self.own, "engine": self.licence.moves or None}  # for the clothes of the season
        if not self.plus:
            out["season"] = {}
        out["asks"] = night.asks(self.items, s, self._clock()) if self.plus else []
        if self.plus and self._chores and not settings.quiet(s, self._clock()):
            out["asks"] = [*out["asks"], "todo"]
        if self.plus and self._cals and not settings.quiet(s, self._clock()):
            out["asks"] = [*out["asks"], "days"]
        if self._orders and not mine.get("kid") and not settings.quiet(s, self._clock()):  # not for the children: it may be their present
            out["asks"] = [*out["asks"], "orders"]
        if self.plus and s["notes"] and mine.get("on") and not mine.get("kid") and not settings.quiet(s, self._clock()) and self.rooms(screen):
            out["asks"] = [*out["asks"], "send"]
        out["v"] = VERSION  # a page that is open since before an update can see it
        out["mood"] = self.mood if self.mood == "worry" or not s["done"] or not settings.quiet(s, self._clock()) else "night"
        out["past"] = bool(past.today(self.past, time.time())) and not settings.quiet(s, self._clock()) and not mine.get("kid")
        out["timer"], out["timers"] = bool(s["timer"]), [t["id"] for t in self.timers]
        out["sky"] = (self.sky or "") if s["sky"] else ""
        out |= self.outside(mine) | settings.playtime(mine, self._clock(), self.corner)
        return out | {"name": settings.pet_name(s), "on": bool(mine.get("on")), "new": bool(mine.get("on") and not mine.get("home")), "look": mine.get("look") or s["look"], "after": mine.get("after") or s["after"], "quiet": settings.quiet(s, self._clock())}

    def wears(self) -> str:
        """Name the clothes of today."""
        return seasons.suit(self.settings, dt_util.now().date()) if self.plus else ""

    @callback
    def show(self, always: bool = False) -> None:
        """Tell the screens about new choices, or that quiet time began or ended."""
        for send, screen in list(self.listeners.items()):
            now = self.public(screen)
            if always or self._last.get(send) != now:
                self._last[send] = now
                send({"type": "state", "state": now})

    @callback
    def join(self, screen: str, name: str, send) -> None:
        if screen not in self.screens:
            if len(self.screens) >= SCREENS:  # forget the one not seen for longest, never one in use
                idle = [k for k, v in self.screens.items() if not v.get("on")]
                if not idle:
                    return
                self.screens.pop(min(idle, key=lambda k: self.screens[k].get("seen", 0)))
            self.screens[screen] = {"name": name, "on": 0}
        self.screens[screen]["seen"] = int(time.time())
        self.listeners[send] = screen
        self.save()

    def moved(self, screen: str) -> int | None:
        """Tell how far the pet is with moving in there: 100 when it lives there, nothing before it began."""
        return 100 if self.screens[screen].get("home") else self.waking.get(screen)

    @callback
    def choose(self, change: dict, screens: dict) -> None:
        """Take over new choices, from the settings pages or from a screen that may change them."""
        before, old = settings.pet_name(self.settings), self.settings["doses"]
        if change.get("share") in (1, True) and not self.settings["done"] and not self.numbers["since"]:
            self.numbers["since"] = time.time()
        self.settings |= settings.clean(change)
        doses.skip(old, self.settings["doses"], self.dosed, dt_util.now())
        if "pet" in change:
            self.wish = ""  # the one chosen last counts
        self.fit()
        if before != (name := settings.pet_name(self.settings)):
            devices = dr.async_get(self.hass)
            for entry in self.hass.config_entries.async_entries(DOMAIN):
                if device := devices.async_get_device_by_identifier((DOMAIN, DOMAIN), entry.entry_id):
                    devices.async_update_device(device.id, name=name)
        for key, new in screens.items():
            screen = self.screens.get(key)
            if not screen or not isinstance(new, dict):
                continue
            if new.get("forget"):
                self.screens.pop(key)
                continue
            if new.get("on") in (0, 1):
                if new["on"] and not screen.get("on"):
                    screen["home"] = 0
                    self.waking.pop(key, None)
                screen["on"] = int(new["on"])
            screen |= settings.kid(new) | settings.facts(new)
            if new.get("tune") in tune.ALLOW and type(new["tune"]) is int:  # who may change settings on it
                screen["tune"], screen["tuneTill"] = int(new["tune"] == 1), time.time() + tune.SOON if new["tune"] == 10 else 0
            if new.get("look") in LOOKS:
                screen["look"] = new["look"]
            if type(new.get("after")) is int and 1 <= new["after"] <= 120:
                screen["after"] = new["after"]
            if isinstance(new.get("name"), str) and new["name"].strip():
                screen["name"] = new["name"].strip()[:60]
        self.art.settle()
        self.save()
        self.look()
        self.feel()
        self.show()
        self.shows.facts()
        self.voice.look()
        self.hear("changed")

    def may_tune(self, screen: str) -> bool:
        """Tell whether settings can be changed on this screen: the owner allowed it, for good or for ten minutes. Never on one for the children."""
        mine = self.screens.get(screen, {})
        return bool(mine.get("on") and not mine.get("kid") and (mine.get("tune") or mine.get("tuneTill", 0) > time.time()))

    def all(self) -> dict:
        """Give the settings pages everything."""
        here = set(self.listeners.values())
        old = {k for send, k in self.listeners.items() if self.ran.get(send, VERSION) != VERSION}
        return {
            "version": VERSION,
            "plus": self.plus or None,
            "own": self.own,
            "engine": self.licence.moves or None,
            "keys": self.licence.about(),
            "trial": self.licence.free_days(),
            "restart": self.waiting,
            "next": self.news.public(),
            "photo": self.photo_at(),
            "art": self.art.public(self.settings["wall"]),
            "corner": self.corner,
            "sky": self.sky,
            "mood": self.mood,
            "skies": self.skies(),
            "bed": night.public(self.things, self.settings),
            "settings": {k: v for k, v in self.settings.items() if k not in ("known", "since", "nap")},
            "lists": [{"id": t.key, "n": t.name, "r": t.area} for t in chores.offers(self.things)][:200],
            "cals": [{"id": t.key, "n": t.name, "r": t.area} for t in days.offers(self.things)][:200],
            "parcels": [{"id": o["id"], "n": o["n"], "r": o["r"], "k": o["kind"], "sure": int(orders.likely(o)), "many": len(orders.board({"": self.parcels[o["id"]]}, time.time())) if o["id"] in self.parcels else None} for o in orders.offers(self.things)][:200],
            "pray": [{"id": k, "n": v["n"], "at": {n: at.astimezone(dt_util.now().tzinfo).strftime("%H:%M") if (at := prayer.moment(now.state if (now := self.hass.states.get(t.eid)) else None)) else "" for n, t in v["at"].items()}} for k, v in prayer.sources(self.things).items()],
            "items": [i.public() | ({"rest": 1} if self.watch.resting(i, time.time()) else {}) for i in self.items],
            "choices": discover.choices(self.things),
            "phones": self.holders(),
            "moves": [{"id": t.key, "n": t.name, "r": t.area} for t in discover.moves(self.things)][:200],
            "past": self.happened(),
            "removed": discover.removed(self.things, self.settings),
            "screens": [{"id": k, "name": v["name"], "on": int(bool(v.get("on"))), "look": v.get("look") or self.settings["look"], "after": v.get("after") or self.settings["after"], "here": int(k in here), "wake": self.moved(k), "show": int(is_show(k)), "old": int(k in old), "face": self.shows.face(k), "sky": self.shows.skies(k), "looks": self.shows.looks(k), "tunes": self.shows.tunes(k), "tune": 1 if v.get("tune") else 10 if v.get("tuneTill", 0) > time.time() else 0, **{n: v.get(n, d) for n, d in (settings.KID | settings.FACTS).items()}} for k, v in sorted(self.screens.items(), key=lambda x: -x[1].get("seen", 0))],
        }

    async def start(self) -> None:
        @callback
        def began(_hass) -> None:
            self.ready = True
            self.look()
            self._over()
            self._tick()
            self.show(always=True)
            self.hass.async_create_background_task(self.news.look(), "muzoo news")
            self.art.settle()

        @callback
        def again(_now) -> None:
            self.look()
            self.hass.async_create_background_task(self.news.look(), "muzoo news")
            self.art.settle()

        self._stops = [
            async_at_started(self.hass, began),
            async_track_time_interval(self.hass, self._tick, timedelta(seconds=15)),
            async_track_time_interval(self.hass, again, timedelta(minutes=5)),
            self.hass.bus.async_listen("mobile_app_notification_action", self.pressed),
        ]
        self.shows.start()
        self.look()

    async def stop(self) -> None:
        self.over = True
        self.art.stop()
        for stop in self._stops:
            stop()
        if self._stop_states:
            self._stop_states()
        if self._stop_timer:
            self._stop_timer()
        if self._stop_chores:
            self._stop_chores()
        if self._stop_cals:
            self._stop_cals()
        if self._stop_orders:
            self._stop_orders()
        self.voice.stop()
        await self.shows.stop()
        await self.store.async_save(self._kept())
        for send in list(self.listeners):
            send({"type": "state", "state": self.public("") | {"on": False}})


def _muzoo(hass, connection, msg):
    muzoo = hass.data.get(DOMAIN)
    if not muzoo:
        connection.send_error(msg["id"], "not_ready", "Muzoo is not running")
    return muzoo


@websocket_api.websocket_command({vol.Required("type"): "muzoo/listen", vol.Required("screen"): vol.All(str, vol.Length(8, 40)), vol.Optional("name", default="Screen"): vol.All(str, vol.Length(1, 60)), vol.Optional("v", default=""): vol.All(str, vol.Length(max=20))})
@callback
def ws_listen(hass, connection, msg) -> None:
    """A screen is here and wants to know."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return

    def send(data) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], data))

    muzoo.ran[send] = msg["v"]  # nothing: from before 0.47.0
    muzoo.join(msg["screen"], msg["name"], send)

    @callback
    def leave() -> None:
        hass.data[DOMAIN + "_listeners"].pop(send, None)
        hass.data.get(DOMAIN + "_ran", {}).pop(send, None)
        if now := hass.data.get(DOMAIN):
            now._last.pop(send, None)
            if msg["screen"] not in now.listeners.values():
                now.kids.discard(msg["screen"])

    connection.subscriptions[msg["id"]] = leave
    connection.send_result(msg["id"])
    send({"type": "state", "state": muzoo.public(msg["screen"])})
    muzoo.catch_up(msg["screen"], send)


@websocket_api.websocket_command({vol.Required("type"): "muzoo/get"})
@websocket_api.require_admin
@callback
def ws_get(hass, connection, msg) -> None:
    """Everything the settings pages show."""
    if muzoo := _muzoo(hass, connection, msg):
        muzoo.look()
        connection.send_result(msg["id"], muzoo.all())
        hass.async_create_background_task(muzoo.news.look(), "muzoo news")


@websocket_api.websocket_command({vol.Required("type"): "muzoo/set", vol.Optional("settings"): dict, vol.Optional("screens"): dict})
@websocket_api.require_admin
@callback
def ws_set(hass, connection, msg) -> None:
    """Take over new choices."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    muzoo.choose(msg.get("settings", {}), msg.get("screens", {}))
    connection.send_result(msg["id"], muzoo.all())


@websocket_api.websocket_command({vol.Required("type"): "muzoo/photo", vol.Required("data"): vol.All(str, vol.Length(max=photo.MOST * 4 // 3 + 4))})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_photo(hass, connection, msg) -> None:
    """People's own picture for the wall. Empty removes it."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    data = photo.unpack(msg["data"])
    if msg["data"] and (not data or not muzoo.plus):
        connection.send_error(msg["id"], "wrong", "This is not a picture I can use")
        return
    try:
        await muzoo.hang(data)
    except OSError as err:
        LOG.warning("The picture could not be kept: %s", err)
        connection.send_error(msg["id"], "full", "It could not be kept")
        return
    connection.send_result(msg["id"], muzoo.all())


@websocket_api.websocket_command({vol.Required("type"): "muzoo/art", vol.Optional("pick", default=""): vol.All(str, vol.Length(max=20))})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_art(hass, connection, msg) -> None:
    """The wallpapers by artists: their list, or one of them to look at. Only this asks the internet for them."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    try:
        connection.send_result(msg["id"], {"art": await muzoo.art.pick(msg["pick"])} if msg["pick"] else {"list": await muzoo.art.all()})
    except parcel.Broken as err:
        LOG.debug("The wallpapers did not come: %s", err)
        connection.send_error(msg["id"], "away", "The pictures did not come")


@websocket_api.websocket_command({vol.Required("type"): "muzoo/wake", vol.Required("screen"): str, vol.Required("at"): vol.All(int, vol.Range(min=-1, max=100))})
@callback
def ws_wake(hass, connection, msg) -> None:
    """A screen tells how far the pet is with moving in."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    screen = muzoo.screens.get(msg["screen"])
    if screen and screen.get("on") and not screen.get("home"):
        muzoo.waking[msg["screen"]] = msg["at"]
        if msg["at"] == 100:
            screen["home"] = 1
            muzoo.waking.pop(msg["screen"])
            muzoo.save()
            muzoo.show()
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "muzoo/kids", vol.Required("screen"): str, vol.Required("open"): bool})
@callback
def ws_kids(hass, connection, msg) -> None:
    """The kids' corner opens or closes. Smoke and leaks reach that screen even when the pet does not live there."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    if msg["open"] and msg["screen"] in muzoo.listeners.values():
        muzoo.kids.add(msg["screen"])
    else:
        muzoo.kids.discard(msg["screen"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "muzoo/wakes"})
@websocket_api.require_admin
@callback
def ws_wakes(hass, connection, msg) -> None:
    """The setup page follows the screens while the pet moves in."""
    if muzoo := _muzoo(hass, connection, msg):
        here = set(muzoo.listeners.values())
        connection.send_result(msg["id"], {k: {"wake": muzoo.moved(k), "here": int(k in here)} for k in muzoo.screens})


@websocket_api.websocket_command({vol.Required("type"): "muzoo/hello"})
@websocket_api.require_admin
@callback
def ws_hello(hass, connection, msg) -> None:
    """Say hello on every screen, to see that they all work."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    lang = muzoo.settings["lang"]
    to = {screen for screen in muzoo.listeners.values() if muzoo.screens.get(screen, {}).get("on")}
    for send, screen in list(muzoo.listeners.items()):
        if screen in to:
            send({"type": "alert", "alert": {"clip": "hello", "head": say(lang, "Hi, I’m {0}!", settings.pet_name(muzoo.settings)), "detail": "", "quiet": False, "cap": say(lang, "Hi! I’m so happy to be here!"), "urgent": False}})
    connection.send_result(msg["id"], {"screens": len(to)})


# what can be tried out on a screen: the clips, and what is only looked at
SCENES = {*HEADS, "hello", "pray", "hug", "purr", "tickle"}
LOOK_AT = ("sky", "mood", "way", "wear", "treat", "game")  # games only on an Echo Show


@websocket_api.websocket_command(
    {
        vol.Required("type"): "muzoo/scene",
        vol.Required("screen"): vol.All(str, vol.Length(8, 40)),
        vol.Required("clip"): vol.In(sorted(SCENES)),
        vol.Optional("head", default=""): vol.All(str, vol.Length(max=120)),
        vol.Optional("detail", default=""): vol.All(str, vol.Length(max=160)),
        vol.Optional("cap", default=""): vol.All(str, vol.Length(max=160)),
        vol.Optional("bare", default=False): bool,
        vol.Optional("quiet", default=False): bool,
        vol.Optional("voice", default=""): vol.All(str, vol.Match(r"^[a-z]{0,12}$")),
        vol.Optional("look"): {vol.Required("k"): vol.In(LOOK_AT), vol.Required("v"): vol.All(str, vol.Match(r"^[a-z0-9_-]{1,24}$"))},
    }
)
@websocket_api.require_admin
@callback
def ws_scene(hass, connection, msg) -> None:
    """Show one scene on one screen, to see what it looks like. Nothing is written down, and nothing at home changes."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    to = [send for send, screen in muzoo.listeners.items() if screen == msg["screen"]] if muzoo.screens.get(msg["screen"], {}).get("on") else []
    if not to:
        connection.send_error(msg["id"], "away", "This screen is not here now")
        return
    night_ = settings.quiet(muzoo.settings, muzoo._clock())
    alert = {k: msg[k] for k in ("clip", "head", "detail", "cap", "bare", "voice")} | {"quiet": msg["quiet"] or night_, "urgent": False, "try": True} | ({"look": msg["look"]} if "look" in msg else {})
    for send in to:
        send({"type": "alert", "alert": alert})
    connection.send_result(msg["id"], {"quiet": int(night_)})


@websocket_api.websocket_command({vol.Required("type"): "muzoo/phone", vol.Required("phone"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_phone(hass, connection, msg) -> None:
    """Write to one phone, to see that it works."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    lang = muzoo.settings["lang"]
    if msg["phone"] in muzoo.phones() and await muzoo.send(msg["phone"], say(lang, "Hi, I’m {0}!", settings.pet_name(muzoo.settings)), say(lang, "From now on I write to you here when something matters."), "hello"):
        connection.send_result(msg["id"])
    else:
        connection.send_error(msg["id"], "failed", "The message could not be sent")


@websocket_api.websocket_command({vol.Required("type"): "muzoo/did", vol.Required("screen"): str, vol.Required("what"): vol.In(["touched", "ok"])})
@callback
def ws_did(hass, connection, msg) -> None:
    """Somebody touched the pet, or pressed OK."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    screen, now = muzoo.screens.get(msg["screen"]), time.time()
    if screen and screen.get("on") and now - muzoo.did.get(key := (msg["screen"], msg["what"]), 0) >= 1:
        muzoo.did[key] = now
        muzoo.hear(msg["what"], {"screen": screen["name"]})
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "muzoo/ask", vol.Required("screen"): str, vol.Required("what"): vol.In(["night", "morning", "check"])})
@websocket_api.async_response
async def ws_ask(hass, connection, msg) -> None:
    """Somebody pressed "Good night" or another question on a screen. Only what is offered there now works."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    if not muzoo.screens.get(msg["screen"], {}).get("on") or msg["what"] not in muzoo.public(msg["screen"])["asks"]:
        connection.send_error(msg["id"], "gone", "This is not possible now")
        return
    await muzoo.ask(msg["what"], connection.context(msg), {msg["screen"]})
    connection.send_result(msg["id"])


def _morning():
    """Give the next early morning, at least four hours away: "today" ends when people have slept."""
    now = dt_util.now()
    at = now.replace(hour=5, minute=0, second=0, microsecond=0)
    return at if at - now > timedelta(hours=4) else at + timedelta(days=1)


@websocket_api.websocket_command({vol.Required("type"): "muzoo/again", vol.Required("device"): str})
@websocket_api.require_admin
@callback
def ws_again(hass, connection, msg) -> None:
    """Take "Not today" back."""
    if muzoo := _muzoo(hass, connection, msg):
        muzoo.watch.rest(msg["device"], 0, time.time())
        muzoo.save()
        connection.send_result(msg["id"], muzoo.all())


@websocket_api.websocket_command({vol.Required("type"): "muzoo/timer", vol.Required("screen"): str, vol.Optional("start"): vol.In(list(timer.KINDS)), vol.Optional("min"): vol.All(int, vol.Range(min=1, max=timer.LONGEST)), vol.Optional("stop"): str})
@callback
def ws_timer(hass, connection, msg) -> None:
    """Start or stop a timer on a screen, or see what runs."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    if not muzoo.screens.get(msg["screen"], {}).get("on") or not muzoo.settings["timer"]:
        connection.send_error(msg["id"], "gone", "This is not possible now")
        return
    if ("start" in msg and "min" in msg or "stop" in msg) and not muzoo.set_timer(msg.get("start", ""), msg.get("min", 0), msg.get("stop", "")):
        connection.send_error(msg["id"], "full", "Too many timers")
        return
    connection.send_result(msg["id"], {"timers": timer.left(muzoo.timers, time.time())})


@websocket_api.websocket_command({vol.Required("type"): "muzoo/past", vol.Required("screen"): str})
@callback
def ws_past(hass, connection, msg) -> None:
    """Somebody asks a screen what they missed."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    if not muzoo.screens.get(msg["screen"], {}).get("on") or not muzoo.public(msg["screen"])["past"]:
        connection.send_error(msg["id"], "gone", "This is not possible now")
        return
    connection.send_result(msg["id"], {"past": muzoo.happened()[: past.BOARD]})


@websocket_api.websocket_command({vol.Required("type"): "muzoo/send", vol.Required("screen"): str, vol.Optional("to", default=""): vol.All(str, vol.Length(max=40)), vol.Optional("text"): vol.All(str, vol.Length(max=200))})
@callback
def ws_send(hass, connection, msg) -> None:
    """Somebody wants to tell another screen something. Without a text: which screens there are."""
    if not (muzoo := _todo(hass, connection, msg, "send")):
        return
    if "text" in msg and (why := muzoo.pass_on(msg["screen"], msg["to"], msg["text"])):
        connection.send_error(msg["id"], why, "This is not possible now")
        return
    connection.send_result(msg["id"], {"rooms": muzoo.rooms(msg["screen"])})


def _todo(hass, connection, msg, what="todo"):
    """Only a screen that offers the lists or the calendar now gets them."""
    if muzoo := _muzoo(hass, connection, msg):
        if muzoo.screens.get(msg["screen"], {}).get("on") and what in muzoo.public(msg["screen"])["asks"]:
            return muzoo
        connection.send_error(msg["id"], "gone", "This is not possible now")
    return None


@websocket_api.websocket_command({vol.Required("type"): "muzoo/todo", vol.Required("screen"): str})
@websocket_api.async_response
async def ws_todo(hass, connection, msg) -> None:
    """Somebody wants to see what is still to do."""
    if muzoo := _todo(hass, connection, msg):
        await asyncio.gather(*(muzoo.read(eid) for eid in list(muzoo._chores)))
        items = muzoo.still()
        connection.send_result(msg["id"], {"items": items[: chores.MOST], "more": max(0, len(items) - chores.MOST)})


@websocket_api.websocket_command({vol.Required("type"): "muzoo/days", vol.Required("screen"): str})
@websocket_api.async_response
async def ws_days(hass, connection, msg) -> None:
    """Somebody wants to see what is on today and tomorrow."""
    if muzoo := _todo(hass, connection, msg, "days"):
        await asyncio.gather(*(muzoo.dates(eid) for eid in list(muzoo._cals) if time.time() - muzoo._read_at.get(eid, 0) > 60))
        if muzoo._cals and not muzoo.events:
            connection.send_error(msg["id"], "failed", "No calendar answers")
            return
        today, tomorrow = days.on(days.together(muzoo.events), dt_util.now())
        plain = lambda events, first: [{"t": e["t"], "at": "" if e["all"] or first and e["start"].date() < dt_util.now().date() else e["start"].strftime("%H:%M")} for e in events[: days.MOST]]  # noqa: E731
        connection.send_result(msg["id"], {"today": plain(today, True), "tomorrow": plain(tomorrow, False)})


@websocket_api.websocket_command({vol.Required("type"): "muzoo/orders", vol.Required("screen"): str})
@websocket_api.async_response
async def ws_orders(hass, connection, msg) -> None:
    """Somebody wants to see where the orders are."""
    if muzoo := _todo(hass, connection, msg, "orders"):
        await asyncio.gather(*(muzoo.fetch(o) for o in list(muzoo._orders) if o["kind"] != "seventeentrack" or o["id"] not in muzoo.parcels))
        if not muzoo.parcels:
            connection.send_error(msg["id"], "failed", "Nothing answers")
            return
        items = muzoo.board()
        connection.send_result(msg["id"], {"items": items[: orders.MOST], "more": max(0, len(items) - orders.MOST)})


@websocket_api.websocket_command({vol.Required("type"): "muzoo/tick", vol.Required("screen"): str, vol.Required("item"): str, vol.Required("done"): bool})
@websocket_api.async_response
async def ws_tick(hass, connection, msg) -> None:
    """Somebody ticked something off. The rights of the person signed in there count."""
    if not (muzoo := _todo(hass, connection, msg)):
        return
    try:
        await muzoo.tick(msg["screen"], msg["item"], msg["done"], connection.context(msg))
    except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
        LOG.warning("Something could not be ticked off: %s", err)
        connection.send_error(msg["id"], "failed", "It did not work")
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "muzoo/do", vol.Required("do"): str})
@websocket_api.async_response
async def ws_do(hass, connection, msg) -> None:
    """Somebody pressed the button on an alert. The rights of the person signed in there count."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    if why := await muzoo.act(msg["do"], connection.context(msg)):
        connection.send_error(msg["id"], why, "It did not work" if why == "failed" else "This is not possible any more")
        return
    connection.send_result(msg["id"])


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/key", vol.Required("key"): vol.All(str, vol.Length(max=200)), vol.Optional("back", default=""): vol.All(str, vol.Length(max=20))})
@websocket_api.async_response
async def ws_key(hass, connection, msg) -> None:
    """Switch a key on in this home. Without a key: give one back, or all."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    why = await (muzoo.licence.use(msg["key"]) if msg["key"].strip() else muzoo.licence.free(msg["back"]))
    connection.send_result(msg["id"], muzoo.all() | {"why": why})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/try"})
@websocket_api.async_response
async def ws_try(hass, connection, msg) -> None:
    """Start the seven free days of Plus."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    why = await muzoo.licence.begin()
    connection.send_result(msg["id"], muzoo.all() | {"why": why})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/restart"})
@websocket_api.async_response
async def ws_restart(hass, connection, msg) -> None:
    """Somebody pressed "Restart now". Home Assistant looks over its own settings first, and stays up when they have a mistake."""
    if not _muzoo(hass, connection, msg):
        return
    why = ""
    try:
        await hass.services.async_call("homeassistant", "restart", blocking=True, context=connection.context(msg))
    except HomeAssistantError:
        why = "check"
    connection.send_result(msg["id"], {"why": why})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/update"})
@websocket_api.async_response
async def ws_update(hass, connection, msg) -> None:
    """Somebody pressed "Update" in the settings. Nothing restarts."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    why = await muzoo.news.fetch(connection.context(msg))
    connection.send_result(msg["id"], muzoo.all() | {"why": why})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/later", vol.Required("v"): vol.Match(r"^\d+\.\d+\.\d+$")})
@callback
def ws_later(hass, connection, msg) -> None:
    """Somebody pressed "Not now" on the card for a new version. That counts for the whole home."""
    if muzoo := _muzoo(hass, connection, msg):
        muzoo.news.answered(msg["v"])
        connection.send_result(msg["id"])


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/far", vol.Optional("next", default=False): bool})
@callback
def ws_far(hass, connection, msg) -> None:
    """How much of Plus, or of the new version, has arrived? Asked while somebody waits for it."""
    if muzoo := _muzoo(hass, connection, msg):
        connection.send_result(msg["id"], {"far": muzoo.news.far if msg["next"] else muzoo.licence.far})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/shop"})
@websocket_api.async_response
async def ws_shop(hass, connection, msg) -> None:
    """Can Plus be bought today?"""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    connection.send_result(msg["id"], {"open": await muzoo.licence.selling()})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/buy", vol.Required("ticket"): vol.Match(r"^([0-9a-f]{32})?$")})
@websocket_api.async_response
async def ws_buy(hass, connection, msg) -> None:
    """Somebody went to the shop from here: fetch the key when it is paid."""
    if not (muzoo := _muzoo(hass, connection, msg)):
        return
    how = await muzoo.licence.buying(msg["ticket"])
    connection.send_result(msg["id"], muzoo.all() | how)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "muzoo/cast", vol.Optional("on"): bool})
@websocket_api.async_response
async def ws_cast(hass, connection, msg) -> None:
    """Tell whether Google screens can show the pet, or change it."""
    if not _muzoo(hass, connection, msg):
        return
    if "on" in msg:
        await cast.put(hass, msg["on"])
    connection.send_result(msg["id"], {"on": await cast.ready(hass), "url": cast.URL})


SAY = vol.Schema(
    {
        vol.Required("text"): vol.All(vol.Coerce(str), vol.Length(min=1)),
        vol.Optional("detail", default=""): vol.Coerce(str),
        vol.Optional("feeling", default="happy"): vol.In(list(FEEL)),
        vol.Optional("screen"): str,
        vol.Optional("phone", default=False): vol.Boolean(),
        vol.Optional("always", default=False): vol.Boolean(),
    }
)


async def say_it(call) -> None:
    """Let automations and scripts speak through the pet."""
    muzoo = call.hass.data.get(DOMAIN)
    if not muzoo or not muzoo.settings["done"]:
        raise ServiceValidationError("Please finish the setup in the sidebar first")
    data, only = call.data, None
    if name := data.get("screen", "").strip().lower():
        only = {k for k, v in muzoo.screens.items() if v["name"].lower() == name}
        if not only:
            raise ServiceValidationError(f"There is no screen called {data['screen']}")
    if data["always"] or not settings.quiet(muzoo.settings, muzoo._clock()):
        muzoo._tell([{"k": "say", "clip": FEEL[data["feeling"]], "head": data["text"][:60], "detail": data["detail"][:80], "quiet": settings.quiet(muzoo.settings, muzoo._clock()), "bare": True, **SOUND[data["feeling"]], "cap": "", "urgent": False, "phone": data["phone"]}], only)


async def async_setup_entry(hass, entry) -> bool:
    """Start Muzoo."""
    if entry and entry.title == "Muzoo":  # our first homes still carry the name from before
        hass.config_entries.async_update_entry(entry, title="Muzoo")
    muzoo = Muzoo(hass)
    await muzoo.load()
    here = f"{FILES}/{VERSION}"
    if not hass.data.get(DOMAIN + "_once"):  # these stay until a restart
        hass.data[DOMAIN + "_once"] = True
        await hass.http.async_register_static_paths([StaticPathConfig(here, str(Path(__file__).parent / "www"), True)])
        hass.http.register_view(PlusFiles())
        hass.http.register_view(art.ArtFile())
        hass.http.register_view(cast.CastFile())
        for command in (ws_listen, ws_get, ws_set, ws_wake, ws_wakes, ws_kids, ws_hello, ws_scene, ws_phone, ws_did, ws_do, ws_ask, ws_todo, ws_days, ws_orders, ws_tick, ws_key, ws_try, ws_far, ws_update, ws_later, ws_restart, ws_shop, ws_buy, ws_timer, ws_past, ws_send, ws_again, ws_cast, ws_photo, ws_art):
            websocket_api.async_register_command(hass, command)
    if await hass.async_add_executor_job(parcel.here):  # only homes that fetch their files by themselves
        muzoo.waiting = await hass.async_add_executor_job(parcel.waits, VERSION)

        async def changing(_) -> None:
            await hass.async_add_executor_job(parcel.change, VERSION)

        entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, changing))
    hass.data[DOMAIN] = muzoo
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await muzoo.start()
    hass.services.async_register(DOMAIN, "say", say_it, SAY)
    frontend.add_extra_js_url(hass, f"{here}/screen.js")
    await panel_custom.async_register_panel(hass, webcomponent_name="muzoo-panel", frontend_url_path=DOMAIN, module_url=f"{here}/panel.js", sidebar_title="Muzoo", sidebar_icon="mdi:emoticon-happy-outline", require_admin=True)
    return True


async def async_unload_entry(hass, entry) -> bool:
    """Leave without a trace on the screens."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hass.services.async_remove(DOMAIN, "say")
    frontend.async_remove_panel(hass, DOMAIN)
    frontend.remove_extra_js_url(hass, f"{FILES}/{VERSION}/screen.js")
    if muzoo := hass.data.pop(DOMAIN, None):
        await muzoo.stop()
    return True


async def async_remove_entry(hass, entry) -> None:
    """Forget everything, and give the key back for another home."""
    await forget(hass, PLUS_DIR)
    await cast.put(hass, False)
    await Store(hass, 1, DOMAIN).async_remove()
    await hass.async_add_executor_job(photo.write, photo.where(hass), b"")
    await hass.async_add_executor_job(photo.write, art.where(hass), b"")
    await hass.async_add_executor_job(parcel.forget)
