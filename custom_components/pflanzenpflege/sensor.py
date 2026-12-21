"""Sensors: next watering and next fertilizing per plant."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import voluptuous as vol

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant, SupportsResponse, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PlantCareConfigEntry
from .const import (
    DOMAIN,
    EVENT_REPOTTED,
    EVENT_TYPES,
    SIGNAL_UPDATED,
)
from .manager import KIND_FERTILIZING, KIND_REPOTTING, KIND_WATERING, PlantCareManager
from .model import Plant

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PlantCareConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create sensors for every plant."""
    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        "log_care",
        {
            vol.Required("type"): vol.In(EVENT_TYPES),
            vol.Optional("note"): cv.string,
            vol.Optional("pot_diameter_cm"): vol.All(vol.Coerce(float), vol.Range(min=3, max=120)),
        },
        "async_log_care",
    )
    platform.async_register_entity_service(
        "get_history",
        {
            vol.Optional("limit", default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=500)),
            vol.Optional("types"): vol.All(cv.ensure_list, [vol.In(EVENT_TYPES)]),
        },
        "async_get_history",
        supports_response=SupportsResponse.ONLY,
    )

    manager = entry.runtime_data.manager
    for plant in manager.plants():
        async_add_entities(
            [
                PlantDueSensor(manager, plant, "next_watering", KIND_WATERING),
                PlantDueSensor(manager, plant, "next_fertilizing", KIND_FERTILIZING),
                PlantDueSensor(manager, plant, "next_repotting", KIND_REPOTTING),
            ],
            config_subentry_id=plant.plant_id,
        )


class PlantDueSensor(SensorEntity):
    """Timestamp when a care action is next due."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_should_poll = False

    def __init__(self, manager: PlantCareManager, plant: Plant, key: str, kind: str) -> None:
        self._manager = manager
        self._plant = plant
        self._kind = kind
        self._attr_translation_key = key
        self._attr_unique_id = f"{plant.plant_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, plant.plant_id)},
            name=plant.name,
            model=plant.species,
            manufacturer="Pflanzenpflege",
            suggested_area=plant.area_id,
        )

    @property
    def native_value(self) -> datetime:
        """Return the next due time."""
        return self._manager.status(self._plant, self._kind).due

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Show how the date was computed."""
        return self._manager.status(self._plant, self._kind).attributes

    async def async_added_to_hass(self) -> None:
        """Refresh on care events, rain updates and the hourly tick."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATED, self._handle_update)
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    async def async_log_care(
        self,
        type: str,  # noqa: A002
        note: str | None = None,
        pot_diameter_cm: float | None = None,
    ) -> None:
        """Record a care action for this plant (repotting can update the pot size)."""
        await self._manager.async_log(self._plant.plant_id, type, note=note)
        if type == EVENT_REPOTTED and pot_diameter_cm:
            await self._manager.async_set_pot_diameter(self._plant.plant_id, pot_diameter_cm)

    async def async_get_history(
        self, limit: int = 20, types: list[str] | None = None
    ) -> dict[str, Any]:
        """Return the care history of this plant, newest first."""
        events = self._manager.history.events(self._plant.plant_id)
        if types:
            events = [e for e in events if e["type"] in types]
        return {"events": list(reversed(events))[:limit]}
