"""Outils communs des tests."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.piscine_intex.const import (
    CONF_CLIENT_ID,
    CONF_COUNTRY_CODE,
    CONF_DEVICE_ID,
    CONF_EMAIL,
    CONF_HOME_ID,
    CONF_PASSWORD_MD5,
    CONF_SALT,
    CONF_SESSION,
    DOMAIN,
)

DEVICE_ID = "appareil-de-test"


def make_device(age: timedelta = timedelta(minutes=20), online: bool = True, **dps) -> dict:
    """Appareil tel que le cloud le renvoie, avec une mesure vieille de `age`."""
    stamp = int((datetime.now(timezone.utc) - age).timestamp() * 1000)
    values = {"102": 150, "108": 720, "111": 26, "118": 700, "122": 80, "103": "green"}
    values.update(dps)
    return {
        "devId": DEVICE_ID,
        "name": "Analyseur piscine",
        "productId": "sopmvh5lipslzqn4",
        "cloudOnline": online,
        "dataPointInfo": {
            "dpMaxTime": stamp,
            "dps": values,
            "dpsTime": {key: stamp for key in values},
        },
        "otaInfo": {"otaModuleMap": {"wifi": {"verSw": "3.0.48"}}},
    }


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=DEVICE_ID,
        title="Analyseur piscine",
        data={
            CONF_EMAIL: "famille@example.com",
            CONF_PASSWORD_MD5: "0" * 32,
            CONF_COUNTRY_CODE: "33",
            CONF_CLIENT_ID: "c" * 44,
            CONF_HOME_ID: 1,
            CONF_DEVICE_ID: DEVICE_ID,
            CONF_SESSION: {"sid": "session", "ecode": "code"},
        },
        options={CONF_SALT: True},
    )


@pytest.fixture
def client():
    """Remplace le client cloud par un faux."""
    with patch("custom_components.piscine_intex.IntexClient", autospec=True) as cls:
        instance = cls.return_value
        instance.sid = "session"
        instance.ecode = "code"
        instance.client_id = "c" * 44
        instance.devices = AsyncMock(return_value=[make_device()])
        instance.login = AsyncMock()
        yield instance
