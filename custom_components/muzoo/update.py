"""New versions, for homes that got the pet by the buttons of the start page. Asks once a day for a list of files and sends nothing about the home."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging

from aiohttp import ClientError
from homeassistant.components.update import UpdateDeviceClass, UpdateEntity, UpdateEntityFeature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import parcel, plus
from .const import DOMAIN, STORE, VERSION
from .entity import PetEntity

LOG = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(days=1)


class News(PetEntity, UpdateEntity):
    """One press: fetch the new version and ask for a restart. Home Assistant is never restarted from here."""

    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS
    _attr_should_poll = True
    _attr_installed_version = VERSION
    _attr_latest_version = VERSION

    def heard(self, what: str, data: dict) -> None:
        """Nothing to show."""

    async def _get(self, path: str, most: int) -> bytes:
        async with asyncio.timeout(120), async_get_clientsession(self.hass).get(f"{STORE}/{path}", allow_redirects=False) as r:
            if r.status != 200:
                raise parcel.Broken(f"answer {r.status}")
            out = bytearray()
            async for part in r.content.iter_chunked(65536):
                out += part
                if len(out) > most:
                    raise parcel.Broken("too large")
            return bytes(out)

    async def async_update(self) -> None:
        try:
            new = parcel.signed((await self._get(parcel.LIST, 200_000)).decode(), plus.MAKER)["version"]
            self._attr_latest_version = new if parcel.newer(new, VERSION) else VERSION
        except (ClientError, TimeoutError, UnicodeDecodeError, parcel.Broken) as err:
            LOG.debug("No news: %s", err)
        self.async_write_ha_state()
        await self.muzoo.news.look()
        if self.muzoo.waiting:  # once a day, until it is done
            self.muzoo.please()

    async def async_install(self, version, backup, **kwargs) -> None:
        run = self.hass.async_add_executor_job
        self._attr_in_progress = True
        self.async_write_ha_state()
        try:
            text = (await self._get(parcel.LIST, 200_000)).decode()
            new = parcel.signed(text, plus.MAKER)
            if not parcel.newer(new["version"], VERSION):  # an old list is signed too, but nobody gets an older version this way
                raise parcel.Broken("not newer")
            if self.muzoo.waiting == new["version"]:  # it is here already
                self.muzoo.please()
                return
            files = await run(parcel.old, new)
            want = {name: size for name, (size, _) in new["files"].items() if name not in files}
            came = 0
            for name, size in want.items():
                files[name] = await self._get(f"files/{new['version']}/{name}", size)
                came += size
                self._attr_update_percentage = came * 100 // max(1, sum(want.values()))
                self.async_write_ha_state()
            await run(parcel.lay, new, text, files)
        except (ClientError, TimeoutError, OSError, UnicodeDecodeError, parcel.Broken) as err:
            raise HomeAssistantError(f"The new version could not be fetched. Nothing was changed. ({err})") from err
        finally:
            self._attr_in_progress = False
            self._attr_update_percentage = None
            self.async_write_ha_state()
        self.muzoo.waiting = new["version"]
        self.muzoo.please()


async def async_setup_entry(hass, entry, add) -> None:
    if await hass.async_add_executor_job(parcel.here):
        add([News(hass.data[DOMAIN], "news")], update_before_add=False)
