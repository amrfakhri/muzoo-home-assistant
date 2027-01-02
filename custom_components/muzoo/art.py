"""Wallpapers by artists. Their list and pictures lie on our website. This home asks for them only when somebody opens that page or chooses one, and sends nothing about itself. The chosen picture stays here, so it works without the internet."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import re
import time

from aiohttp import ClientError, web
from homeassistant.components.http import HomeAssistantView
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import parcel, photo
from .const import DOMAIN, FILES
from .words import LANGS

URL = "https://www.lammahlabs.com/muzoo/art"
WALL = re.compile(r"art-([a-z0-9]{1,20})")  # how the settings name one
SMALL = re.compile(r"data:image/webp;base64,[A-Za-z0-9+/=]{20,60000}")
MANY, KEPT = 60, 8
HOUR = 3600


def where(hass) -> Path:
    """Tell where the chosen picture is kept."""
    return Path(hass.config.path(".storage", DOMAIN + ".art"))


def name(wall) -> str:
    """Give the picture a wallpaper stands for, or nothing."""
    found = WALL.fullmatch(wall) if isinstance(wall, str) else None
    return found[1] if found else ""


def about(one) -> dict | None:
    """Take over what the list says about a picture, and nothing else."""
    if not isinstance(one, dict) or not name(f"art-{one.get('id')}") or not isinstance(one.get("n"), dict) or not isinstance(one.get("by"), str):
        return None
    names = {k: v[:40] for k, v in one["n"].items() if k in LANGS and isinstance(v, str) and v}
    return {"id": one["id"], "n": names, "by": one["by"][:40]} if "en" in names else None


def listed(text: str) -> list[dict]:
    """Look the list over."""
    try:
        given = json.loads(text)["list"]
        found = [a | {"p": one["p"]} for one in given[:MANY] if (a := about(one)) and SMALL.fullmatch(one["p"])]
    except (ValueError, KeyError, TypeError) as err:
        raise parcel.Broken("art") from err
    if not found:
        raise parcel.Broken("art")
    return found


class Art:
    """Fetches them, and keeps the one on the wall."""

    def __init__(self, muzoo) -> None:
        self.muzoo, self.hass = muzoo, muzoo.hass
        self.list: list[dict] = []
        self.here: dict[str, tuple[dict, bytes]] = {}  # the last ones looked at, from memory
        self.saved = ""  # whose picture lies on the disk
        self._at = 0.0
        self._one = asyncio.Lock()
        self._task = None

    def load(self, data: bytes, kept) -> None:
        """Take back what was kept."""
        if data and (a := about(kept)):
            self.here[a["id"]], self.saved = (a, data), a["id"]

    def kept(self) -> dict | None:
        """Give what belongs to the picture on the disk."""
        return self.here[self.saved][0] if self.saved in self.here else None

    def public(self, wall: str) -> dict | None:
        """Give the picture of this wallpaper with its address, if it is here."""
        if not (one := self.here.get(name(wall))):
            return None
        return one[0] | {"at": f"{FILES}/art/{one[0]['id']}.jpg?v={photo.mark(one[1])}"}

    async def _get(self, file: str, most: int) -> bytes:
        try:
            async with asyncio.timeout(20), async_get_clientsession(self.hass).get(f"{URL}/{file}", allow_redirects=False) as r:
                if r.status != 200:
                    raise parcel.Broken(f"answer {r.status}")
                data = b""
                async for part in r.content.iter_chunked(65536):
                    data += part
                    if len(data) > most:
                        raise parcel.Broken("too large")
                return data
        except (ClientError, TimeoutError) as err:
            raise parcel.Broken("away") from err

    async def all(self) -> list[dict]:
        """Give the list, at most an hour old."""
        async with self._one:
            if not self.list or time.monotonic() - self._at > HOUR:
                try:
                    self.list = listed((await self._get("list.json", 1_500_000)).decode())
                    self._at = time.monotonic()
                except (parcel.Broken, UnicodeDecodeError) as err:
                    if not self.list:
                        raise parcel.Broken("art") from err
            return self.list

    async def pick(self, id: str) -> dict:
        """Fetch one. Nothing is changed by it yet."""
        if id not in self.here:
            a = next((x for x in await self.all() if x["id"] == id), None)
            if not a:
                raise parcel.Broken("unknown")
            data = await self._get(f"{id}.jpg", photo.MOST)
            if not photo.right(data):
                raise parcel.Broken("no picture")
            self.here[id] = ({k: a[k] for k in ("id", "n", "by")}, data)
            for old in [k for k in self.here if k not in (id, self.saved, name(self.muzoo.settings["wall"]))][: max(0, len(self.here) - KEPT)]:
                self.here.pop(old)
        return self.public(f"art-{id}")

    def settle(self) -> None:
        """After the settings changed: what is on the wall now belongs on the disk."""
        if name(self.muzoo.settings["wall"]) != self.saved and not (self._task and not self._task.done()):
            self._task = self.hass.async_create_background_task(self._settle(), "muzoo wallpaper")

    async def _settle(self) -> None:
        wait = 30
        while (id := name(self.muzoo.settings["wall"])) != self.saved:
            try:
                if id and id not in self.here:  # a restart came between looking and choosing
                    await self.pick(id)
                    self.muzoo.show()
                await self.hass.async_add_executor_job(photo.write, where(self.hass), self.here[id][1] if id else b"")
            except (parcel.Broken, OSError):
                await asyncio.sleep(wait)
                wait = min(wait * 2, HOUR)
                continue
            self.saved = id
            self.muzoo.save()

    def stop(self) -> None:
        if self._task:
            self._task.cancel()


class ArtFile(HomeAssistantView):
    """Gives a picture to the screens of this home. Everybody may see these, they are on our website too."""

    url = FILES + "/art/{file}"
    name = "muzoo:art"
    requires_auth = False

    async def get(self, request, file: str):
        muzoo = request.app["hass"].data.get(DOMAIN)
        one = muzoo and muzoo.art.here.get(file.removesuffix(".jpg"))
        if not one:
            return web.Response(status=404)
        return web.Response(body=one[1], content_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
