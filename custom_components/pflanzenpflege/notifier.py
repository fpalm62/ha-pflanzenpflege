"""Daily push reminders per room with action buttons (Home Assistant Companion app)."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import entity_registry as er
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    CONF_NOTIFY_FEEDBACK,
    CONF_NOTIFY_SERVICES,
    CONF_NOTIFY_TIME,
    DEFAULT_NOTIFY_TIME,
    EVENT_FERTILIZED,
    EVENT_WATERED,
    SNOOZE_HOURS,
)
from .learning import TOO_EARLY, TOO_LATE
from .manager import KIND_FERTILIZING, KIND_WATERING, PlantCareManager

_LOGGER = logging.getLogger(__name__)

ACTION_EVENT = "mobile_app_notification_action"
PREFIX = "PFLANZENPFLEGE"
ACT_WATER = "WATER"
ACT_FERTILIZE = "FERTILIZE"
ACT_SNOOZE = "SNOOZE"
ACT_EARLY = "EARLY"
ACT_LATE = "LATE"
ACT_FEARLY = "FEARLY"
ACT_FLATE = "FLATE"

TEXT = {
    "de": {
        "title": "Pflanzen: {room}",
        "water": "Alle gegossen",
        "fertilize": "Alle gedüngt",
        "snooze": "Später",
        "fb_title": "Hat der Termin gepasst? {room}",
        "fb_message": "Keine Antwort heißt: passt.",
        "early": "Zu früh",
        "late": "Zu spät",
    },
    "en": {
        "title": "Plants: {room}",
        "water": "All watered",
        "fertilize": "All fertilized",
        "snooze": "Later",
        "fb_title": "Was the timing right? {room}",
        "fb_message": "No answer means: fine.",
        "early": "Too early",
        "late": "Too late",
    },
}


def _tag(room_key: str) -> str:
    return f"pflanzenpflege_{room_key}"


class Notifier:
    """Sends one notification per room with due plants and handles the buttons."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, manager: PlantCareManager) -> None:
        self.hass = hass
        self.entry = entry
        self.manager = manager
        self._snoozes: dict[str, Any] = {}
        self._watered: dict[str, list[str]] = {}
        self._fertilized: dict[str, list[str]] = {}

    def services(self) -> list[str]:
        """Selected notify services (names without the domain)."""
        return list(self.entry.options.get(CONF_NOTIFY_SERVICES) or [])

    def _text(self) -> dict[str, str]:
        return TEXT["de"] if self.hass.config.language.startswith("de") else TEXT["en"]

    @callback
    def async_start(self) -> None:
        """Schedule the daily message and listen to button presses."""
        at = dt_util.parse_time(self.entry.options.get(CONF_NOTIFY_TIME) or DEFAULT_NOTIFY_TIME)
        if at is None:
            at = dt_util.parse_time(DEFAULT_NOTIFY_TIME)
        self.entry.async_on_unload(
            async_track_time_change(self.hass, self._daily, at.hour, at.minute, 0)
        )
        self.entry.async_on_unload(self.hass.bus.async_listen(ACTION_EVENT, self._on_action))
        self.entry.async_on_unload(self._cancel_snoozes)

    @callback
    def _cancel_snoozes(self) -> None:
        for cancel in self._snoozes.values():
            cancel()
        self._snoozes.clear()

    @callback
    def _daily(self, _now: Any) -> None:
        self.entry.async_create_background_task(
            self.hass, self.async_send_all(), "pflanzenpflege_daily_push"
        )

    async def async_send_all(self) -> int:
        """Send a notification for every room with due plants. Returns the room count."""
        rooms = self.manager.due_by_room()
        for key in rooms:
            await self.async_send_room(key)
        return len(rooms)

    async def async_send_room(self, room_key: str) -> None:
        """Send the notification of one room."""
        rooms = self.manager.due_by_room()
        if room_key not in rooms or not self.services():
            return
        room, items = rooms[room_key]
        text = self._text()
        by_plant: dict[str, list[str]] = {}
        for plant, kind in items:
            by_plant.setdefault(plant.name, []).append(self.manager.task_text(plant, kind))
        message = "\n".join(f"{name}: {', '.join(kinds)}" for name, kinds in by_plant.items())
        actions: list[dict[str, str]] = []
        if any(kind == KIND_WATERING for _, kind in items):
            actions.append({"action": f"{PREFIX}|{ACT_WATER}|{room_key}", "title": text["water"]})
        if any(kind == KIND_FERTILIZING for _, kind in items):
            actions.append(
                {"action": f"{PREFIX}|{ACT_FERTILIZE}|{room_key}", "title": text["fertilize"]}
            )
        actions.append({"action": f"{PREFIX}|{ACT_SNOOZE}|{room_key}", "title": text["snooze"]})
        payload = {
            "title": text["title"].format(room=room),
            "message": message,
            "data": {"tag": _tag(room_key), "actions": actions},
        }
        if picture := self._room_picture([plant for plant, _ in items]):
            payload["data"]["image"] = picture
        await self._notify(payload)

    def _room_picture(self, plants: list) -> str | None:
        """Picture URL of the first plant with a photo (short-lived token URL)."""
        registry = er.async_get(self.hass)
        for plant in plants:
            if not plant.image_id:
                continue
            entity_id = registry.async_get_entity_id("image", DOMAIN, f"{plant.plant_id}_image")
            state = self.hass.states.get(entity_id) if entity_id else None
            if state and (url := state.attributes.get("entity_picture")):
                return url
        return None

    async def _notify(self, payload: dict[str, Any]) -> None:
        for service in self.services():
            try:
                await self.hass.services.async_call("notify", service, payload, blocking=True)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Notification via notify.%s failed: %s", service, err)

    async def _ask_feedback(self, room_key: str, room: str, fertilizing: bool = False) -> None:
        text = self._text()
        early, late = (ACT_FEARLY, ACT_FLATE) if fertilizing else (ACT_EARLY, ACT_LATE)
        await self._notify(
            {
                "title": text["fb_title"].format(room=room),
                "message": text["fb_message"],
                "data": {
                    "tag": f"{_tag(room_key)}_fb{'f' if fertilizing else ''}",
                    "actions": [
                        {"action": f"{PREFIX}|{early}|{room_key}", "title": text["early"]},
                        {"action": f"{PREFIX}|{late}|{room_key}", "title": text["late"]},
                    ],
                },
            }
        )

    async def _clear(self, room_key: str) -> None:
        await self._notify({"message": "clear_notification", "data": {"tag": _tag(room_key)}})

    async def _on_action(self, event: Event) -> None:
        """Handle a button press."""
        parts = str(event.data.get("action", "")).split("|")
        if len(parts) != 3 or parts[0] != PREFIX:
            return
        _, action, room_key = parts
        if action == ACT_SNOOZE:
            self._snooze(room_key)
            await self._clear(room_key)
            return
        if action in (ACT_EARLY, ACT_LATE, ACT_FEARLY, ACT_FLATE):
            direction = TOO_EARLY if action in (ACT_EARLY, ACT_FEARLY) else TOO_LATE
            fert = action in (ACT_FEARLY, ACT_FLATE)
            pool = self._fertilized if fert else self._watered
            for plant_id in pool.pop(room_key, []):
                await self.manager.async_feedback(
                    plant_id, direction, KIND_FERTILIZING if fert else KIND_WATERING
                )
            await self._notify(
                {
                    "message": "clear_notification",
                    "data": {"tag": f"{_tag(room_key)}_fb{'f' if fert else ''}"},
                }
            )
            return
        kind, event_type = {
            ACT_WATER: (KIND_WATERING, EVENT_WATERED),
            ACT_FERTILIZE: (KIND_FERTILIZING, EVENT_FERTILIZED),
        }.get(action, (None, None))
        if kind is None:
            return
        rooms = self.manager.due_by_room()
        watered: list[str] = []
        if room_key in rooms:
            for plant, due_kind in rooms[room_key][1]:
                if due_kind == kind:
                    await self.manager.history.async_add(plant.plant_id, event_type, note="push")
                    watered.append(plant.plant_id)
            self.manager.notify()
        await self._clear(room_key)
        if watered and self.entry.options.get(CONF_NOTIFY_FEEDBACK, True):
            fert = kind == KIND_FERTILIZING
            (self._fertilized if fert else self._watered)[room_key] = watered
            await self._ask_feedback(room_key, rooms[room_key][0], fert)

    def _snooze(self, room_key: str) -> None:
        if (cancel := self._snoozes.pop(room_key, None)) is not None:
            cancel()

        @callback
        def _again(_now: Any) -> None:
            self._snoozes.pop(room_key, None)
            self.entry.async_create_background_task(
                self.hass, self.async_send_room(room_key), "pflanzenpflege_snooze"
            )

        self._snoozes[room_key] = async_call_later(
            self.hass, timedelta(hours=SNOOZE_HOURS), _again
        )
