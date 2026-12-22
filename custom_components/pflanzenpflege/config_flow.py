"""Config flow for Pflanzenpflege. Each plant is a config subentry."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentry,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from . import images
from .plantbook import (
    PlantbookAuthError,
    PlantbookClient,
    PlantbookError,
    suggest_water_need,
)
from .const import (
    EVENT_WATERED,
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
    CONF_IMAGE_ID,
    CONF_IMAGE_REMOVE,
    CONF_IMAGE_UPLOAD,
    CONF_LAST_WATERED,
    CONF_NOTIFY_FEEDBACK,
    CONF_NOTIFY_SERVICES,
    CONF_SUGGEST_TERMS,
    DEFAULT_SUGGEST_TERMS,
    CONF_NOTIFY_TIME,
    CONF_PLANTBOOK_ID,
    CONF_PLANTBOOK_PID,
    CONF_PLANTBOOK_SECRET,
    CONF_PURCHASE_DATE,
    CONF_SPECIES,
    CONF_SUBSTRATE,
    CONF_TEMP_ENTITY,
    CONF_HUMIDITY_ENTITY,
    CONF_TOXICITY,
    CONF_WATER_NEED,
    DEFAULT_NOTIFY_TIME,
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
CONF_LINK_SPECIES = "link_species"


def _select(options: list[str], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            translation_key=key,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _plant_schema(
    defaults: dict[str, Any], reconfigure: bool = False, can_link: bool = False
) -> vol.Schema:
    """Build the plant form; defaults are shown as suggested values."""

    def opt(key: str) -> vol.Optional:
        value = defaults.get(key)
        if value in (None, ""):
            return vol.Optional(key)
        return vol.Optional(key, description={"suggested_value": value})

    photo_fields: dict[Any, Any] = {
        vol.Optional(CONF_IMAGE_UPLOAD): selector.FileSelector(
            selector.FileSelectorConfig(accept="image/*")
        )
    }
    if reconfigure and defaults.get(CONF_IMAGE_ID):
        photo_fields[vol.Optional(CONF_IMAGE_REMOVE, default=False)] = selector.BooleanSelector()

    link_field: dict[Any, Any] = {}
    if can_link:
        link_field[vol.Optional(CONF_LINK_SPECIES, default=False)] = selector.BooleanSelector()

    return vol.Schema(
        {
            vol.Required(
                CONF_NAME, description={"suggested_value": defaults.get(CONF_NAME)}
            ): selector.TextSelector(),
            **photo_fields,
            opt(CONF_SPECIES): selector.TextSelector(),
            **link_field,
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
            opt(CONF_LAST_WATERED): selector.DateSelector(),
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
    """Defaults for outdoor plants and OpenPlantbook credentials."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Edit the defaults."""
        errors: dict[str, str] = {}
        current = self.config_entry.options
        if user_input is not None:
            cleaned = {k: v for k, v in user_input.items() if v not in (None, "")}
            # An emptied field means "no terms" and switches the daily sync off.
            cleaned[CONF_SUGGEST_TERMS] = (user_input.get(CONF_SUGGEST_TERMS) or "").strip()
            # The stored secret is never sent to the form; empty means unchanged.
            stored = current.get(CONF_PLANTBOOK_SECRET)
            if cleaned.get(CONF_PLANTBOOK_ID) and not cleaned.get(CONF_PLANTBOOK_SECRET) and stored:
                cleaned[CONF_PLANTBOOK_SECRET] = stored
            cid = cleaned.get(CONF_PLANTBOOK_ID)
            secret = cleaned.get(CONF_PLANTBOOK_SECRET)
            if bool(cid) != bool(secret):
                errors["base"] = "plantbook_incomplete"
            elif (cid, secret) != (current.get(CONF_PLANTBOOK_ID), stored) and cid:
                try:
                    await PlantbookClient(self.hass, cid, secret).async_check()
                except PlantbookAuthError:
                    errors["base"] = "plantbook_auth"
                except PlantbookError:
                    errors["base"] = "plantbook_connection"
            if not errors:
                return self.async_create_entry(data=cleaned)
            current = cleaned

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
                opt(
                    CONF_NOTIFY_SERVICES,
                    selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=sorted(
                                name
                                for name in self.hass.services.async_services_for_domain("notify")
                                if name not in ("send_message", "persistent_notification")
                            ),
                            multiple=True,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                ),
                (
                    vol.Optional(
                        CONF_NOTIFY_FEEDBACK,
                        default=current.get(CONF_NOTIFY_FEEDBACK, True),
                    ),
                    selector.BooleanSelector(),
                ),
                (
                    vol.Optional(
                        CONF_NOTIFY_TIME,
                        description={
                            "suggested_value": current.get(CONF_NOTIFY_TIME, DEFAULT_NOTIFY_TIME)
                        },
                    ),
                    selector.TimeSelector(),
                ),
                (
                    vol.Optional(
                        CONF_SUGGEST_TERMS,
                        description={
                            "suggested_value": current.get(CONF_SUGGEST_TERMS, DEFAULT_SUGGEST_TERMS)
                        },
                    ),
                    selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
                ),
                opt(CONF_PLANTBOOK_ID, selector.TextSelector()),
                (
                    vol.Optional(CONF_PLANTBOOK_SECRET),
                    selector.TextSelector(
                        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                    ),
                ),
            ]
        )
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema(fields), errors=errors
        )


