"""Constants for the Pflanzenpflege integration."""

from __future__ import annotations

DOMAIN = "pflanzenpflege"
SUBENTRY_PLANT = "plant"

CONF_SPECIES = "species"
CONF_AREA = "area"
CONF_POT_DIAMETER = "pot_diameter_cm"
CONF_POT_MATERIAL = "pot_material"
CONF_LIGHT = "light"
CONF_SUBSTRATE = "substrate"
CONF_DRAINAGE = "drainage"
CONF_PURCHASE_DATE = "purchase_date"
CONF_ORIGIN = "origin"
CONF_TOXICITY = "toxicity"
CONF_CREATED_AT = "created_at"
CONF_WATER_NEED = "water_need"
CONF_TEMP_ENTITY = "temperature_entity"
CONF_HUMIDITY_ENTITY = "humidity_entity"

WATER_NEEDS = ["dry", "moderate", "wet"]
POT_MATERIALS = ["clay", "plastic", "ceramic", "other"]
LIGHT_LEVELS = ["bright", "medium", "low"]
SUBSTRATES = ["soil", "coco", "hydro", "mineral", "other"]
TOXICITY_LEVELS = ["unknown", "none", "pets", "humans", "both"]

EVENT_WATERED = "watered"
EVENT_FERTILIZED = "fertilized"
EVENT_REPOTTED = "repotted"
EVENT_PEST_TREATED = "pest_treated"
EVENT_CHECKED = "checked"
EVENT_TYPES = [
    EVENT_WATERED,
    EVENT_FERTILIZED,
    EVENT_REPOTTED,
    EVENT_PEST_TREATED,
    EVENT_CHECKED,
]

SIGNAL_PLANT_UPDATED = f"{DOMAIN}_plant_updated_{{}}"
