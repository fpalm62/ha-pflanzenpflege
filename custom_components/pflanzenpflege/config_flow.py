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
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from . import images
from . import plantnet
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
    CONF_ANNOUNCE_PLAYERS,
    CONF_ANNOUNCE_TIME,
    CONF_ANNOUNCE_TTS,
    CONF_COLD_LIMIT,
    CONF_HARDY,
    CONF_LAST_FERTILIZED,
    CONF_LAST_REPOTTED,
    CONF_MOISTURE_ENTITY,
    CONF_MOISTURE_MIN,
    DEFAULT_ANNOUNCE_TIME,
    DEFAULT_COLD_LIMIT_C,
    EVENT_FERTILIZED,
    EVENT_REPOTTED,
    PLACEMENT_OUTDOOR,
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
    CONF_PLANTNET_ENABLED,
    CONF_PLANTNET_KEY,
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
SECTION_ADVANCED = "advanced"
SECTION_ANNOUNCE = "announce"
SECTION_IDENTIFY = "identify"
OUTDOOR_FIELDS = (CONF_RAIN_PROTECTED, CONF_HARDY, CONF_WEATHER_ENTITY, CONF_PRECIP_ENTITY)
LAST_CARE = {
    CONF_LAST_WATERED: EVENT_WATERED,
    CONF_LAST_FERTILIZED: EVENT_FERTILIZED,
    CONF_LAST_REPOTTED: EVENT_REPOTTED,
}


def _flatten(user_input: dict[str, Any], name: str) -> dict[str, Any]:
    """Merge the fields of a form section into the other fields."""
    data = dict(user_input)
    data.update(data.pop(name, None) or {})
    return data


def _opt(defaults: dict[str, Any], key: str) -> vol.Optional:
    """Optional field with the current value as suggestion."""
    value = defaults.get(key)
    if value in (None, ""):
        return vol.Optional(key)
    return vol.Optional(key, description={"suggested_value": value})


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
        return _opt(defaults, key)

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
            opt(CONF_LAST_FERTILIZED): selector.DateSelector(),
            opt(CONF_LAST_REPOTTED): selector.DateSelector(),
            opt(CONF_TOXICITY): _select(TOXICITY_LEVELS, "toxicity"),
            vol.Required(SECTION_ADVANCED, default={}): section(
                vol.Schema(
                    {
                        opt(CONF_MOISTURE_ENTITY): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain="sensor", device_class="moisture")
                        ),
                        opt(CONF_MOISTURE_MIN): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                min=0, max=100, step=1, unit_of_measurement="%",
                                mode=selector.NumberSelectorMode.BOX,
                            )
                        ),
                        opt(CONF_TEMP_ENTITY): selector.EntitySelector(
                            selector.EntitySelectorConfig(
                                domain="sensor", device_class="temperature"
                            )
                        ),
                        opt(CONF_HUMIDITY_ENTITY): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain="sensor", device_class="humidity")
                        ),
                    }
                ),
                {"collapsed": True},
            ),
        }
    )


