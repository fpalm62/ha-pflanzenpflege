"""Config flow for Pflanzenpflege. Each plant is a config subentry."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AREA,
    CONF_CREATED_AT,
    CONF_DRAINAGE,
    CONF_LIGHT,
    CONF_DEFAULT_PRECIP,
    CONF_DEFAULT_WEATHER,
    CONF_ORIGIN,
    CONF_PLACEMENT,
    CONF_PRECIP_ENTITY,
    CONF_RAIN_PROTECTED,
    CONF_WEATHER_ENTITY,
    CONF_POT_DIAMETER,
    CONF_POT_MATERIAL,
    CONF_PURCHASE_DATE,
    CONF_SPECIES,
    CONF_SUBSTRATE,
    CONF_TEMP_ENTITY,
    CONF_HUMIDITY_ENTITY,
    CONF_TOXICITY,
    CONF_WATER_NEED,
    DOMAIN,
    LIGHT_LEVELS,
    PLACEMENTS,
    POT_MATERIALS,
    SUBENTRY_PLANT,
    SUBSTRATES,
    TOXICITY_LEVELS,
    WATER_NEEDS,
)

CONF_NAME = "name"


def _select(options: list[str], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            translation_key=key,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _plant_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build the plant form; defaults are shown as suggested values."""

    def opt(key: str) -> vol.Optional:
        value = defaults.get(key)
        if value in (None, ""):
            return vol.Optional(key)
        return vol.Optional(key, description={"suggested_value": value})

    return vol.Schema(
        {
            vol.Required(
                CONF_NAME, description={"suggested_value": defaults.get(CONF_NAME)}
            ): selector.TextSelector(),
            opt(CONF_SPECIES): selector.TextSelector(),
            vol.Required(
                CONF_WATER_NEED, default=defaults.get(CONF_WATER_NEED, "moderate")
            ): _select(WATER_NEEDS, "water_need"),
            vol.Required(
                CONF_AREA, description={"suggested_value": defaults.get(CONF_AREA)}
            ): selector.AreaSelector(),
            vol.Required(
                CONF_PLACEMENT, default=defaults.get(CONF_PLACEMENT, "indoor")
            ): _select(PLACEMENTS, "placement"),
            opt(CONF_POT_DIAMETER): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=3, max=120, step=0.5, unit_of_measurement="cm",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            opt(CONF_POT_MATERIAL): _select(POT_MATERIALS, "pot_material"),
            opt(CONF_LIGHT): _select(LIGHT_LEVELS, "light"),
            opt(CONF_SUBSTRATE): _select(SUBSTRATES, "substrate"),
            vol.Required(
                CONF_DRAINAGE, default=defaults.get(CONF_DRAINAGE, True)
            ): selector.BooleanSelector(),
            opt(CONF_PURCHASE_DATE): selector.DateSelector(),
            opt(CONF_ORIGIN): selector.TextSelector(),
            opt(CONF_TOXICITY): _select(TOXICITY_LEVELS, "toxicity"),
            opt(CONF_TEMP_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
            ),
            opt(CONF_HUMIDITY_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="humidity")
            ),
            vol.Required(
                CONF_RAIN_PROTECTED, default=defaults.get(CONF_RAIN_PROTECTED, False)
            ): selector.BooleanSelector(),
            opt(CONF_WEATHER_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="weather")
            ),
            opt(CONF_PRECIP_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="sensor", device_class="precipitation_intensity"
                )
            ),
        }
    )


class PlantCareConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create the single Pflanzenpflege entry."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Create the entry without any questions."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Pflanzenpflege", data={})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Options: default weather and rain sensor for outdoor plants."""
        return PlantCareOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Plants are added as subentries."""
        return {SUBENTRY_PLANT: PlantSubentryFlow}


class PlantCareOptionsFlow(OptionsFlow):
    """Defaults for outdoor plants."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Edit the defaults."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options

        def opt(key: str, sel: selector.Selector) -> tuple[vol.Optional, selector.Selector]:
            value = current.get(key)
            if value:
                return vol.Optional(key, description={"suggested_value": value}), sel
            return vol.Optional(key), sel

        fields = dict(
            [
                opt(
                    CONF_DEFAULT_WEATHER,
                    selector.EntitySelector(selector.EntitySelectorConfig(domain="weather")),
                ),
                opt(
                    CONF_DEFAULT_PRECIP,
                    selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain="sensor", device_class="precipitation_intensity"
                        )
                    ),
                ),
            ]
        )
        return self.async_show_form(step_id="init", data_schema=vol.Schema(fields))


class PlantSubentryFlow(ConfigSubentryFlow):
    """Add or edit a plant."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Add a plant."""
        if user_input is not None:
            data = dict(user_input)
            title = data.pop(CONF_NAME)
            data[CONF_CREATED_AT] = dt_util.now().date().isoformat()
            return self.async_create_entry(title=title, data=data)
        return self.async_show_form(step_id="user", data_schema=_plant_schema({}))

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Edit a plant."""
        subentry = self._get_reconfigure_subentry()
        if user_input is not None:
            data = dict(user_input)
            title = data.pop(CONF_NAME)
            data[CONF_CREATED_AT] = subentry.data.get(CONF_CREATED_AT)
            return self.async_update_and_abort(
                self._get_entry(), subentry, title=title, data=data
            )
        defaults = {CONF_NAME: subentry.title, **subentry.data}
        return self.async_show_form(
            step_id="reconfigure", data_schema=_plant_schema(defaults)
        )
