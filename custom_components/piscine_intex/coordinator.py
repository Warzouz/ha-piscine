"""Relève périodique des données de l'analyseur."""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import IntexAuthError, IntexClient, IntexError, IntexSessionExpired
from .const import (
    CONF_COUNTRY_CODE,
    CONF_DEVICE_ID,
    CONF_EMAIL,
    CONF_HOME_ID,
    CONF_MAX_AGE,
    CONF_PASSWORD_MD5,
    CONF_SCAN_INTERVAL,
    CONF_SESSION,
    DEFAULT_MAX_AGE,
    DEFAULT_SCAN_INTERVAL,
    CONF_SALT,
    CONF_WEATHER,
    DOMAIN,
    FORECAST_INTERVAL_MIN,
    WA510_PRODUCT_IDS,
)
from .advice import Advice, DayForecast, compute, parse_forecast, weekly_outlook
from .models import AnalyzerState, is_analyzer, parse_device
from .store import PoolStore

_LOGGER = logging.getLogger(__name__)


class PiscineCoordinator(DataUpdateCoordinator[AnalyzerState]):
    """Interroge le cloud et garde le dernier état connu de l'analyseur."""

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: IntexClient, store: PoolStore
    ) -> None:
        interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=interval),
        )
        self.client = client
        self.store = store
        self.options_snapshot = dict(entry.options)
        self.consecutive_failures = 0
        self.last_success = None
        self.forecast: list[DayForecast] = []
        self.advice: list[Advice] = []
        self._forecast_at = None

    @property
    def max_age(self) -> timedelta:
        return timedelta(hours=self.config_entry.options.get(CONF_MAX_AGE, DEFAULT_MAX_AGE))

    def is_fresh(self) -> bool:
        return self.data is not None and self.data.is_fresh(dt_util.utcnow(), self.max_age)

    async def _login(self) -> None:
        data = self.config_entry.data
        await self.client.login(data[CONF_EMAIL], data[CONF_PASSWORD_MD5], data[CONF_COUNTRY_CODE])
        # On garde la session pour éviter une reconnexion à chaque redémarrage :
        # Tuya limite le nombre de connexions.
        self.hass.config_entries.async_update_entry(
            self.config_entry,
            data={**data, CONF_SESSION: {"sid": self.client.sid, "ecode": self.client.ecode}},
        )

    async def _fetch(self) -> list[dict]:
        if not self.client.sid:
            await self._login()
        try:
            return await self.client.devices(self.config_entry.data[CONF_HOME_ID])
        except IntexSessionExpired:
            _LOGGER.debug("Session expirée, reconnexion")
            await self._login()
            return await self.client.devices(self.config_entry.data[CONF_HOME_ID])

    async def _async_update_forecast(self) -> None:
        """Prévisions journalières de l'entité météo choisie (au plus une fois par heure)."""
        entity_id = self.config_entry.options.get(CONF_WEATHER)
        now = dt_util.utcnow()
        if not entity_id:
            self.forecast = []
            return
        if self._forecast_at and now - self._forecast_at < timedelta(minutes=FORECAST_INTERVAL_MIN):
            return
        try:
            response = await self.hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": entity_id, "type": "daily"},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001 - la météo ne doit jamais bloquer les mesures
            _LOGGER.debug("Prévisions météo indisponibles : %s", err)
            return
        rows = ((response or {}).get(entity_id) or {}).get("forecast")
        self.forecast = parse_forecast(rows)
        # Au démarrage, la météo peut ne pas être prête : on réessaie à la relève suivante.
        if self.forecast:
            self._forecast_at = now

    def recompute(self, state: AnalyzerState | None = None) -> None:
        """Recalcule les conseils (après une relève ou un changement de mode)."""
        self.advice = compute(
            state if state is not None else self.data,
            self.store.winter_mode,
            self.forecast,
            dt_util.utcnow(),
            self.max_age,
            salt=self.config_entry.options.get(CONF_SALT, False),
            checklist=self.store.items,
        )

    @property
    def outlook(self) -> dict:
        return weekly_outlook(self.forecast, dt_util.utcnow())

    async def _async_update_data(self) -> AnalyzerState:
        await self._async_update_forecast()
        try:
            devices = await self._fetch()
        except IntexAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except IntexError as err:
            self.consecutive_failures += 1
            self.recompute()
            raise UpdateFailed(f"Cloud Intex injoignable : {err}") from err

        wanted = self.config_entry.data.get(CONF_DEVICE_ID)
        device = next((d for d in devices if d.get("devId") == wanted), None)
        if device is None:
            device = next((d for d in devices if is_analyzer(d, WA510_PRODUCT_IDS)), None)
        if device is None:
            self.consecutive_failures += 1
            raise UpdateFailed("Analyseur introuvable sur le compte Intex Link")

        self.consecutive_failures = 0
        self.last_success = dt_util.utcnow()
        state = parse_device(device)
        self.recompute(state)
        return state
