"""Something happened with the pet: automations can start with it."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import callback

from .const import DOMAIN
from .entity import PetEntity


class Moment(PetEntity, EventEntity):
    """It was touched, it told something, or somebody pressed OK."""

    _attr_event_types = ["touched", "alert", "ok"]

    @callback
    def heard(self, what: str, data: dict) -> None:
        if what in self.event_types:
            self._trigger_event(what, data)
            self.async_write_ha_state()


async def async_setup_entry(hass, entry, add) -> None:
    add([Moment(hass.data[DOMAIN], "moment")])
