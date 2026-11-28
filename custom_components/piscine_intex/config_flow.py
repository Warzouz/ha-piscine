"""Configuration de l'intégration depuis l'interface."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import IntexAuthError, IntexClient, IntexError, new_client_id, password_md5
from .const import (
    CONF_CLIENT_ID,
    CONF_COUNTRY_CODE,
    CONF_DEVICE_ID,
    CONF_EMAIL,
    CONF_HOME_ID,
    CONF_MAX_AGE,
    CONF_PASSWORD_MD5,
    CONF_SALT,
    CONF_SCAN_INTERVAL,
    CONF_SESSION,
    CONF_WEATHER,
    DEFAULT_MAX_AGE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LEGACY_DOMAIN,
    MAX_MAX_AGE,
    MAX_SCAN_INTERVAL,
    MIN_MAX_AGE,
    MIN_SCAN_INTERVAL,
    WA510_PRODUCT_IDS,
)
from .models import is_analyzer

CONF_PASSWORD = "password"

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_EMAIL): str,
        vol.Required(CONF_PASSWORD): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        ),
        vol.Required(CONF_COUNTRY_CODE, default="33"): str,
    }
)


class NoAnalyzer(Exception):
    """Aucun analyseur sur le compte."""


class PiscineConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._legacy: dict[str, Any] | None = None

    async def _validate(self, email: str, pwd_md5: str, country: str) -> dict[str, Any]:
        """Se connecte et cherche l'analyseur ; renvoie les données de l'entrée."""
        client = IntexClient(async_get_clientsession(self.hass), new_client_id())
        await client.login(email, pwd_md5, country)
        for home in await client.homes():
            for device in await client.devices(home["id"]):
                if is_analyzer(device, WA510_PRODUCT_IDS):
                    return {
                        CONF_EMAIL: email,
                        CONF_PASSWORD_MD5: pwd_md5,
                        CONF_COUNTRY_CODE: country,
                        CONF_CLIENT_ID: client.client_id,
                        CONF_HOME_ID: home["id"],
                        CONF_DEVICE_ID: device["devId"],
                        CONF_SESSION: {"sid": client.sid, "ecode": client.ecode},
                        "title": device.get("name") or "Piscine",
                    }
        raise NoAnalyzer

    async def _try(self, email: str, pwd_md5: str, country: str) -> tuple[dict | None, str | None]:
        try:
            return await self._validate(email.strip(), pwd_md5, country.strip()), None
        except IntexAuthError:
            return None, "invalid_auth"
        except IntexError:
            return None, "cannot_connect"
        except NoAnalyzer:
            return None, "no_analyzer"

    async def _create(self, data: dict[str, Any]) -> ConfigFlowResult:
        title = data.pop("title")
        await self.async_set_unique_id(data[CONF_DEVICE_ID])
        self._abort_if_unique_id_configured()
        weather = self.hass.states.async_entity_ids("weather")
        options = {CONF_WEATHER: weather[0]} if weather else {}
        return self.async_create_entry(title=title, data=data, options=options)

    def _legacy_credentials(self) -> dict[str, Any] | None:
        """Identifiants déjà saisis dans l'ancienne intégration intex_pool."""
        for entry in self.hass.config_entries.async_entries(LEGACY_DOMAIN):
            email, password = entry.data.get("email"), entry.data.get("password")
            if email and password:
                return {
                    CONF_EMAIL: email,
                    CONF_PASSWORD_MD5: password_md5(password),
                    CONF_COUNTRY_CODE: str(entry.data.get("country_code", "33")),
                }
        return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None and self._legacy is None:
            self._legacy = self._legacy_credentials()
            if self._legacy:
                return await self.async_step_legacy()
        errors: dict[str, str] = {}
        if user_input is not None:
            data, error = await self._try(
                user_input[CONF_EMAIL],
                password_md5(user_input[CONF_PASSWORD]),
                user_input[CONF_COUNTRY_CODE],
            )
            if data:
                return await self._create(data)
            errors["base"] = error or "unknown"
        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_legacy(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Propose de reprendre le compte de l'ancienne intégration."""
        assert self._legacy is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            data, error = await self._try(
                self._legacy[CONF_EMAIL],
                self._legacy[CONF_PASSWORD_MD5],
                self._legacy[CONF_COUNTRY_CODE],
            )
            if data:
                return await self._create(data)
            errors["base"] = error or "unknown"
        return self.async_show_form(
            step_id="legacy",
            data_schema=vol.Schema({}),
            errors=errors,
            description_placeholders={"email": self._legacy[CONF_EMAIL]},
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data, error = await self._try(
                entry.data[CONF_EMAIL],
                password_md5(user_input[CONF_PASSWORD]),
                entry.data[CONF_COUNTRY_CODE],
            )
            if data:
                data.pop("title")
                return self.async_update_reload_and_abort(entry, data={**entry.data, **data})
            errors["base"] = error or "unknown"
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PASSWORD): selector.TextSelector(
                        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                    )
                }
            ),
            errors=errors,
            description_placeholders={"email": entry.data[CONF_EMAIL]},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PiscineOptionsFlow()


class PiscineOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)),
                vol.Required(
                    CONF_MAX_AGE, default=options.get(CONF_MAX_AGE, DEFAULT_MAX_AGE)
                ): vol.All(vol.Coerce(int), vol.Range(min=MIN_MAX_AGE, max=MAX_MAX_AGE)),
                vol.Optional(
                    CONF_WEATHER,
                    description={"suggested_value": options.get(CONF_WEATHER)},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="weather")),
                vol.Required(CONF_SALT, default=options.get(CONF_SALT, False)): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
