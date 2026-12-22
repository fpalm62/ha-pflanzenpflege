"""Shared entity helpers."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN
from .model import Plant


def plant_device_info(plant: Plant) -> DeviceInfo:
    """Device of a plant; identical for all platforms, whichever is set up first."""
    return DeviceInfo(
        identifiers={(DOMAIN, plant.plant_id)},
        name=plant.name,
        model=plant.species,
        manufacturer="Pflanzenpflege",
        suggested_area=plant.area_id,
    )
