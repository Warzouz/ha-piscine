"""Client asynchrone de l'API mobile Intex Link (plateforme Tuya, Europe).

L'analyseur WA510 fonctionne sur pile : il se réveille pour mesurer, envoie ses
valeurs au cloud Tuya puis se rendort. Le cloud est donc la seule source qui
répond à toute heure. Ce client reproduit les appels de l'application
Intex Link (signature HMAC-SHA256, chiffrement AES-GCM des corps de requête).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import time
import uuid
from typing import Any

import aiohttp
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_LOGGER = logging.getLogger(__name__)

BASE_URL = "https://a1.tuyaeu.com/api.json"

# Constantes de l'application Intex Link (identiques pour tous les utilisateurs).
_PACKAGE = "com.intex.spa"
APP_KEY = "mtsv5smaw8gyhws3a5w7"
_CH_KEY = "eefe5a0d"
_CERT = (
    "63:D6:FF:87:5B:5D:20:A3:42:DD:15:A9:19:C1:5A:08:58:5A:16:A7:"
    "9A:52:7B:F5:ED:81:72:EB:5B:EC:F1:B4"
)
_SECRET = (
    f"{_PACKAGE}_{_CERT}_kpuu8s8f43sfsrguehvsyqradgegecef"
    "_c49n45ude4scf3jasrnuc8dpsyd3tftm"
)
_TTID = f"sdk_international@{APP_KEY}"
_APP_VERSION = "1.1.11"

_SIGNED_KEYS = frozenset({
    "a", "v", "lat", "lon", "lang", "deviceId", "appVersion", "ttid", "h5",
    "h5Token", "os", "clientId", "postData", "time", "requestId", "et",
    "n4h5", "sid", "chKey", "sp",
})

_TIMEOUT = aiohttp.ClientTimeout(total=30)


class IntexError(Exception):
    """Erreur passagère : réseau, serveur, limite de débit."""


class IntexAuthError(IntexError):
    """Identifiants refusés."""


class IntexSessionExpired(IntexError):
    """Session expirée : une nouvelle connexion suffit."""


def password_md5(password: str) -> str:
    """Empreinte MD5 attendue par la connexion (on ne garde jamais le mot de passe)."""
    clean = password.strip()
    if re.fullmatch(r"[0-9a-fA-F]{32}", clean):
        return clean.lower()
    return hashlib.md5(password.encode()).hexdigest()  # noqa: S324 (imposé par l'API)


def new_client_id() -> str:
    """Identifiant de « téléphone » propre à cette installation."""
    return (uuid.uuid4().hex + uuid.uuid4().hex)[:44]


def _md5_swapped(text: str) -> str:
    digest = hashlib.md5(text.encode()).hexdigest()  # noqa: S324
    return digest[8:16] + digest[0:8] + digest[24:32] + digest[16:24]


def sign(params: dict[str, str]) -> str:
    """Signature HMAC-SHA256 des paramètres, comme l'application."""
    parts = []
    for key in sorted(params):
        value = params[key]
        if key not in _SIGNED_KEYS or not value:
            continue
        if key == "postData":
            value = _md5_swapped(value)
        parts.append(f"{key}={value}")
    return hmac.new(_SECRET.encode(), "||".join(parts).encode(), hashlib.sha256).hexdigest()


def body_key(request_id: str, ecode: str | None) -> bytes:
    """Clé AES-128 propre à une requête."""
    message = _SECRET + (f"_{ecode}" if ecode else "")
    return hmac.new(request_id.encode(), message.encode(), hashlib.sha256).hexdigest()[:16].encode()


def encrypt(plaintext: str, key: bytes) -> str:
    nonce = os.urandom(12)
    return base64.b64encode(nonce + AESGCM(key).encrypt(nonce, plaintext.encode(), None)).decode()


def decrypt(payload: str, key: bytes) -> str:
    blob = base64.b64decode(payload)
    return AESGCM(key).decrypt(blob[:12], blob[12:], None).decode()


_TRANSIENT_MARKERS = ("FREQUENT", "FREQUENCY", "LIMIT", "BUSY", "TIMEOUT", "SYSTEM")
_SESSION_MARKERS = ("SESSION", "SID", "TOKEN_INVALID", "LOGIN_EXPIRED", "USER_SESSION")
_AUTH_MARKERS = ("PASSWD", "PASSWORD", "ACCOUNT", "USER_NOT", "USERNAME", "NOT_EXIST")


