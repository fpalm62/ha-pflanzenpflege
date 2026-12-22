"""Rain outlook from weather entities."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import (
    RAIN_MM_THRESHOLD,
    RAIN_PROBABILITY_THRESHOLD,
    RAINING_SENSOR_STATES,
    RAINY_CONDITIONS,
)

_LOGGER = logging.getLogger(__name__)

FEATURE_FORECAST_DAILY = 1
FEATURE_FORECAST_HOURLY = 2


def _is_rainy(item: dict[str, Any]) -> bool:
    if item.get("condition") in RAINY_CONDITIONS:
        return True
    precip = item.get("precipitation")
    if isinstance(precip, (int, float)) and precip >= RAIN_MM_THRESHOLD:
        return True
    prob = item.get("precipitation_probability")
    return isinstance(prob, (int, float)) and prob >= RAIN_PROBABILITY_THRESHOLD


def is_raining_now(hass: HomeAssistant, entity_id: str | None) -> bool:
    """Return True if a rain sensor reports rain right now."""
    if not entity_id:
        return False
    state = hass.states.get(entity_id)
    if state is None:
        return False
    if state.state.lower() in RAINING_SENSOR_STATES:
        return True
    try:
        return float(state.state) > 0 and state.attributes.get("device_class") in (
            "precipitation_intensity",
            "precipitation",
        )
    except ValueError:
        return False


class WeatherWatcher:
    """Caches whether rain is expected within 24 hours per weather entity."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._rain: dict[str, bool] = {}
        self._low: dict[str, float] = {}

    def rain_expected(self, entity_id: str | None) -> bool:
        """Return the cached rain outlook."""
        return bool(entity_id and self._rain.get(entity_id))

    def lowest_temperature(self, entity_id: str | None) -> float | None:
        """Lowest temperature in °C expected within about 24 hours."""
        return self._low.get(entity_id) if entity_id else None

    def _store_low(self, entity_id: str, unit: str | None, items: list[dict[str, Any]]) -> None:
        values = [
            float(v)
            for item in items
            for v in (item.get("templow"), item.get("temperature"))
            if isinstance(v, (int, float))
        ]
        self._low.pop(entity_id, None)
        if values:
            low = min(values)
            if unit == UnitOfTemperature.FAHRENHEIT:
                low = (low - 32) * 5 / 9
            self._low[entity_id] = round(low, 1)

    async def async_refresh(self, entity_ids: set[str]) -> None:
        """Refresh the outlook of the given weather entities."""
        for entity_id in entity_ids:
            self._rain[entity_id] = await self._fetch(entity_id)

    async def _fetch(self, entity_id: str) -> bool:
        state = self._hass.states.get(entity_id)
        if state is None:
            self._low.pop(entity_id, None)
            return False
        unit = state.attributes.get("temperature_unit")
        self._store_low(entity_id, unit, [dict(state.attributes)])
        raining = state.state in RAINY_CONDITIONS
        features = int(state.attributes.get("supported_features", 0) or 0)
        if features & FEATURE_FORECAST_HOURLY:
            forecast_type, horizon = "hourly", 24
        elif features & FEATURE_FORECAST_DAILY:
            forecast_type, horizon = "daily", 1
        else:
            return raining
        try:
            response = await self._hass.services.async_call(
                "weather",
                "get_forecasts",
                {"type": forecast_type},
                target={"entity_id": entity_id},
                blocking=True,
                return_response=True,
            )
        except HomeAssistantError as err:
            _LOGGER.debug("No forecast from %s: %s", entity_id, err)
            return raining
        forecast = (response or {}).get(entity_id, {}).get("forecast", [])
        # The night after today is part of tomorrow's daily entry in many integrations.
        lows = forecast[:24] if forecast_type == "hourly" else forecast[:2]
        self._store_low(entity_id, unit, [dict(state.attributes), *lows])
        return raining or any(_is_rainy(item) for item in forecast[:horizon])
