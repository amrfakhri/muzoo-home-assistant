"""Google screens show dashboards through Home Assistant Cast. That page loads only what is listed as a resource of the dashboards, so the pet's card is put on that list when somebody asks for it."""

from __future__ import annotations

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

from .const import FILES, VERSION

URL = f"{FILES}/cast.js"


class CastFile(HomeAssistantView):
    """One address that stays the same, and loads the files of the version that is installed."""

    url = URL
    name = "muzoo:cast"
    requires_auth = False

    async def get(self, request):
        return web.Response(text=f"import './{VERSION}/screen.js';\n", content_type="text/javascript", headers={"Cache-Control": "no-cache"})


def _list(hass):
    """Get the list, or nothing when it is kept in a file that only people may change."""
    found = getattr(hass.data.get("lovelace"), "resources", None)
    return found if hasattr(found, "async_create_item") else None


async def _mine(hass) -> list[str]:
    if not (found := _list(hass)):
        return []
    await found.async_get_info()  # reads it the first time
    return [i["id"] for i in found.async_items() if i.get("url") == URL]


async def ready(hass) -> bool | None:
    return None if not _list(hass) else bool(await _mine(hass))


async def put(hass, on: bool) -> None:
    have = await _mine(hass)
    if on and not have and _list(hass):
        await _list(hass).async_create_item({"res_type": "module", "url": URL})
    if not on:
        for one in have:
            await _list(hass).async_delete_item(one)
