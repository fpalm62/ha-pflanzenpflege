"""Room card: websocket commands and the card script."""

from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import (
    DOMAIN,
    EVENT_CHECKED,
    EVENT_FERTILIZED,
    EVENT_ILLNESS_FOUND,
    EVENT_PEST_FOUND,
    EVENT_PEST_TREATED,
    EVENT_REPOTTED,
    EVENT_WATERED,
    SIGNAL_UPDATED,
)
from .learning import DIRECTIONS
from .manager import KIND_FERTILIZING, KIND_WATERING, KINDS

ROOM_CARD_URL = f"/{DOMAIN}/room-card.js"
ROOM_CARD_FILE = Path(__file__).parent / "www" / "pflanzenpflege-room-card.js"

CARE_ACTIONS = [
    EVENT_WATERED,
    EVENT_FERTILIZED,
    EVENT_REPOTTED,
    EVENT_PEST_FOUND,
    EVENT_ILLNESS_FOUND,
    EVENT_PEST_TREATED,
    EVENT_CHECKED,
]


def _manager(hass: HomeAssistant):
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        return entry.runtime_data.manager
    return None


def _known(manager, connection, msg) -> bool:
    if any(p.plant_id == msg["plant_id"] for p in manager.plants()):
        return True
    connection.send_error(msg["id"], "not_found", "Pflanze nicht gefunden.")
    return False


@websocket_api.websocket_command(
    {vol.Required("type"): "pflanzenpflege/overview", vol.Optional("room"): str}
)
@websocket_api.async_response
async def ws_overview(hass: HomeAssistant, connection, msg) -> None:
    """Subscribe to the rooms with their plants; pushed again on every change."""
    if _manager(hass) is None:
        connection.send_error(msg["id"], "not_configured", "Pflanzenpflege ist nicht geladen.")
        return

    @callback
    def push(*_: object) -> None:
        # Look the manager up every time: editing a plant reloads the entry and replaces it.
        if (manager := _manager(hass)) is None:
            return
        connection.send_message(
            websocket_api.event_message(msg["id"], manager.overview(msg.get("room")))
        )

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_UPDATED, push)
    connection.send_result(msg["id"])
    push()


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/care",
        vol.Required("plant_id"): str,
        vol.Required("action"): vol.In(CARE_ACTIONS),
        vol.Optional("note"): vol.All(str, vol.Length(max=200)),
        vol.Optional("pot_diameter_cm"): vol.All(vol.Coerce(float), vol.Range(min=3, max=120)),
    }
)
@websocket_api.async_response
async def ws_care(hass: HomeAssistant, connection, msg) -> None:
    """Log a care action."""
    manager = _manager(hass)
    if manager is None or not _known(manager, connection, msg):
        return
    await manager.async_care(
        msg["plant_id"],
        msg["action"],
        note=msg.get("note") or "card",
        pot_diameter_cm=msg.get("pot_diameter_cm"),
    )
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/undo",
        vol.Required("plant_id"): str,
        vol.Required("kind"): vol.In(KINDS),
    }
)
@websocket_api.async_response
async def ws_undo(hass: HomeAssistant, connection, msg) -> None:
    """Remove the last watering, fertilizing or repotting entry."""
    manager = _manager(hass)
    if manager is None or not _known(manager, connection, msg):
        return
    done = await manager.async_undo(msg["plant_id"], msg["kind"])
    connection.send_result(msg["id"], {"undone": done})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/feedback",
        vol.Required("plant_id"): str,
        vol.Required("kind"): vol.In([KIND_WATERING, KIND_FERTILIZING]),
        vol.Required("direction"): vol.In(DIRECTIONS),
    }
)
@websocket_api.async_response
async def ws_feedback(hass: HomeAssistant, connection, msg) -> None:
    """Give "too early" or "too late" feedback on the last watering or fertilizing."""
    manager = _manager(hass)
    if manager is None or not _known(manager, connection, msg):
        return
    factor = await manager.async_feedback(msg["plant_id"], msg["direction"], msg["kind"])
    connection.send_result(msg["id"], {"factor": factor})


async def async_register(hass: HomeAssistant) -> None:
    """Register the websocket commands and serve the card script."""
    for command in (ws_overview, ws_care, ws_undo, ws_feedback):
        websocket_api.async_register_command(hass, command)
    if getattr(hass, "http", None) is None:
        return
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    await hass.http.async_register_static_paths(
        [StaticPathConfig(ROOM_CARD_URL, str(ROOM_CARD_FILE), cache_headers=False)]
    )
    if "frontend" in hass.config.components:
        add_extra_js_url(hass, ROOM_CARD_URL)
