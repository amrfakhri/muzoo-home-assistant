"""Whether there is a new version of the pet, what is new in it, and the one press that fetches it. It is told once, in the settings, and never by a sound, a message or the pet itself.

Home Assistant knows by itself when there is a new version, whichever way the pet came. Only then the home fetches a few lines about it from STORE. That sends nothing about the home."""

from __future__ import annotations

import asyncio
import base64
from contextlib import suppress
import json
import logging
import re
import time

from aiohttp import ClientError
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import voluptuous as vol

from . import parcel, plus
from .const import DOMAIN, STORE, VERSION
from .words import LANGS

LOG = logging.getLogger(__name__)
LIST = "news.json"
MARK = b"MUZOO-NEWS-1\n"  # so that a signature for the lines fits nothing else
OURS = re.compile(r"https://github\.com/amrfakhri/muzoo-home-assistant(/|$)", re.IGNORECASE)  # how the Marketplace names where it comes from
LINES, LONG = 4, 120  # more would not be a short notice
WEEK = 7 * 86400  # so long there is no second card
AGAIN = 3600  # so long it waits before it asks for the lines again


def body(new: dict) -> bytes:
    """Give what is signed: the version and the lines in every language."""
    return MARK + json.dumps({k: new[k] for k in ("version", "news")}, sort_keys=True, separators=(",", ":")).encode()


def signed(text: str, maker: str) -> dict:
    """Look the lines over. Only whoever makes the versions can write them."""
    from cryptography.exceptions import InvalidSignature  # noqa: PLC0415  comes with Home Assistant
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey  # noqa: PLC0415

    try:
        new = json.loads(text)
        Ed25519PublicKey.from_public_bytes(base64.b64decode(maker)).verify(base64.b64decode(new["sign"], validate=True), body(new))
        ok = re.fullmatch(r"\d+\.\d+\.\d+", new["version"]) and "en" in new["news"] and all(k in LANGS and 0 < len(lines) <= LINES and all(isinstance(x, str) and 0 < len(x) <= LONG for x in lines) for k, lines in new["news"].items())
    except (InvalidSignature, ValueError, KeyError, TypeError, AttributeError) as err:
        raise parcel.Broken("news") from err
    if not ok:
        raise parcel.Broken("news")
    return new


def told(saved) -> dict:
    """Take over which version was answered, and when."""
    ok = isinstance(saved, dict) and isinstance(saved.get("v"), str) and isinstance(saved.get("at"), int | float)
    return {"v": saved["v"][:20], "at": min(saved["at"], time.time())} if ok else {}


def lies() -> str:
    """Name the version whose files lie here. The Marketplace and the app change them while the old one still runs."""
    with suppress(OSError, ValueError, KeyError, TypeError, AttributeError):
        v = json.loads((parcel.HERE / "manifest.json").read_text())["version"]
        if re.fullmatch(r"\d+\.\d+\.\d+", v) and parcel.newer(v, VERSION):
            return v
    return ""


