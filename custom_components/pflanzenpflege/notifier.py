"""Daily push reminders per room with action buttons (Home Assistant Companion app)."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.util import dt as dt_util

from .care import is_hydro
from .const import (
    CONF_NOTIFY_FEEDBACK,
    CONF_NOTIFY_SERVICES,
    CONF_NOTIFY_TIME,
    DEFAULT_NOTIFY_TIME,
    EVENT_COLD_WARNING,
    EVENT_FERTILIZED,
    EVENT_WATERED,
    NO_ROOM_KEY,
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
ACT_OK = "OK"
ACT_FOK = "FOK"
ACT_FEARLY = "FEARLY"
ACT_FLATE = "FLATE"

TEXT = {
    "de": {
        "title": "Pflanzen: {room}",
        "water": "Alle gegossen",
        "h_water": "Alle nachgefüllt",
        "h_fertilize": "Alle Lösungen gewechselt",
        "cold_title": "Zu kalt für Pflanzen draußen",
        "cold_line": "{plant}: bis {low} °C erwartet",
        "fertilize": "Alle gedüngt",
        "snooze": "Später",
        "fb_title": "Hat der Termin gepasst? {plant}",
        "fb_message": "Keine Antwort heißt: passt.",
        "early": "Zu früh",
        "late": "Zu spät",
        "ok": "Passt",
    },
    "en": {
        "title": "Plants: {room}",
        "water": "All watered",
        "h_water": "All refilled",
        "h_fertilize": "All solutions replaced",
        "cold_title": "Too cold for plants outside",
        "cold_line": "{plant}: down to {low} °C expected",
        "fertilize": "All fertilized",
        "snooze": "Later",
        "fb_title": "Was the timing right? {plant}",
        "fb_message": "No answer means: fine.",
        "early": "Too early",
        "late": "Too late",
        "ok": "Just right",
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
        # Plants still to be asked about, per room and kind of care.
        self._questions: dict[tuple[str, bool], list[str]] = {}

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
        if self.manager.vacation.paused():
            return
        self.entry.async_create_background_task(
            self.hass, self.async_send_all(), "pflanzenpflege_daily_push"
        )

    async def async_send_all(self) -> int:
        """Send a notification for every room with due plants. Returns the room count."""
        rooms = self.manager.due_by_room()
        for key in rooms:
            await self.async_send_room(key)
        await self.async_send_cold()
        return len(rooms)

    async def async_send_cold(self) -> None:
        """Warn once about plants outside that should come in."""
        rows = self.manager.cold_to_warn()
        if not rows or not self.services():
            return
        text = self._text()
        await self._notify(
            {
                "title": text["cold_title"],
                "message": "\n".join(
                    text["cold_line"].format(plant=plant.name, low=round(low)) for plant, low in rows
                ),
                "data": {"tag": "pflanzenpflege_cold"},
            }
        )
        for plant, low in rows:
            await self.manager.history.async_add(
                plant.plant_id, EVENT_COLD_WARNING, note=f"{low:.1f} °C"
            )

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
        for due_kind, action, key in (
            (KIND_WATERING, ACT_WATER, "water"),
            (KIND_FERTILIZING, ACT_FERTILIZE, "fertilize"),
        ):
            plants = [plant for plant, kind in items if kind == due_kind]
            if plants:
                label = text[f"h_{key}" if all(is_hydro(p) for p in plants) else key]
                actions.append({"action": f"{PREFIX}|{action}|{room_key}", "title": label})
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
        """Picture URL of the first plant with a photo."""
        for plant in plants:
            if url := self.manager.plant_picture(plant):
                return url
        return None

    async def _notify(self, payload: dict[str, Any]) -> None:
        for service in self.services():
            try:
                await self.hass.services.async_call("notify", service, payload, blocking=True)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Notification via notify.%s failed: %s", service, err)

    async def _ask_feedback(self, room_key: str, fertilizing: bool = False) -> None:
        """Ask about the next plant of the room; the answer triggers the following question."""
        queue = self._questions.get((room_key, fertilizing), [])
        names = {p.plant_id: p.name for p in self.manager.plants()}
        while queue and queue[0] not in names:
            queue.pop(0)
        tag = f"{_tag(room_key)}_fb{'f' if fertilizing else ''}"
        if not queue:
            self._questions.pop((room_key, fertilizing), None)
            await self._notify({"message": "clear_notification", "data": {"tag": tag}})
            return
        text = self._text()
        plant_id = queue[0]
        early, late, okay = (
            (ACT_FEARLY, ACT_FLATE, ACT_FOK) if fertilizing else (ACT_EARLY, ACT_LATE, ACT_OK)
        )
        actions = [
            {"action": f"{PREFIX}|{act}|{plant_id}", "title": title}
            for act, title in ((early, text["early"]), (late, text["late"]), (okay, text["ok"]))
        ]
        await self._notify(
            {
                "title": text["fb_title"].format(plant=names[plant_id]),
                "message": text["fb_message"],
                "data": {"tag": tag, "actions": actions},
            }
        )

    async def _on_answer(self, action: str, plant_id: str) -> None:
        """Learn from an answer. The plant id is in the action, so this survives a restart."""
        fertilizing = action in (ACT_FEARLY, ACT_FLATE, ACT_FOK)
        if action not in (ACT_OK, ACT_FOK):
            await self.manager.async_feedback(
                plant_id,
                TOO_EARLY if action in (ACT_EARLY, ACT_FEARLY) else TOO_LATE,
                KIND_FERTILIZING if fertilizing else KIND_WATERING,
            )
        plant = next((p for p in self.manager.plants() if p.plant_id == plant_id), None)
        if plant is None:
            return
        room_key = plant.area_id or NO_ROOM_KEY
        queue = self._questions.get((room_key, fertilizing), [])
        if plant_id in queue:
            queue.remove(plant_id)
        await self._ask_feedback(room_key, fertilizing)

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
        if action in (ACT_EARLY, ACT_LATE, ACT_OK, ACT_FEARLY, ACT_FLATE, ACT_FOK):
            await self._on_answer(action, room_key)  # here the last part is the plant id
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
            self._questions[(room_key, fert)] = watered
            await self._ask_feedback(room_key, fert)

    def _snooze(self, room_key: str) -> None:
        if (cancel := self._snoozes.pop(room_key, None)) is not None:
            cancel()

        @callback
        def _again(_now: Any) -> None:
            self._snoozes.pop(room_key, None)
            if self.manager.vacation.paused():
                return
            self.entry.async_create_background_task(
                self.hass, self.async_send_room(room_key), "pflanzenpflege_snooze"
            )

        self._snoozes[room_key] = async_call_later(
            self.hass, timedelta(hours=SNOOZE_HOURS), _again
        )
