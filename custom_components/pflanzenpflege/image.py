"""Image entities: the photo of a plant."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import PlantCareConfigEntry
from .const import DOMAIN
from .images import image_path
from .model import Plant

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PlantCareConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create an image entity for every plant that has a photo."""
    for plant in entry.runtime_data.manager.plants():
        if plant.image_id:
            async_add_entities(
                [PlantImage(hass, plant)], config_subentry_id=plant.plant_id
            )


class PlantImage(ImageEntity):
    """The photo of a plant."""

    _attr_has_entity_name = True
    _attr_translation_key = "photo"
    _attr_content_type = "image/jpeg"

    def __init__(self, hass: HomeAssistant, plant: Plant) -> None:
        super().__init__(hass)
        self._hass = hass
        self._plant = plant
        self._attr_unique_id = f"{plant.plant_id}_image"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, plant.plant_id)})
        self._attr_image_last_updated: datetime = dt_util.utcnow()

    async def async_image(self) -> bytes | None:
        """Return the photo."""
        path = image_path(self._hass, self._plant.image_id)
        return await self._hass.async_add_executor_job(
            lambda: path.read_bytes() if path.is_file() else None
        )
