"""Adding Muzoo: one press, nothing to type."""

from homeassistant.config_entries import ConfigFlow

from . import parcel
from .const import DOMAIN


class MuzooFlow(ConfigFlow, domain=DOMAIN):
    """One confirmation. Everything else is on Muzoo's own pages."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Ask once."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if await self.hass.async_add_executor_job(parcel.missing):
            return self.async_abort(reason="not_complete")
        if user_input is not None:
            return self.async_create_entry(title="Muzoo", data={})
        return self.async_show_form(step_id="user")
