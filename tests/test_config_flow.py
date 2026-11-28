"""Parcours de configuration."""
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.piscine_intex.api import IntexAuthError, IntexError
from custom_components.piscine_intex.const import (
    CONF_DEVICE_ID,
    CONF_PASSWORD_MD5,
    DOMAIN,
)

from .conftest import DEVICE_ID, make_device

USER = {"email": "famille@example.com", "password": "secret", "country_code": "33"}


@pytest.fixture
def flow_client():
    with (
        patch("custom_components.piscine_intex.config_flow.IntexClient", autospec=True) as cls,
        patch("custom_components.piscine_intex.async_setup_entry", return_value=True),
    ):
        instance = cls.return_value
        instance.sid, instance.ecode, instance.client_id = "s", "e", "c" * 44
        instance.login = AsyncMock()
        instance.homes = AsyncMock(return_value=[{"id": 1, "name": "Maison"}])
        instance.devices = AsyncMock(return_value=[{"devId": "prise", "productId": "x"}, make_device()])
        yield instance


async def test_user_flow(hass, flow_client):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_DEVICE_ID] == DEVICE_ID
    # Le mot de passe en clair n'est jamais enregistré.
    assert "password" not in result["data"]
    assert result["data"][CONF_PASSWORD_MD5] == "5ebe2294ecd0e0f08eab7690d2a6ee69"
    assert "secret" not in str(result["data"])


@pytest.mark.parametrize(
    ("error", "key"), [(IntexAuthError("x"), "invalid_auth"), (IntexError("x"), "cannot_connect")]
)
async def test_errors(hass, flow_client, error, key):
    flow_client.login.side_effect = error
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["errors"] == {"base": key}
    flow_client.login.side_effect = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_no_analyzer(hass, flow_client):
    flow_client.devices.return_value = [{"devId": "prise", "productId": "x"}]
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["errors"] == {"base": "no_analyzer"}


async def test_already_configured(hass, flow_client, entry):
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.ABORT


async def test_legacy_account_is_offered(hass, flow_client):
    MockConfigEntry(
        domain="intex_pool",
        data={"email": "famille@example.com", "password": "secret", "country_code": "33"},
    ).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["step_id"] == "legacy"
    assert result["description_placeholders"] == {"email": "famille@example.com"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    flow_client.login.assert_awaited_once_with(
        "famille@example.com", "5ebe2294ecd0e0f08eab7690d2a6ee69", "33"
    )


async def test_options(hass, entry, client):
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"scan_interval": 15, "max_age": 6, "salt_system": True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["max_age"] == 6
