"""Buttons to log watering and fertilizing, usable from dashboards."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PlantCareConfigEntry
from .care import is_hydro
from .const import EVENT_FERTILIZED, EVENT_REPOTTED, EVENT_WATERED
from .entity import plant_device_info
from .learning import TOO_EARLY, TOO_LATE
from .manager import KIND_FERTILIZING, KIND_WATERING, PlantCareManager
from .model import Plant

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PlantCareConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create a watered and a fertilized button per plant."""
    manager = entry.runtime_data.manager
    for plant in manager.plants():
        async_add_entities(
            [
                PlantCareButton(manager, plant, "watered", EVENT_WATERED),
                PlantCareButton(manager, plant, "fertilized", EVENT_FERTILIZED),
                PlantCareButton(manager, plant, "repotted", EVENT_REPOTTED),
                PlantCareButton(manager, plant, "too_early", feedback=TOO_EARLY),
                PlantCareButton(manager, plant, "too_late", feedback=TOO_LATE),
                PlantCareButton(
                    manager, plant, "fertilizer_too_early", feedback=TOO_EARLY, kind=KIND_FERTILIZING
                ),
                PlantCareButton(
                    manager, plant, "fertilizer_too_late", feedback=TOO_LATE, kind=KIND_FERTILIZING
                ),
            ],
            config_subentry_id=plant.plant_id,
        )


class PlantCareButton(ButtonEntity):
    """Logs a care action for a plant when pressed."""

    _attr_has_entity_name = True

    def __init__(
        self,
        manager: PlantCareManager,
        plant: Plant,
        key: str,
        event: str | None = None,
        feedback: str | None = None,
        kind: str = KIND_WATERING,
    ) -> None:
        self._manager = manager
        self._plant = plant
        self._event = event
        self._feedback = feedback
        self._kind = kind
        # Hydro plants are refilled instead of watered; the unique id stays the same.
        self._attr_translation_key = f"hydro_{key}" if is_hydro(plant) and event and event != EVENT_REPOTTED else key
        self._attr_unique_id = f"{plant.plant_id}_button_{key}"
        self._attr_device_info = plant_device_info(plant)

    async def async_press(self) -> None:
        """Log the action or give feedback on the last watering."""
        if self._feedback:
            await self._manager.async_feedback(self._plant.plant_id, self._feedback, self._kind)
        elif self._event:
            await self._manager.async_log(self._plant.plant_id, self._event, note="button")
