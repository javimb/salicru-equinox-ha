"""Constants for the Salicru Equinox integration."""

from datetime import timedelta

DOMAIN = "salicru_equinox"

CONF_EMAIL = "email"
CONF_PASSWORD = "password"
CONF_PLANT_ID = "plant_id"
CONF_POLL_INTERVAL = "poll_interval"

# EQUINOX cloud platform endpoints (PRD §4 / D2).
BASE_URL = "https://equinox.salicru.com"
API_URL = "https://api.equinox.salicru.com"

# Polling defaults, seconds (D12).
POLL_INTERVAL = 300
MIN_POLL_INTERVAL = 60

# A sample older than this is considered stale (D6).
STALE_THRESHOLD = timedelta(hours=2)

# Static User-Agent naming the integration (no secrets).
USER_AGENT = "SalicruEquinox/1.0.0"
