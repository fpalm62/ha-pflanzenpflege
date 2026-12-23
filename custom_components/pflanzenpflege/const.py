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
CONF_LAST_WATERED = "last_watered"
CONF_LAST_FERTILIZED = "last_fertilized"
CONF_LAST_REPOTTED = "last_repotted"
CONF_MOISTURE_ENTITY = "moisture_entity"
CONF_MOISTURE_MIN = "moisture_min_pct"
CONF_HARDY = "hardy"
CONF_TOXICITY = "toxicity"
CONF_CREATED_AT = "created_at"
CONF_WATER_NEED = "water_need"
CONF_TEMP_ENTITY = "temperature_entity"
CONF_HUMIDITY_ENTITY = "humidity_entity"
CONF_PLANTBOOK_PID = "plantbook_pid"
CONF_IMAGE_ID = "image_id"
CONF_IMAGE_UPLOAD = "photo"
CONF_IMAGE_REMOVE = "remove_photo"
CONF_PLANTBOOK_ID = "plantbook_client_id"
CONF_PLANTBOOK_SECRET = "plantbook_client_secret"
CONF_PLANTNET_ENABLED = "plantnet_enabled"  # form only: switching it off deletes the key
CONF_PLANTNET_KEY = "plantnet_api_key"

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
EVENT_PEST_FOUND = "pest_found"
EVENT_ILLNESS_FOUND = "illness_found"
EVENT_RAIN = "rain"  # logged automatically, not offered in the service
EVENT_TYPES = [
    EVENT_WATERED,
    EVENT_FERTILIZED,
    EVENT_REPOTTED,
    EVENT_PEST_TREATED,
    EVENT_CHECKED,
    EVENT_PEST_FOUND,
    EVENT_ILLNESS_FOUND,
]
HEALTH_EVENTS = {EVENT_PEST_FOUND, EVENT_ILLNESS_FOUND, EVENT_PEST_TREATED, EVENT_CHECKED}

CONF_PLACEMENT = "placement"
CONF_RAIN_PROTECTED = "rain_protected"
CONF_WEATHER_ENTITY = "weather_entity"
CONF_PRECIP_ENTITY = "precipitation_entity"
CONF_DEFAULT_WEATHER = "default_weather_entity"
CONF_DEFAULT_PRECIP = "default_precipitation_entity"
RAIN_WATERING_MM_24H = 5.0

PLACEMENT_INDOOR = "indoor"
PLACEMENT_OUTDOOR = "outdoor"
PLACEMENTS = [PLACEMENT_INDOOR, PLACEMENT_OUTDOOR]

RAINY_CONDITIONS = {"rainy", "pouring", "lightning-rainy", "snowy-rainy", "hail"}
RAIN_MM_THRESHOLD = 0.5
RAIN_PROBABILITY_THRESHOLD = 60
RAINING_SENSOR_STATES = {"raining", "rain", "on", "wet"}

SIGNAL_UPDATED = f"{DOMAIN}_updated"

CONF_NOTIFY_SERVICES = "notify_services"
CONF_NOTIFY_TIME = "notify_time"
DEFAULT_NOTIFY_TIME = "08:00:00"
UNDO_HOURS = 24  # care entries can be undone this long
SNOOZE_HOURS = 3
NO_ROOM_KEY = "none"

CONF_SUGGEST_TERMS = "suggestion_terms"
DEFAULT_SUGGEST_TERMS = (
    "monstera, ficus, pothos, epipremnum, philodendron, sansevieria, dracaena, "
    "calathea, zamioculcas, aloe, chlorophytum, spathiphyllum, orchid, cactus, "
    "begonia, pilea, yucca, hoya, anthurium, schefflera"
)

CONF_NOTIFY_FEEDBACK = "notify_feedback"
EVENT_FEEDBACK_EARLY = "feedback_too_early"
EVENT_FEEDBACK_LATE = "feedback_too_late"

CONF_COLD_LIMIT = "cold_limit_c"
DEFAULT_COLD_LIMIT_C = 5.0
COLD_REPEAT_DAYS = 7  # warn again about the same plant after this time
EVENT_COLD_WARNING = "cold_warning"

DEFAULT_MOISTURE_MIN_PCT = 20.0
MOISTURE_MAX_AGE_HOURS = 24  # older readings are ignored
MOISTURE_SETTLE_HOURS = 12  # ignore "dry" right after watering

CONF_ANNOUNCE_PLAYERS = "announce_players"
CONF_ANNOUNCE_TTS = "announce_tts"
CONF_ANNOUNCE_TIME = "announce_time"
DEFAULT_ANNOUNCE_TIME = "18:00:00"