def _outdoor_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Fields that only matter outside."""
    return vol.Schema(
        {
            vol.Required(
                CONF_RAIN_PROTECTED, default=defaults.get(CONF_RAIN_PROTECTED, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_HARDY, default=defaults.get(CONF_HARDY, False)
            ): selector.BooleanSelector(),
            _opt(defaults, CONF_WEATHER_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="weather")
            ),
            _opt(defaults, CONF_PRECIP_ENTITY): selector.EntitySelector(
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
            user_input = _flatten(_flatten(user_input, SECTION_ANNOUNCE), SECTION_IDENTIFY)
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
            # A typed key wins; otherwise the stored one stays while the switch is on.
            enabled = cleaned.pop(CONF_PLANTNET_ENABLED, False)
            stored_key = self.config_entry.options.get(CONF_PLANTNET_KEY)
            key = (cleaned.pop(CONF_PLANTNET_KEY, None) or "").strip()
            if not key and enabled:
                key = stored_key
                if not key:
                    errors["base"] = "plantnet_incomplete"
            if key:
                cleaned[CONF_PLANTNET_KEY] = key
            if key and key != stored_key and not errors:
                try:
                    await plantnet.async_check(self.hass, key)
                except plantnet.PlantnetAuthError:
                    errors["base"] = "plantnet_auth"
                except plantnet.PlantnetError:
                    errors["base"] = "plantnet_connection"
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
                (
                    vol.Optional(
                        CONF_COLD_LIMIT,
                        default=current.get(CONF_COLD_LIMIT, DEFAULT_COLD_LIMIT_C),
                    ),
                    selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=-10, max=20, step=0.5, unit_of_measurement="°C",
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                ),
                (
                    vol.Required(SECTION_ANNOUNCE, default={}),
                    section(
                        vol.Schema(
                            dict(
                                [
                                    opt(
                                        CONF_ANNOUNCE_PLAYERS,
                                        selector.EntitySelector(
                                            selector.EntitySelectorConfig(
                                                domain="media_player", multiple=True
                                            )
                                        ),
                                    ),
                                    opt(
                                        CONF_ANNOUNCE_TTS,
                                        selector.EntitySelector(
                                            selector.EntitySelectorConfig(domain="tts")
                                        ),
                                    ),
                                    (
                                        vol.Optional(
                                            CONF_ANNOUNCE_TIME,
                                            description={
                                                "suggested_value": current.get(
                                                    CONF_ANNOUNCE_TIME, DEFAULT_ANNOUNCE_TIME
                                                )
                                            },
                                        ),
                                        selector.TimeSelector(),
                                    ),
                                ]
                            )
                        ),
                        {"collapsed": True},
                    ),
                ),
                (
                    vol.Required(SECTION_IDENTIFY, default={}),
                    section(
                        vol.Schema(
                            {
                                vol.Optional(
                                    CONF_PLANTNET_ENABLED,
                                    default=bool(current.get(CONF_PLANTNET_KEY)),
                                ): selector.BooleanSelector(),
                                vol.Optional(CONF_PLANTNET_KEY): selector.TextSelector(
                                    selector.TextSelectorConfig(
                                        type=selector.TextSelectorType.PASSWORD
                                    )
                                ),
                            }
                        ),
                        {"collapsed": True},
                    ),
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
        self._edit_pid: str | None = None
        self._new: dict[str, Any] | None = None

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
            data = _flatten(user_input, SECTION_ADVANCED)
            if data.get(CONF_PLACEMENT) == PLACEMENT_OUTDOOR:
                self._new = data
                return await self.async_step_outdoor()
            return await self._create(data)
        return self.async_show_form(
            step_id="details", data_schema=_plant_schema(self._defaults)
        )

    async def _create(self, data: dict[str, Any]) -> SubentryFlowResult:
        """Create the plant."""
        data = dict(data)
        title = data.pop(CONF_NAME)
        upload = data.pop(CONF_IMAGE_UPLOAD, None)
        if upload:
            data[CONF_IMAGE_ID] = await images.async_store_upload(self.hass, upload)
        data[CONF_CREATED_AT] = dt_util.now().date().isoformat()
        if self._pid:
            data[CONF_PLANTBOOK_PID] = self._pid
        return self.async_create_entry(title=title, data=data)

    async def async_step_outdoor(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Rain and cold: only asked for plants outside."""
        if user_input is not None:
            if self._edit is not None:
                return await self._save({**self._edit, **user_input}, self._edit_pid)
            return await self._create({**(self._new or {}), **user_input})
        defaults = self._get_reconfigure_subentry().data if self._edit is not None else {}
        return self.async_show_form(step_id="outdoor", data_schema=_outdoor_schema(defaults))

    def _last_date(self, subentry: ConfigSubentry, key: str) -> str | None:
        """Date of the last logged care, else the date given in the form."""
        data = getattr(self._get_entry(), "runtime_data", None)
        last = data.history.last(subentry.subentry_id, LAST_CARE[key]) if data else None
        if last is not None:
            return dt_util.as_local(last).date().isoformat()
        return subentry.data.get(key)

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
            **{key: self._last_date(subentry, key) for key in LAST_CARE},
        }
        if user_input is not None:
            data = _flatten(user_input, SECTION_ADVANCED)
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
        """Save an edited plant; plants outside get one more step first."""
        if data.get(CONF_PLACEMENT) == PLACEMENT_OUTDOOR:
            self._edit, self._edit_pid = data, pid
            return await self.async_step_outdoor()
        return await self._save(data, pid)

    async def _save(self, data: dict[str, Any], pid: str | None) -> SubentryFlowResult:
        """Store the edited plant, optionally linked to a species."""
        subentry = self._get_reconfigure_subentry()
        runtime = getattr(self._get_entry(), "runtime_data", None)
        data = dict(data)
        title = data.pop(CONF_NAME)
        upload = data.pop(CONF_IMAGE_UPLOAD, None)
        remove = data.pop(CONF_IMAGE_REMOVE, False)
        image = subentry.data.get(CONF_IMAGE_ID)
        if upload:  # the previous photo stays in the diary
            image = await images.async_store_upload(self.hass, upload)
        elif remove and image and runtime is not None:
            image = await runtime.photos.async_remove(subentry.subentry_id, image)
        if image:
            data[CONF_IMAGE_ID] = image
        data[CONF_CREATED_AT] = subentry.data.get(CONF_CREATED_AT)
        if pid:
            data[CONF_PLANTBOOK_PID] = pid
        if runtime is not None:
            for key in LAST_CARE:
                await self._correct_last(runtime.history, subentry, data, key)
        return self.async_update_and_abort(self._get_entry(), subentry, title=title, data=data)

    async def _correct_last(
        self, history: Any, subentry: ConfigSubentry, data: dict[str, Any], key: str
    ) -> None:
        """A changed date corrects the history once care was logged."""
        event = LAST_CARE[key]
        if history.last(subentry.subentry_id, event) is None:
            return  # nothing logged yet: the date in the plant data counts
        given = data.pop(key, None)
        if subentry.data.get(key):
            data[key] = subentry.data[key]
        if not given or given == self._last_date(subentry, key):
            return
        day = min(dt_util.parse_date(given), dt_util.now().date())
        await history.async_correct_last(
            subentry.subentry_id, event, dt_util.as_utc(dt_util.start_of_local_day(day))
        )
