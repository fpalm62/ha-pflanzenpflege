"""Search card: serves the card script and the websocket commands behind it."""

from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .plantbook import PlantbookCache, PlantbookError

CARD_URL = f"/{DOMAIN}/search-card.js"
CARD_FILE = Path(__file__).parent / "www" / "pflanzenpflege-search-card.js"


def _cache(hass: HomeAssistant) -> PlantbookCache | None:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        cache = entry.runtime_data.plantbook
        if cache.client is not None:
            return cache
    return None


@websocket_api.websocket_command(
    {vol.Required("type"): "pflanzenpflege/search", vol.Required("query"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_search(hass: HomeAssistant, connection, msg) -> None:
    """Search species in OpenPlantbook."""
    cache = _cache(hass)
    if cache is None:
        connection.send_error(msg["id"], "not_configured", "OpenPlantbook ist nicht eingerichtet.")
        return
    try:
        found = await cache.client.async_search(msg["query"])
    except PlantbookError as err:
        connection.send_error(msg["id"], "plantbook_error", str(err))
        return
    connection.send_result(
        msg["id"],
        [
            {
                "pid": r["pid"],
                "name": r.get("display_pid") or r.get("alias") or r["pid"],
                "category": r.get("category"),
            }
            for r in found
            if r.get("pid")
        ],
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/select",
        vol.Required("pid"): str,
        vol.Required("name"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_select(hass: HomeAssistant, connection, msg) -> None:
    """Remember a species for the next plant that is added."""
    cache = _cache(hass)
    if cache is None:
        connection.send_error(msg["id"], "not_configured", "OpenPlantbook ist nicht eingerichtet.")
        return
    cache.set_pending(msg["pid"], msg["name"])
    connection.send_result(msg["id"], {"pid": msg["pid"]})


async def async_register(hass: HomeAssistant) -> None:
    """Register websocket commands and serve the card script."""
    websocket_api.async_register_command(hass, ws_search)
    websocket_api.async_register_command(hass, ws_select)
    if getattr(hass, "http", None) is None:
        return
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.components.frontend import add_extra_js_url

    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=False)]
    )
    add_extra_js_url(hass, CARD_URL)