class News:
    """Knows of a newer version."""

    def __init__(self, muzoo, saved) -> None:
        self.muzoo, self.hass = muzoo, muzoo.hass
        self.told = told(saved)  # the last version somebody answered: they fetched it, or they said "Not now"
        self.lines: dict = {}
        self.far = 0
        self._next = 0.0
        self._task = None

    def _source(self):
        """Find the one that brings new versions to this home, and give its state: our own, the Marketplace's or the app's."""
        mine = [e for e in er.async_get(self.hass).entities.values() if e.domain == "update" and not e.disabled and (e.platform in (DOMAIN, "marketplace") or (e.platform == "hassio" and str(e.unique_id).endswith("_muzoo_version_latest")))]
        for platform in (DOMAIN, "marketplace", "hassio"):
            for e in mine:
                if e.platform == platform and (now := self.hass.states.get(e.entity_id)) and now.state in ("on", "off") and (platform != "marketplace" or OURS.match(str(now.attributes.get("release_url")))):
                    return e, now
        return None

    def new(self) -> str:
        """Name the version that could be fetched, or nothing. A home that updates by itself needs no word about it."""
        found = None if self.muzoo.waiting else self._source()
        if not found or found[1].state != "on" or found[1].attributes.get("auto_update"):
            return ""
        v = str(found[1].attributes.get("latest_version"))
        return v if re.fullmatch(r"\d+\.\d+\.\d+", v) and parcel.newer(v, VERSION) else ""

    def public(self) -> dict | None:
        """Give what the settings show. After an answer there is no card for the same version, and none for a newer one in the same week."""
        if not (v := self.new()):
            return None
        lines = self.lines.get("news", {}) if self.lines.get("version") == v else {}
        later = self.told.get("v") == v or time.time() - self.told.get("at", 0) < WEEK
        return {"v": v, "news": lines.get(self.muzoo.settings["lang"]) or lines.get("en", []), "later": int(later)}

    def answered(self, v: str) -> None:
        self.told = {"v": v, "at": time.time()}
        self.muzoo.save()

    async def look(self) -> None:
        """See what lies here, and fetch the lines for a new version. Done every few minutes, asks outside only when there is one."""
        if not self.muzoo.waiting:
            self.muzoo.waiting = await self.hass.async_add_executor_job(lies)
        v = self.new()
        if not v or self.lines.get("version") == v or time.time() < self._next:
            return
        self._next = time.time() + AGAIN
        try:
            async with asyncio.timeout(20), async_get_clientsession(self.hass).get(f"{STORE}/{LIST}", allow_redirects=False) as r:
                if r.status != 200:
                    raise parcel.Broken(f"answer {r.status}")
                text = await r.content.read(50_000)
            self.lines = signed(text.decode(), plus.MAKER)
        except (ClientError, TimeoutError, UnicodeDecodeError, parcel.Broken) as err:
            LOG.debug("Nothing to read about it: %s", err)  # the card shows without the lines

    async def fetch(self, context) -> str:
        """Somebody pressed Update. Gives why it did not work, or nothing. Two people who press at once wait for the same one."""
        if not self._task:
            self._task = self.hass.async_create_task(self._fetch(context))
            self._task.add_done_callback(lambda _: setattr(self, "_task", None))
        return await asyncio.shield(self._task)

    async def _fetch(self, context) -> str:
        if not (found := self._source()) or not (v := self.new()):
            return "" if self.muzoo.waiting else "none"
        entry, self.far = found[0], 0

        def moves(_=None) -> None:
            a = now.attributes if (now := self.hass.states.get(entry.entity_id)) else {}
            n = a.get("update_percentage")
            if isinstance(n, int | float):
                self.far = max(self.far, min(99, int(n)))

        async def follow() -> None:
            while True:
                moves()
                await asyncio.sleep(0.5)

        following = self.hass.async_create_background_task(follow(), "muzoo update")
        try:
            await self.hass.services.async_call("update", "install", {"entity_id": entry.entity_id}, blocking=True, context=context)
            await self._here(entry)
        except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
            LOG.warning("The new version could not be fetched: %s", err)
            return "away"
        finally:
            following.cancel()
        self.answered(v)
        return ""

    async def _here(self, entry) -> None:
        """Wait until the files lie here. Our own way and the Marketplace have them at once. The app lays them down when it starts, so one that was stopped is started."""
        for n in range(90):
            if not self.muzoo.waiting:
                self.muzoo.waiting = await self.hass.async_add_executor_job(lies)
            if self.muzoo.waiting:
                return
            if n == 20 and entry.platform == "hassio":
                slug = str(entry.unique_id).removesuffix("_version_latest")
                for service, key in (("app_start", "app"), ("addon_start", "addon")):
                    if self.hass.services.has_service("hassio", service):
                        await self.hass.services.async_call("hassio", service, {key: slug}, blocking=True)
                        break
            await asyncio.sleep(1)
        raise TimeoutError("the files did not arrive")
