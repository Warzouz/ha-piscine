"""Client cloud : chiffrement, signature, tri des erreurs."""
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.piscine_intex import api
from custom_components.piscine_intex.api import (
    IntexAuthError,
    IntexClient,
    IntexError,
    IntexSessionExpired,
    body_key,
    classify_error,
    decrypt,
    encrypt,
    new_client_id,
    password_md5,
    sign,
)


def test_encrypt_roundtrip():
    key = body_key("requete-1", "ecode")
    assert len(key) == 16
    assert decrypt(encrypt('{"gid":1}', key), key) == '{"gid":1}'


def test_key_depends_on_request_and_session():
    assert body_key("a", None) != body_key("b", None)
    assert body_key("a", None) != body_key("a", "e")


def test_sign_is_stable_and_ignores_unsigned_keys():
    params = {"a": "x", "v": "1.0", "time": "1", "requestId": "r"}
    assert sign(params) == sign({**params, "sign": "zzz", "autre": "1"})
    assert sign(params) != sign({**params, "v": "2.0"})
    assert len(sign(params)) == 64


def test_password_md5():
    assert password_md5("secret") == "5ebe2294ecd0e0f08eab7690d2a6ee69"
    assert password_md5("5EBE2294ECD0E0F08EAB7690D2A6EE69") == "5ebe2294ecd0e0f08eab7690d2a6ee69"


def test_client_id_length():
    assert len(new_client_id()) == 44


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("USER_PASSWD_WRONG", IntexAuthError),
        ("USER_SESSION_INVALID", IntexSessionExpired),
        ("FREQUENTLY_INVOKE", IntexError),
        ("SOMETHING_ELSE", IntexError),
    ],
)
def test_classify(code, expected):
    assert type(classify_error(code, "")) is expected


def _session(payload, status=200):
    response = MagicMock()
    response.status = status
    response.json = AsyncMock(return_value=payload)
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=response)
    context.__aexit__ = AsyncMock(return_value=False)
    session = MagicMock()
    session.post = MagicMock(return_value=context)
    return session


async def test_devices_plain_response():
    client = IntexClient(_session({"result": [{"devId": "x"}, "bruit"], "success": True}), "c", "sid", "e")
    assert await client.devices(1) == [{"devId": "x"}]


async def test_devices_encrypted_response(monkeypatch):
    monkeypatch.setattr(api.uuid, "uuid4", lambda: "requete-fixe")
    key = body_key("requete-fixe", "e")
    payload = {"result": encrypt('{"success":true,"result":[{"devId":"y"}]}', key)}
    client = IntexClient(_session(payload), "c", "sid", "e")
    assert await client.devices(1) == [{"devId": "y"}]


async def test_undecipherable_response_means_session_expired():
    client = IntexClient(_session({"result": "pas-du-base64-valide!!"}), "c", "sid", "e")
    with pytest.raises(IntexSessionExpired):
        await client.devices(1)


async def test_server_error():
    client = IntexClient(_session({}, status=503), "c", "sid", "e")
    with pytest.raises(IntexError):
        await client.devices(1)


async def test_error_payload():
    payload = {"success": False, "errorCode": "USER_SESSION_INVALID", "errorMsg": "session"}
    client = IntexClient(_session(payload), "c", "sid", "e")
    with pytest.raises(IntexSessionExpired):
        await client.devices(1)


async def test_homes():
    client = IntexClient(_session({"result": [{"groupId": 7, "name": "Maison"}]}), "c", "sid", "e")
    assert await client.homes() == [{"id": 7, "name": "Maison"}]
