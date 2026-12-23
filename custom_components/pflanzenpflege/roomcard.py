"""Room card: websocket commands and the card script."""

from __future__ import annotations

import logging
from pathlib import Path
from types import MappingProxyType

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import images, plantnet
from .const import (
    CONF_AREA,
    CONF_CREATED_AT,
    CONF_DRAINAGE,
    CONF_IMAGE_ID,
    CONF_LAST_WATERED,
    CONF_LIGHT,
    CONF_PLACEMENT,
    CONF_PLANTBOOK_PID,
    CONF_PLANTNET_KEY,
    CONF_POT_DIAMETER,
    CONF_SPECIES,
    CONF_SUBSTRATE,
    CONF_TOXICITY,
    CONF_WATER_NEED,
    LIGHT_LEVELS,
    PLACEMENTS,
    SUBENTRY_PLANT,
    SUBSTRATES,
    TOXICITY_LEVELS,
    WATER_NEEDS,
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
from .photos import PhotoView
from .plantbook import suggest_water_need
from .vacation import MAX_DAYS, plan

_LOGGER = logging.getLogger(__name__)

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
    if manager is None:  # e.g. while the entry reloads; without an answer the card would hang
        connection.send_error(msg["id"], "not_loaded", "Pflanzenpflege lädt gerade neu.")
        return False
    if any(p.plant_id == msg["plant_id"] for p in manager.plants()):
        return True
    connection.send_error(msg["id"], "not_found", "Pflanze nicht gefunden.")
    return False


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/overview",
        vol.Optional("room"): str,
        # Cards since 0.13 also ask for the vacation; older cached scripts expect a plain list.
        vol.Optional("full", default=False): bool,
    }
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
        payload = manager.overview(msg.get("room"))
        if msg["full"]:
            payload = {
                "rooms": payload,
                "vacation": manager.vacation.current(),
                "identify": bool(manager.entry.options.get(CONF_PLANTNET_KEY)),
            }
        connection.send_message(websocket_api.event_message(msg["id"], payload))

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
    if not _known(manager, connection, msg):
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
    if not _known(manager, connection, msg):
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
    if not _known(manager, connection, msg):
        return
    factor = await manager.async_feedback(msg["plant_id"], msg["direction"], msg["kind"])
    connection.send_result(msg["id"], {"factor": factor})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/plant_add",
        vol.Required("name"): vol.All(str, vol.Strip, vol.Length(min=1, max=100)),
        vol.Required(CONF_AREA): str,
        vol.Optional(CONF_SPECIES): vol.All(str, vol.Strip, vol.Length(max=200)),
        vol.Optional("pid"): str,
        vol.Optional("file_id"): str,
        vol.Optional(CONF_PLACEMENT, default="indoor"): vol.In(PLACEMENTS),
        vol.Optional(CONF_WATER_NEED): vol.In(WATER_NEEDS),
        vol.Optional(CONF_POT_DIAMETER): vol.All(vol.Coerce(float), vol.Range(min=3, max=120)),
        vol.Optional(CONF_LIGHT): vol.In(LIGHT_LEVELS),
        vol.Optional(CONF_SUBSTRATE): vol.In(SUBSTRATES),
        vol.Optional(CONF_TOXICITY): vol.In(TOXICITY_LEVELS),
        vol.Optional(CONF_LAST_WATERED): cv.date,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_plant_add(hass: HomeAssistant, connection, msg) -> None:
    """Add a plant from the dashboard."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "Pflanzenpflege lädt gerade neu.")
        return
    entry = entries[0]
    if ar.async_get(hass).async_get_area(msg[CONF_AREA]) is None:
        connection.send_error(msg["id"], "not_found", "Bereich nicht gefunden.")
        return
    data = {
        key: msg[key]
        for key in (
            CONF_AREA, CONF_SPECIES, CONF_PLACEMENT, CONF_WATER_NEED, CONF_POT_DIAMETER,
            CONF_LIGHT, CONF_SUBSTRATE, CONF_TOXICITY,
        )
        if msg.get(key)
    }
    if CONF_LAST_WATERED in msg:
        data[CONF_LAST_WATERED] = msg[CONF_LAST_WATERED].isoformat()
    if pid := msg.get("pid"):
        data[CONF_PLANTBOOK_PID] = pid
        if CONF_WATER_NEED not in data:
            detail = await entry.runtime_data.plantbook.async_ensure(pid)
            data[CONF_WATER_NEED] = suggest_water_need(detail) or "moderate"
    data.setdefault(CONF_WATER_NEED, "moderate")
    data[CONF_DRAINAGE] = True
    data[CONF_CREATED_AT] = dt_util.now().date().isoformat()
    if msg.get("file_id"):
        image_id = await _store_photo(hass, connection, msg)
        if image_id is None:
            return
        data[CONF_IMAGE_ID] = image_id
    subentry = ConfigSubentry(
        data=MappingProxyType(data), subentry_type=SUBENTRY_PLANT, title=msg["name"], unique_id=None
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    connection.send_result(msg["id"], {"plant_id": subentry.subentry_id})


@websocket_api.websocket_command(
    {vol.Required("type"): "pflanzenpflege/identify", vol.Required("file_id"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_identify(hass: HomeAssistant, connection, msg) -> None:
    """Send an uploaded photo to Pl@ntNet and return probable species."""
    manager = _manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "Pflanzenpflege lädt gerade neu.")
        return
    if not (key := manager.entry.options.get(CONF_PLANTNET_KEY)):
        connection.send_error(msg["id"], "not_configured", "Pl@ntNet ist nicht eingerichtet.")
        return
    try:
        photo = await images.async_read_upload(hass, msg["file_id"])
    except (OSError, ValueError, ImportError) as err:
        _LOGGER.debug("Photo not usable: %s", err)
        connection.send_error(msg["id"], "invalid_photo", "Das Foto konnte nicht gelesen werden.")
        return
    try:
        found = await plantnet.async_identify(hass, key, photo)
    except plantnet.PlantnetAuthError:
        connection.send_error(msg["id"], "auth", "Pl@ntNet hat den API-Schlüssel abgelehnt.")
    except plantnet.PlantnetQuotaError:
        connection.send_error(msg["id"], "quota", "Das Tageslimit von Pl@ntNet ist erreicht.")
    except plantnet.PlantnetError as err:
        _LOGGER.warning("Pl@ntNet identification failed: %s", err)
        connection.send_error(msg["id"], "unavailable", "Pl@ntNet ist gerade nicht erreichbar.")
    else:
        connection.send_result(msg["id"], found)


async def _store_photo(hass: HomeAssistant, connection, msg) -> str | None:
    """Store an uploaded photo; reports unreadable files to the card."""
    try:
        return await images.async_store_upload(hass, msg["file_id"])
    except (OSError, ValueError) as err:
        _LOGGER.debug("Photo not usable: %s", err)
        connection.send_error(msg["id"], "invalid_photo", "Das Foto konnte nicht gelesen werden.")
        return None


@websocket_api.websocket_command(
    {vol.Required("type"): "pflanzenpflege/photos", vol.Required("plant_id"): str}
)
@websocket_api.async_response
async def ws_photos(hass: HomeAssistant, connection, msg) -> None:
    """Photo diary of a plant."""
    manager = _manager(hass)
    if _known(manager, connection, msg):
        connection.send_result(msg["id"], manager.photo_list(msg["plant_id"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/photo_add",
        vol.Required("plant_id"): str,
        vol.Required("file_id"): str,
    }
)
@websocket_api.async_response
async def ws_photo_add(hass: HomeAssistant, connection, msg) -> None:
    """Add a photo to the diary; it becomes the cover."""
    manager = _manager(hass)
    if not _known(manager, connection, msg):
        return
    image_id = await _store_photo(hass, connection, msg)
    if image_id is None:
        return
    await manager.photos.async_add(msg["plant_id"], image_id)
    photos = manager.photo_list(msg["plant_id"])
    manager.set_cover(msg["plant_id"], image_id)
    connection.send_result(msg["id"], photos)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/photo_delete",
        vol.Required("plant_id"): str,
        vol.Required("image_id"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_photo_delete(hass: HomeAssistant, connection, msg) -> None:
    """Delete a photo from the diary."""
    manager = _manager(hass)
    if not _known(manager, connection, msg):
        return
    plant_id, image_id = msg["plant_id"], msg["image_id"]
    if image_id not in {p["id"] for p in manager.photos.photos(plant_id)}:
        connection.send_error(msg["id"], "not_found", "Foto nicht gefunden.")
        return
    newest = await manager.photos.async_remove(plant_id, image_id)
    photos = manager.photo_list(plant_id)
    plant = next(p for p in manager.plants() if p.plant_id == plant_id)
    if plant.image_id == image_id:
        manager.set_cover(plant_id, newest)
    else:
        manager.notify()
    connection.send_result(msg["id"], photos)


def _period(connection, msg) -> bool:
    start, end = msg["start"], msg["end"]
    if end < start or (end - start).days > MAX_DAYS or end < dt_util.now().date():
        connection.send_error(msg["id"], "invalid_period", "Der Zeitraum ist ungültig.")
        return False
    return True


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/vacation_plan",
        vol.Required("start"): cv.date,
        vol.Required("end"): cv.date,
    }
)
@websocket_api.async_response
async def ws_vacation_plan(hass: HomeAssistant, connection, msg) -> None:
    """Preview the care that falls into a period."""
    manager = _manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "Pflanzenpflege lädt gerade neu.")
    elif _period(connection, msg):
        connection.send_result(msg["id"], plan(manager, msg["start"], msg["end"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pflanzenpflege/vacation_set",
        vol.Optional("start"): cv.date,
        vol.Optional("end"): cv.date,
        vol.Optional("pause", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_vacation_set(hass: HomeAssistant, connection, msg) -> None:
    """Store the vacation; without dates it is deleted."""
    manager = _manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "Pflanzenpflege lädt gerade neu.")
        return
    if "start" in msg and "end" in msg:
        if not _period(connection, msg):
            return
        await manager.vacation.async_set(msg["start"], msg["end"], msg["pause"])
    else:
        await manager.vacation.async_clear()
    manager.notify()
    connection.send_result(msg["id"], {"vacation": manager.vacation.current()})


async def async_register(hass: HomeAssistant) -> None:
    """Register the websocket commands and serve the card script."""
    for command in (
        ws_overview,
        ws_care,
        ws_undo,
        ws_feedback,
        ws_plant_add,
        ws_identify,
        ws_photos,
        ws_photo_add,
        ws_photo_delete,
        ws_vacation_plan,
        ws_vacation_set,
    ):
        websocket_api.async_register_command(hass, command)
    if getattr(hass, "http", None) is None:
        return
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    hass.http.register_view(PhotoView(hass))
    await hass.http.async_register_static_paths(
        [StaticPathConfig(ROOM_CARD_URL, str(ROOM_CARD_FILE), cache_headers=False)]
    )
    if "frontend" in hass.config.components:
        # The version makes browsers and the app load the new script after an update.
        version = (await async_get_integration(hass, DOMAIN)).version
        add_extra_js_url(hass, f"{ROOM_CARD_URL}?v={version}")
