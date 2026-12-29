"""Thin async HTTP client for the Salicru EQUINOX cloud."""

import base64
import binascii
import json


class SalicruApiError(Exception):
    """Base class for all client errors."""


class SalicruAuthError(SalicruApiError):
    """Authentication or authorization failed."""


class SalicruConnectionError(SalicruApiError):
    """Network or transport failure."""


class SalicruPlantError(SalicruApiError):
    """Plant-related error from the cloud API."""


def _decode_jwt_exp(token: str) -> float | None:
    """Return the JWT ``exp`` claim (seconds since epoch), or ``None``.

    No signature verification is performed.
    """
    try:
        payload_b64 = token.split(".")[1]
        padding = "=" * (-len(payload_b64) % 4)
        payload = base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8")
        data = json.loads(payload)
        exp = data.get("exp")
        return float(exp) if exp is not None else None
    except (
        IndexError,
        ValueError,
        TypeError,
        UnicodeDecodeError,
        json.JSONDecodeError,
        binascii.Error,
    ):
        return None
