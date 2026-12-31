"""What the pet adds to Home Assistant itself belongs to one device."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from . import settings
from .const import DOMAIN, VERSION


class PetEntity(Entity):
    """Hears what happens to the pet."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, muzoo, key: str) -> None:
        self.muzoo = muzoo
        self._attr_unique_id = self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, DOMAIN)}, name=settings.pet_name(muzoo.settings), entry_type=DeviceEntryType.SERVICE, sw_version=VERSION)

    async def async_added_to_hass(self) -> None:
        self.muzoo.hears.append(self.heard)
        self.async_on_remove(lambda: self.muzoo.hears.remove(self.heard))

    def heard(self, what: str, data: dict) -> None:
        raise NotImplementedError
