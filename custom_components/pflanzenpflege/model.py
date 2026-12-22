"""Plant data model (pure Python, no Home Assistant imports)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from .const import (
    CONF_AREA,
    CONF_CREATED_AT,
    CONF_DRAINAGE,
    CONF_LIGHT,
    CONF_PLACEMENT,
    CONF_PRECIP_ENTITY,
    CONF_RAIN_PROTECTED,
    CONF_WEATHER_ENTITY,
    CONF_POT_DIAMETER,
    CONF_POT_MATERIAL,
    CONF_IMAGE_ID,
    CONF_HARDY,
    CONF_LAST_FERTILIZED,
    CONF_LAST_REPOTTED,
    CONF_LAST_WATERED,
    CONF_MOISTURE_ENTITY,
    CONF_MOISTURE_MIN,
    CONF_PLANTBOOK_PID,
    CONF_PURCHASE_DATE,
    CONF_SPECIES,
    CONF_SUBSTRATE,
    CONF_TEMP_ENTITY,
    CONF_HUMIDITY_ENTITY,
    CONF_TOXICITY,
    CONF_WATER_NEED,
)


@dataclass(frozen=True, slots=True)
class Plant:
    """A single plant, built from the data of a config subentry."""

    plant_id: str
    name: str
    area_id: str | None = None
    species: str | None = None
    pot_diameter_cm: float | None = None
    pot_material: str | None = None
    light: str | None = None
    substrate: str | None = None
    drainage: bool = True
    purchase_date: date | None = None
    toxicity: str | None = None
    created_at: date | None = None
    last_watered: date | None = None
    last_fertilized: date | None = None
    last_repotted: date | None = None
    water_need: str = "moderate"
    temperature_entity: str | None = None
    humidity_entity: str | None = None
    placement: str = "indoor"
    rain_protected: bool = False
    weather_entity: str | None = None
    precipitation_entity: str | None = None
    plantbook_pid: str | None = None
    image_id: str | None = None
    moisture_entity: str | None = None
    moisture_min_pct: float | None = None
    hardy: bool = False

    @classmethod
    def from_subentry(cls, plant_id: str, title: str, data: dict[str, Any]) -> Plant:
        """Build a plant from subentry data."""
        return cls(
            plant_id=plant_id,
            name=title,
            area_id=data.get(CONF_AREA),
            species=data.get(CONF_SPECIES) or None,
            pot_diameter_cm=data.get(CONF_POT_DIAMETER),
            pot_material=data.get(CONF_POT_MATERIAL),
            light=data.get(CONF_LIGHT),
            substrate=data.get(CONF_SUBSTRATE),
            drainage=data.get(CONF_DRAINAGE, True),
            purchase_date=_parse_date(data.get(CONF_PURCHASE_DATE)),
            toxicity=data.get(CONF_TOXICITY),
            created_at=_parse_date(data.get(CONF_CREATED_AT)),
            last_watered=_parse_date(data.get(CONF_LAST_WATERED)),
            last_fertilized=_parse_date(data.get(CONF_LAST_FERTILIZED)),
            last_repotted=_parse_date(data.get(CONF_LAST_REPOTTED)),
            water_need=data.get(CONF_WATER_NEED) or "moderate",
            temperature_entity=data.get(CONF_TEMP_ENTITY) or None,
            humidity_entity=data.get(CONF_HUMIDITY_ENTITY) or None,
            placement=data.get(CONF_PLACEMENT) or "indoor",
            rain_protected=bool(data.get(CONF_RAIN_PROTECTED, False)),
            weather_entity=data.get(CONF_WEATHER_ENTITY) or None,
            precipitation_entity=data.get(CONF_PRECIP_ENTITY) or None,
            plantbook_pid=data.get(CONF_PLANTBOOK_PID) or None,
            image_id=data.get(CONF_IMAGE_ID) or None,
            moisture_entity=data.get(CONF_MOISTURE_ENTITY) or None,
            moisture_min_pct=data.get(CONF_MOISTURE_MIN),
            hardy=bool(data.get(CONF_HARDY, False)),
        )


def _parse_date(value: Any) -> date | None:
    if not value:
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))
