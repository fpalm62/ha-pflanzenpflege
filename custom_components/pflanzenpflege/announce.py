"""Daily spoken announcement of the due care, e.g. on Sonos speakers."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ANNOUNCE_PLAYERS,
    CONF_ANNOUNCE_TIME,
    CONF_ANNOUNCE_TTS,
    DEFAULT_ANNOUNCE_TIME,
)
from .manager import PlantCareManager

_LOGGER = logging.getLogger(__name__)


class Announcer:
    """Speaks the due tasks via a text-to-speech entity."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, manager: PlantCareManager) -> None:
        self.hass = hass
        self.entry = entry
        self.manager = manager

    def _targets(self) -> tuple[str | None, list[str]]:
        options = self.entry.options
        return options.get(CONF_ANNOUNCE_TTS), list(options.get(CONF_ANNOUNCE_PLAYERS) or [])

    @callback
    def async_start(self) -> None:
        """Schedule the announcement if it is set up."""
        tts, players = self._targets()
        if not tts or not players:
            return
        at = dt_util.parse_time(self.entry.options.get(CONF_ANNOUNCE_TIME) or DEFAULT_ANNOUNCE_TIME)
        self.entry.async_on_unload(
            async_track_time_change(self.hass, self._daily, at.hour, at.minute, 0)
        )

    @callback
    def _daily(self, _now: Any) -> None:
        if self.manager.vacation.paused():
            return
        self.entry.async_create_background_task(
            self.hass, self.async_announce(), "pflanzenpflege_announce"
        )

    def message(self) -> str | None:
        """Text of the announcement; None if nothing is due."""
        rooms = self.manager.due_by_room()
        if not rooms:
            return None
        german = self.hass.config.language.startswith("de")
        parts = []
        plant_ids = set()
        for room, items in rooms.values():
            tasks: dict[str, list[str]] = {}
            for plant, kind in items:
                plant_ids.add(plant.plant_id)
                tasks.setdefault(plant.name, []).append(self.manager.task_text(plant, kind))
            joined = ", ".join(
                f"{name} {(' und ' if german else ' and ').join(kinds)}"
                for name, kinds in tasks.items()
            )
            parts.append(f"{room}: {joined}.")
        count = len(plant_ids)
        if german:
            head = "Heute braucht eine Pflanze Pflege." if count == 1 else (
                f"Heute brauchen {count} Pflanzen Pflege."
            )
        else:
            head = "One plant needs care today." if count == 1 else (
                f"{count} plants need care today."
            )
        return " ".join([head, *parts])

    async def async_announce(self) -> bool:
        """Speak the due tasks now. Returns whether something was announced."""
        tts, players = self._targets()
        text = self.message()
        if not tts or not players or text is None:
            return False
        try:
            await self.hass.services.async_call(
                "tts",
                "speak",
                {"entity_id": tts, "media_player_entity_id": players, "message": text},
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Announcement failed: %s", err)
            return False
        return True
