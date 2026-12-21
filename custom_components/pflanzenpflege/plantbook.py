"""OpenPlantbook access: search, species details, local cache and hints.

Credentials are entered by the user in the integration options. Nothing from the
database is shipped with this repository; details are fetched on request and
cached locally in the Home Assistant storage.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta
from typing import Any

from aiohttp import ClientError

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)

API_BASE = "https://open.plantbook.io/api/v1"
TOKEN_URL = f"{API_BASE}/token/"
CACHE_TTL = timedelta(days=30)
STORE_VERSION = 1
STORE_KEY = "pflanzenpflege.plantbook"
CACHE_FORMAT = 2  # bump when the requested data categories change

# Rough lux values used to compare the plant's light level with the species range.
# These are starting assumptions, not measurements.
LIGHT_LEVEL_LUX = {"bright": 15000.0, "medium": 6000.0, "low": 1500.0}
# Soil moisture thresholds (percent, midpoint of the species range) for the water need.
DRY_BELOW_PCT = 30.0
WET_FROM_PCT = 50.0

CARE_KEYS = ("watering", "sunlight", "soil", "pruning", "fertilization")


class PlantbookError(Exception):
    """Base error."""


class PlantbookAuthError(PlantbookError):
    """Credentials were rejected."""


class PlantbookConnectionError(PlantbookError):
    """The service could not be reached or returned an error."""


class PlantbookClient:
    """Minimal OpenPlantbook client (OAuth2 client credentials)."""

    def __init__(self, hass: HomeAssistant, client_id: str, client_secret: str) -> None:
        self._hass = hass
        self._client_id = client_id
        self._client_secret = client_secret
        self._token: str | None = None
        self._token_until = 0.0

    async def _async_token(self) -> str:
        if self._token and time.monotonic() < self._token_until:
            return self._token
        session = async_get_clientsession(self._hass)
        try:
            async with session.post(
                TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                },
                timeout=20,
            ) as resp:
                if resp.status in (400, 401, 403):
                    raise PlantbookAuthError("credentials rejected")
                if resp.status >= 400:
                    raise PlantbookConnectionError(f"token request failed ({resp.status})")
                payload = await resp.json()
        except (ClientError, TimeoutError) as err:
            raise PlantbookConnectionError("cannot reach OpenPlantbook") from err
        token = payload.get("access_token")
        if not token:
            raise PlantbookAuthError("no token in response")
        expires = float(payload.get("expires_in") or 3600)
        self._token = token
        self._token_until = time.monotonic() + max(expires - 60, 60)
        return token

    async def _async_get(self, path: str, params: dict[str, Any]) -> Any:
        token = await self._async_token()
        session = async_get_clientsession(self._hass)
        try:
            async with session.get(
                f"{API_BASE}/{path}",
                params=params,
                headers={"Authorization": f"Bearer {token}"},
                timeout=20,
            ) as resp:
                if resp.status in (401, 403):
                    self._token = None
                    raise PlantbookAuthError("credentials rejected")
                if resp.status == 404:
                    return None
                if resp.status == 429:
                    raise PlantbookConnectionError("rate limit reached")
                if resp.status >= 400:
                    raise PlantbookConnectionError(f"request failed ({resp.status})")
                return await resp.json()
        except (ClientError, TimeoutError) as err:
            raise PlantbookConnectionError("cannot reach OpenPlantbook") from err

    async def async_check(self) -> None:
        """Raise if the credentials do not work."""
        await self._async_token()

    async def async_search(self, alias: str, limit: int = 15) -> list[dict[str, Any]]:
        """Search species by name (at least 3 characters)."""
        if len(alias.strip()) < 3:
            return []
        data = await self._async_get(
            "plant/search", {"alias": alias.strip(), "limit": limit}
        )
        return list((data or {}).get("results") or [])

    async def async_detail(self, pid: str) -> dict[str, Any] | None:
        """Return the details of a species including care texts."""
        data = await self._async_get(f"plant/detail/{pid}/", {"include": "care,poison"})
        return data if isinstance(data, dict) else None


class PlantbookCache:
    """Local cache of species details."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store = Store(hass, STORE_VERSION, STORE_KEY)
        self._data: dict[str, dict[str, Any]] = {}
        self.client: PlantbookClient | None = None
        self._pending: tuple[str, str, datetime] | None = None

    async def async_load(self) -> None:
        """Load the cache."""
        self._data = await self._store.async_load() or {}

    def set_pending(self, pid: str, name: str) -> None:
        """Remember a species chosen in the search card."""
        self._pending = (pid, name, dt_util.utcnow())

    def pop_pending(self) -> tuple[str, str] | None:
        """Return and clear the chosen species if it is still fresh (30 minutes)."""
        pending, self._pending = self._pending, None
        if pending is None or dt_util.utcnow() - pending[2] > timedelta(minutes=30):
            return None
        return pending[0], pending[1]

    def get(self, pid: str | None) -> dict[str, Any] | None:
        """Return cached details of a species."""
        if not pid:
            return None
        entry = self._data.get(pid)
        return entry.get("data") if entry else None

    def _stale(self, pid: str) -> bool:
        entry = self._data.get(pid)
        if not entry or entry.get("format") != CACHE_FORMAT:
            return True
        try:
            fetched = datetime.fromisoformat(entry["fetched"])
        except (KeyError, ValueError):
            return True
        return dt_util.utcnow() - fetched > CACHE_TTL

    async def async_ensure(self, pid: str) -> dict[str, Any] | None:
        """Fetch a species if missing or stale; keep stale data on errors."""
        if not pid:
            return None
        if self.client is not None and self._stale(pid):
            try:
                detail = await self.client.async_detail(pid)
            except PlantbookError as err:
                _LOGGER.warning("OpenPlantbook lookup failed: %s", err)
            else:
                if detail:
                    self._data[pid] = {
                        "format": CACHE_FORMAT,
                        "fetched": dt_util.utcnow().isoformat(),
                        "data": detail,
                    }
                    await self._store.async_save(self._data)
        return self.get(pid)

    async def async_prune(self, keep: set[str]) -> None:
        """Drop cached species no plant uses any more."""
        stale = [pid for pid in self._data if pid not in keep]
        if stale:
            for pid in stale:
                del self._data[pid]
            await self._store.async_save(self._data)


