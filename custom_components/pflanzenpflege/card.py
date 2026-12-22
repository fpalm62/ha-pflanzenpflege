"""Search card: serves the card script and the websocket commands behind it."""

from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .plantbook import PlantbookCache, PlantbookError, species_summary
from .roomcard import async_register as async_register_room_card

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


def _entry_cache(hass: HomeAssistant):
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.runtime_data.plantbook.client is not None:
            return entry.runtime_data
    return None


@websocket_api.websocket_command({vol.Required("type"): "pflanzenpflege/suggestions"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_suggestions(hass: HomeAssistant, connection, msg) -> None:
    """Local suggestion list, species already in use and the pending selection."""
    data = _entry_cache(hass)
    if data is None:
        connection.send_error(msg["id"], "not_configured", "OpenPlantbook ist nicht eingerichtet.")
        return
    pending = data.plantbook.peek_pending()
    connection.send_result(
        msg["id"],
        {
            "suggestions": [{"pid": p, "name": n} for p, n in data.plantbook.suggestions()],
            "used": sorted(data.manager.plantbook_pids()),
            "pending": {"pid": pending[0], "name": pending[1]} if pending else None,
        },
    )


@websocket_api.websocket_command(
    {vol.Required("type"): "pflanzenpflege/detail", vol.Required("pid"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_detail(hass: HomeAssistant, connection, msg) -> None:
    """Summary of a species for the preview."""
    cache = _cache(hass)
    if cache is None:
        connection.send_error(msg["id"], "not_configured", "OpenPlantbook ist nicht eingerichtet.")
        return
    detail = await cache.async_ensure(msg["pid"])
    if detail is None:
        connection.send_error(msg["id"], "not_found", "Keine Daten zur Art verfügbar.")
        return
    connection.send_result(msg["id"], species_summary(detail))


@websocket_api.websocket_command({vol.Required("type"): "pflanzenpflege/clear"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_clear(hass: HomeAssistant, connection, msg) -> None:
    """Forget the pending selection."""
    cache = _cache(hass)
    if cache is not None:
        cache.clear_pending()
    connection.send_result(msg["id"], {})


async def async_register(hass: HomeAssistant) -> None:
    """Register websocket commands and serve the card script."""
    websocket_api.async_register_command(hass, ws_search)
    websocket_api.async_register_command(hass, ws_select)
    websocket_api.async_register_command(hass, ws_suggestions)
    websocket_api.async_register_command(hass, ws_detail)
    websocket_api.async_register_command(hass, ws_clear)
    await async_register_room_card(hass)
    if getattr(hass, "http", None) is None:
        return
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.components.frontend import add_extra_js_url

    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=False)]
    )
    if "frontend" in hass.config.components:
        version = (await async_get_integration(hass, DOMAIN)).version
        add_extra_js_url(hass, f"{CARD_URL}?v={version}")
