"""The same as the buttons on a screen, for dashboards, automations and voice assistants."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import PetEntity


class Ask(PetEntity, ButtonEntity):
    """Good night, good morning, or: is everything okay?"""

    async def async_press(self) -> None:
        if not self.muzoo.plus:
            raise HomeAssistantError("This is part of Plus")
        if not self.muzoo.settings["done"]:
            raise HomeAssistantError("Please finish the setup in the sidebar first")
        await self.muzoo.ask(self.translation_key, self._context)

    def heard(self, what: str, data: dict) -> None:
        """Nothing to show."""


async def async_setup_entry(hass, entry, add) -> None:
    add([Ask(hass.data[DOMAIN], k) for k in ("night", "morning", "check")])