def _num(value: Any) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def suggest_water_need(detail: dict[str, Any] | None) -> str | None:
    """Suggest dry/moderate/wet from the species' soil moisture range (an assumption)."""
    if not detail:
        return None
    low = _num(detail.get("min_soil_moist"))
    high = _num(detail.get("max_soil_moist"))
    if low is None or high is None:
        return None
    mid = (low + high) / 2
    if mid < DRY_BELOW_PCT:
        return "dry"
    if mid >= WET_FROM_PCT:
        return "wet"
    return "moderate"


def _range_hint(value: float | None, low: Any, high: Any, lo_key: str, hi_key: str) -> str | None:
    lo, hi = _num(low), _num(high)
    if value is None:
        return None
    if lo is not None and value < lo:
        return lo_key
    if hi is not None and value > hi:
        return hi_key
    return None


def species_hints(
    detail: dict[str, Any] | None,
    temperature_c: float | None,
    humidity_pct: float | None,
    light: str | None,
) -> dict[str, Any]:
    """Compare the plant's conditions with the species range."""
    if not detail:
        return {}
    hints: dict[str, Any] = {}
    temp = _range_hint(
        temperature_c, detail.get("min_temp"), detail.get("max_temp"), "too_cold", "too_warm"
    )
    hum = _range_hint(
        humidity_pct,
        detail.get("min_env_humid"),
        detail.get("max_env_humid"),
        "too_dry",
        "too_humid",
    )
    lux = LIGHT_LEVEL_LUX.get(light or "")
    light_hint = _range_hint(
        lux,
        detail.get("min_light_lux"),
        detail.get("max_light_lux"),
        "too_dark",
        "too_bright",
    )
    for key, value in (("temperature", temp), ("humidity", hum), ("light", light_hint)):
        if value:
            hints[key] = value
    return {"species_hints": hints}


_KNOWN_KEYS = {
    "pid", "display_pid", "alias", "category", "scientific_synonyms", "origin",
    "max_light_mmol", "min_light_mmol", "max_light_lux", "min_light_lux",
    "max_temp", "min_temp", "min_temp_survival", "max_env_humid", "min_env_humid",
    "max_soil_moist", "min_soil_moist", "max_soil_ec", "min_soil_ec",
    "image_url", "image_source", "image_license", "common_names", "user_plant",
    *CARE_KEYS,
}


def extra_fields(detail: dict[str, Any] | None) -> dict[str, Any]:
    """Return fields of the detail that this integration does not use yet (e.g. poison)."""
    return {k: v for k, v in (detail or {}).items() if k not in _KNOWN_KEYS and v not in (None, "")}


def care_texts(detail: dict[str, Any] | None) -> dict[str, str]:
    """Return the care texts of a species (only non-empty strings)."""
    care = (detail or {}).get("care")
    source = care if isinstance(care, dict) else (detail or {})
    return {
        key: source[key].strip()
        for key in CARE_KEYS
        if isinstance(source.get(key), str) and source[key].strip()
    }