def classify_error(code: str, message: str) -> IntexError:
    """Range une erreur du serveur dans la bonne catégorie."""
    text = f"{code} {message}".upper()
    if any(marker in text for marker in _TRANSIENT_MARKERS):
        return IntexError(message or code)
    if any(marker in text for marker in _SESSION_MARKERS):
        return IntexSessionExpired(message or code)
    if any(marker in text for marker in _AUTH_MARKERS):
        return IntexAuthError(message or code)
    return IntexError(message or code)


class IntexClient:
    """Accès au compte Intex Link."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        client_id: str,
        sid: str = "",
        ecode: str = "",
    ) -> None:
        self._http = session
        self.client_id = client_id
        self.sid = sid
        self.ecode = ecode

    async def _call(self, action: str, version: str, post: dict[str, Any] | None = None) -> Any:
        request_id = str(uuid.uuid4())
        params: dict[str, str] = {
            "a": action,
            "v": version,
            "appVersion": _APP_VERSION,
            "os": "Android",
            "lang": "fr_FR",
            "clientId": APP_KEY,
            "ttid": _TTID,
            "deviceId": self.client_id,
            "chKey": _CH_KEY,
            "et": "3",
            "time": str(int(time.time())),
            "requestId": request_id,
        }
        if self.sid:
            params["sid"] = self.sid
        key = body_key(request_id, self.ecode if self.sid else None)
        if post is not None:
            params["postData"] = encrypt(json.dumps(post, separators=(",", ":")), key)
        params["sign"] = sign(params)

        try:
            async with self._http.post(BASE_URL, data=params, timeout=_TIMEOUT) as resp:
                if resp.status >= 500:
                    raise IntexError(f"HTTP {resp.status}")
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise IntexError(f"réseau : {err}") from err
        except ValueError as err:
            raise IntexError("réponse illisible") from err

        if not isinstance(body, dict):
            raise IntexError("réponse inattendue")
        result = body.get("result")
        if isinstance(result, str):
            try:
                result = json.loads(decrypt(result, key))
            except Exception as err:  # noqa: BLE001 - clé fausse = session morte
                raise IntexSessionExpired("déchiffrement impossible") from err
        if body.get("success") is False and not isinstance(result, dict):
            raise classify_error(str(body.get("errorCode") or ""), str(body.get("errorMsg") or ""))
        if isinstance(result, dict):
            if result.get("success") is False:
                raise classify_error(
                    str(result.get("errorCode") or ""), str(result.get("errorMsg") or "")
                )
            if "result" in result:
                return result["result"]
        return result

    async def login(self, email: str, pwd_md5: str, country_code: str) -> None:
        """Connexion en deux temps : jeton et clé RSA, puis envoi du MD5 chiffré."""
        self.sid = ""
        self.ecode = ""
        token = await self._call(
            "smartlife.m.user.username.token.get",
            "2.0",
            {"countryCode": country_code, "isUid": False, "username": email},
        )
        try:
            public_key = rsa.RSAPublicNumbers(
                int(token["exponent"]), int(token["publicKey"])
            ).public_key()
        except (KeyError, TypeError, ValueError) as err:
            raise IntexError("jeton de connexion invalide") from err
        encrypted = public_key.encrypt(pwd_md5.encode(), padding.PKCS1v15()).hex()
        result = await self._call(
            "smartlife.m.user.email.password.login",
            "3.0",
            {
                "countryCode": country_code,
                "email": email,
                "ifencrypt": 1,
                "options": '{"group": 1,"mfaCode": ""}',
                "passwd": encrypted,
                "token": token["token"],
            },
        )
        if not isinstance(result, dict) or "sid" not in result:
            raise IntexAuthError("connexion refusée")
        self.sid = result["sid"]
        self.ecode = result.get("ecode", "")

    async def homes(self) -> list[dict[str, Any]]:
        rows = await self._call("tuya.m.location.list", "1.0")
        return [
            {"id": row["groupId"], "name": row.get("name", "")}
            for row in rows or []
            if isinstance(row, dict) and "groupId" in row
        ]

    async def devices(self, home_id: int) -> list[dict[str, Any]]:
        rows = await self._call("m.life.my.group.device.list", "2.2", {"gid": home_id})
        if not self.sid:
            raise IntexSessionExpired("pas de session")
        return [row for row in rows or [] if isinstance(row, dict)]
