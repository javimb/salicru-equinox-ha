import base64
import json
import time

from custom_components.salicru_equinox.api import (
    SalicruApiError,
    SalicruAuthError,
    SalicruConnectionError,
    SalicruPlantError,
    _decode_jwt_exp,
)


def _make_jwt(exp):
    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    header = b64(b'{"alg":"RS256","typ":"JWT"}')
    payload = b64(json.dumps({"exp": exp}).encode())
    return f"{header}.{payload}.signature"


def test_error_hierarchy():
    assert issubclass(SalicruAuthError, SalicruApiError)
    assert issubclass(SalicruConnectionError, SalicruApiError)
    assert issubclass(SalicruPlantError, SalicruApiError)


def test_decode_jwt_exp_returns_exp():
    exp = int(time.time()) + 3600
    assert _decode_jwt_exp(_make_jwt(exp)) == float(exp)


def test_decode_jwt_exp_missing_claim_returns_none():
    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    token = f"{b64(b'{}')}.{b64(b'{}')}.sig"
    assert _decode_jwt_exp(token) is None


def test_decode_jwt_exp_garbage_returns_none():
    assert _decode_jwt_exp("not-a-jwt") is None
