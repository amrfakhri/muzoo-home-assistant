"""Quiet for as long as this is on, whatever the clock says."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import callback

from .const import DOMAIN
from .entity import PetEntity


class Hush(PetEntity, SwitchEntity):
    """The pet stays silent, except for smoke and water if people want that."""

    @property
    def is_on(self) -> bool:
        return self.muzoo.settings["hush"]

    def _set(self, on: bool) -> None:
        self.muzoo.settings["hush"] = on
        self.muzoo.save()
        self.muzoo.show()
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs) -> None:
        self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        self._set(False)

    @callback
    def heard(self, what: str, data: dict) -> None:
        if what == "changed":
            self.async_write_ha_state()


async def async_setup_entry(hass, entry, add) -> None:
    add([Hush(hass.data[DOMAIN], "hush")])
