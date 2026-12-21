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
    CONF_ORIGIN,
    CONF_POT_DIAMETER,
    CONF_POT_MATERIAL,
    CONF_PURCHASE_DATE,
    CONF_SPECIES,
    CONF_SUBSTRATE,
    CONF_TOXICITY,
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
    origin: str | None = None
    toxicity: str | None = None
    created_at: date | None = None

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
            origin=data.get(CONF_ORIGIN) or None,
            toxicity=data.get(CONF_TOXICITY),
            created_at=_parse_date(data.get(CONF_CREATED_AT)),
        )


def _parse_date(value: Any) -> date | None:
    if not value:
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))
