"""Constantes de l'intégration Piscine Intex."""
from __future__ import annotations

from typing import Final

DOMAIN: Final = "piscine_intex"
MANUFACTURER: Final = "Intex"
MODEL: Final = "WA510 Water Analyzer"

# Identifiant produit Tuya de l'analyseur WA510 (vu sur l'appareil de Warzouz).
WA510_PRODUCT_IDS: Final = frozenset({"sopmvh5lipslzqn4"})

# Entrée de configuration
CONF_EMAIL: Final = "email"
CONF_PASSWORD_MD5: Final = "password_md5"
CONF_COUNTRY_CODE: Final = "country_code"
CONF_CLIENT_ID: Final = "client_device_id"
CONF_HOME_ID: Final = "home_id"
CONF_DEVICE_ID: Final = "device_id"
CONF_SESSION: Final = "session"

# Options
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_MAX_AGE: Final = "max_age"

DEFAULT_SCAN_INTERVAL: Final = 10  # minutes
MIN_SCAN_INTERVAL: Final = 5
MAX_SCAN_INTERVAL: Final = 120
# L'analyseur mesure environ toutes les heures. Au-delà de ce délai sans
# nouvelle mesure, les valeurs sont jugées périmées et deviennent indisponibles.
DEFAULT_MAX_AGE: Final = 4  # heures
MIN_MAX_AGE: Final = 1
MAX_MAX_AGE: Final = 72

# Domaine de l'ancienne intégration, pour reprendre ses identifiants.
LEGACY_DOMAIN: Final = "intex_pool"

CONF_WEATHER: Final = "weather_entity"
CONF_SALT: Final = "salt_system"
FORECAST_INTERVAL_MIN: Final = 60