class PlantSubentryFlow(ConfigSubentryFlow):
    """Add or edit a plant."""

    def __init__(self) -> None:
        self._pid: str | None = None
        self._defaults: dict[str, Any] = {}
        self._results: dict[str, str] = {}
        self._edit: dict[str, Any] | None = None

    def _plantbook(self):
        """Return the OpenPlantbook cache with a client, if credentials exist."""
        entry = self._get_entry()
        data = getattr(entry, "runtime_data", None)
        cache = getattr(data, "plantbook", None)
        return cache if cache is not None and cache.client is not None else None

    async def _choose(self, cache, pid: str, name: str) -> None:
        """Remember a species and prefill the form from it."""
        self._pid = pid
        self._defaults[CONF_SPECIES] = name
        suggestion = suggest_water_need(await cache.async_ensure(pid))
        if suggestion:
            self._defaults[CONF_WATER_NEED] = suggestion

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Optionally pick or search the species in OpenPlantbook first."""
        cache = self._plantbook()
        if cache is None:
            return await self.async_step_details()
        pending = cache.pop_pending()
        if pending is not None:
            await self._choose(cache, pending[0], pending[1])
            return await self.async_step_details()
        known = dict(cache.suggestions())
        errors: dict[str, str] = {}
        if user_input is not None:
            query = (user_input.get("query") or "").strip()
            if not query:
                return await self.async_step_details()
            if query in known:
                await self._choose(cache, query, known[query])
                return await self.async_step_details()
            try:
                found = await cache.client.async_search(query)
            except PlantbookError:
                errors["base"] = "plantbook_connection"
            else:
                if not found:
                    errors["base"] = "plantbook_no_results"
                else:
                    self._results = {
                        r["pid"]: (r.get("display_pid") or r.get("alias") or r["pid"])
                        for r in found
                        if r.get("pid")
                    }
                    return await self.async_step_pick()
        field: selector.Selector = selector.TextSelector()
        if known:
            field = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[{"value": pid, "label": label} for pid, label in known.items()],
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Optional("query"): field}),
            errors=errors,
        )

    async def async_step_pick(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Choose one of the search results."""
        if user_input is not None:
            pid = user_input["pid"]
            if self._edit is not None:
                return await self._finish_edit(self._edit, None if pid == "none" else pid)
            if pid != "none":
                cache = self._plantbook()
                if cache is not None:
                    await self._choose(cache, pid, self._results.get(pid, pid))
            return await self.async_step_details()
        options = [{"value": pid, "label": label} for pid, label in self._results.items()]
        options.append({"value": "none", "label": "Ohne Artdaten" if self.hass.config.language.startswith("de") else "No species data"})
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {
                    vol.Required("pid"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options, mode=selector.SelectSelectorMode.DROPDOWN
                        )
                    )
                }
            ),
        )

    async def async_step_details(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a plant."""
        if user_input is not None:
            data = dict(user_input)
            title = data.pop(CONF_NAME)
            upload = data.pop(CONF_IMAGE_UPLOAD, None)
            if upload:
                data[CONF_IMAGE_ID] = await images.async_store_upload(self.hass, upload)
            data[CONF_CREATED_AT] = dt_util.now().date().isoformat()
            if self._pid:
                data[CONF_PLANTBOOK_PID] = self._pid
            return self.async_create_entry(title=title, data=data)
        return self.async_show_form(
            step_id="details", data_schema=_plant_schema(self._defaults)
        )

    def _last_watered(self, subentry: ConfigSubentry) -> str | None:
        """Date of the last logged watering, else the date given when adding the plant."""
        data = getattr(self._get_entry(), "runtime_data", None)
        last = data.history.last(subentry.subentry_id, EVENT_WATERED) if data else None
        if last is not None:
            return dt_util.as_local(last).date().isoformat()
        return subentry.data.get(CONF_LAST_WATERED)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Edit a plant."""
        subentry = self._get_reconfigure_subentry()
        cache = self._plantbook()
        errors: dict[str, str] = {}
        defaults = {
            CONF_NAME: subentry.title,
            **subentry.data,
            CONF_LAST_WATERED: self._last_watered(subentry),
        }
        if user_input is not None:
            data = dict(user_input)
            link = data.pop(CONF_LINK_SPECIES, False)
            species = (data.get(CONF_SPECIES) or "").strip()
            changed = species.casefold() != (subentry.data.get(CONF_SPECIES) or "").casefold()
            if not (link or changed):
                return await self._finish_edit(data, subentry.data.get(CONF_PLANTBOOK_PID))
            if cache is None or len(species) < 3:
                return await self._finish_edit(data, None)
            try:
                found = await cache.client.async_search(species)
            except PlantbookError:
                errors["base"] = "plantbook_connection"
            else:
                self._results = {
                    r["pid"]: (r.get("display_pid") or r.get("alias") or r["pid"])
                    for r in found
                    if r.get("pid")
                }
                if self._results:
                    self._edit = data
                    return await self.async_step_pick()
                if not link:
                    return await self._finish_edit(data, None)
                errors["base"] = "plantbook_no_results"
            defaults = {**data, CONF_IMAGE_ID: subentry.data.get(CONF_IMAGE_ID)}
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_plant_schema(defaults, reconfigure=True, can_link=cache is not None),
            errors=errors,
        )

    async def _finish_edit(self, data: dict[str, Any], pid: str | None) -> SubentryFlowResult:
        """Save an edited plant, optionally linked to a species."""
        subentry = self._get_reconfigure_subentry()
        data = dict(data)
        title = data.pop(CONF_NAME)
        upload = data.pop(CONF_IMAGE_UPLOAD, None)
        remove = data.pop(CONF_IMAGE_REMOVE, False)
        old_image = subentry.data.get(CONF_IMAGE_ID)
        if upload:
            data[CONF_IMAGE_ID] = await images.async_store_upload(self.hass, upload)
            await images.async_delete(self.hass, old_image)
        elif remove:
            await images.async_delete(self.hass, old_image)
        elif old_image:
            data[CONF_IMAGE_ID] = old_image
        data[CONF_CREATED_AT] = subentry.data.get(CONF_CREATED_AT)
        if pid:
            data[CONF_PLANTBOOK_PID] = pid
        await self._correct_last_watered(subentry, data)
        return self.async_update_and_abort(self._get_entry(), subentry, title=title, data=data)

    async def _correct_last_watered(self, subentry: ConfigSubentry, data: dict[str, Any]) -> None:
        """A changed date corrects the history once waterings were logged."""
        runtime = getattr(self._get_entry(), "runtime_data", None)
        if runtime is None or runtime.history.last(subentry.subentry_id, EVENT_WATERED) is None:
            return  # nothing logged yet: the date in the plant data counts
        given = data.pop(CONF_LAST_WATERED, None)
        if subentry.data.get(CONF_LAST_WATERED):
            data[CONF_LAST_WATERED] = subentry.data[CONF_LAST_WATERED]
        if not given or given == self._last_watered(subentry):
            return
        day = min(dt_util.parse_date(given), dt_util.now().date())
        await runtime.history.async_correct_last(
            subentry.subentry_id, EVENT_WATERED, dt_util.as_utc(dt_util.start_of_local_day(day))
        )
