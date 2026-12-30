import base64
import json
import time

import aiohttp
import pytest
from aioresponses import CallbackResult

from custom_components.salicru_equinox.api import (
    SalicruApiError,
    SalicruAuthError,
    SalicruConnectionError,
    SalicruEquinoxApiClient,
    SalicruPlantError,
    _decode_jwt_exp,
)
from custom_components.salicru_equinox.const import API_URL, BASE_URL

CSRF_URL = f"{BASE_URL}/api/auth/csrf"
LOGIN_URL = f"{BASE_URL}/api/auth/callback/credentials"

REAL_TIME_URL = f"{API_URL}/plants/123/realTime"
PLANT_URL = f"{API_URL}/plants/123"

REAL_TIME_PAYLOAD = {"dailyGeneration": 6.4, "timestamp": 1798375990724, "inverterAlarms": []}
PLANT_PAYLOAD = {"name": "Test Plant", "status": "NORMAL"}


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


def _login_responses(aioresponses, token="test-token"):
    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"})
    headers = {"Set-Cookie": f"raw-token={token}; Path=/"} if token else {}
    aioresponses.post(LOGIN_URL, status=200, headers=headers)


async def test_login_captures_raw_token(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    await client._login()
    assert client._token() == "tok-123"
    await client.close()


async def test_login_without_token_raises(aioresponses):
    _login_responses(aioresponses, token=None)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruAuthError):
        await client._login()
    await client.close()


async def test_login_posts_form_fields(aioresponses):
    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"})
    captured = {}

    def cb(url, **kwargs):
        captured["data"] = kwargs.get("data")
        captured["headers"] = kwargs.get("headers", {})
        return CallbackResult(status=200, headers={"Set-Cookie": "raw-token=tok; Path=/"})

    aioresponses.post(LOGIN_URL, callback=cb)

    client = SalicruEquinoxApiClient("user@example.com", "secret")
    await client._login()
    await client.close()

    data = captured["data"]
    assert data["email"] == "user@example.com"
    assert data["password"] == "secret"
    assert data["csrfToken"] == "csrf-abc"
    assert data["redirect"] == "false"
    assert data["json"] == "true"
    assert data["callbackUrl"] == f"{BASE_URL}/"
    assert captured["headers"]["Origin"] == BASE_URL
    assert captured["headers"]["Referer"] == f"{BASE_URL}/login"


async def test_login_network_error_raises_connection_error(aioresponses):
    aioresponses.get(CSRF_URL, exception=aiohttp.ClientConnectionError("boom"))
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruConnectionError):
        await client._login()
    await client.close()


async def test_login_5xx_raises_connection_error(aioresponses):
    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"})
    aioresponses.post(LOGIN_URL, status=500)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruConnectionError):
        await client._login()
    await client.close()


async def test_get_real_time_returns_json_and_headers(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    captured = {}

    def capture(url, **kwargs):
        captured["headers"] = kwargs.get("headers", {})
        return CallbackResult(status=200, payload=REAL_TIME_PAYLOAD)

    aioresponses.get(REAL_TIME_URL, callback=capture)

    client = SalicruEquinoxApiClient("user@example.com", "secret")
    data = await client.get_real_time(123)
    await client.close()

    assert data == REAL_TIME_PAYLOAD
    assert captured["headers"]["Authorization"] == "Bearer tok-123"
    assert captured["headers"]["Platform-Referer"] == "EquinoxWeb"


async def test_get_plant_returns_json_and_headers(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    captured = {}

    def capture(url, **kwargs):
        captured["headers"] = kwargs.get("headers", {})
        return CallbackResult(status=200, payload=PLANT_PAYLOAD)

    aioresponses.get(PLANT_URL, callback=capture)

    client = SalicruEquinoxApiClient("user@example.com", "secret")
    data = await client.get_plant(123)
    await client.close()

    assert data == PLANT_PAYLOAD
    assert captured["headers"]["Authorization"] == "Bearer tok-123"
    assert captured["headers"]["Platform-Referer"] == "EquinoxWeb"


async def test_session_reused_while_token_valid(aioresponses):
    token = _make_jwt(int(time.time()) + 3600)
    login_count = 0

    def login_cb(url, **kwargs):
        nonlocal login_count
        login_count += 1
        return CallbackResult(status=200, headers={"Set-Cookie": f"raw-token={token}; Path=/"})

    # Repeat each mock so the second get_real_time call can match it again.
    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"}, repeat=True)
    aioresponses.post(LOGIN_URL, callback=login_cb, repeat=True)
    aioresponses.get(REAL_TIME_URL, payload=REAL_TIME_PAYLOAD, repeat=True)

    client = SalicruEquinoxApiClient("user@example.com", "secret")
    await client.get_real_time(123)
    await client.get_real_time(123)
    await client.close()

    assert login_count == 1


async def test_relogin_when_token_near_expiry(aioresponses):
    token = _make_jwt(int(time.time()) + 30)  # within the 60 s margin
    login_count = 0

    def login_cb(url, **kwargs):
        nonlocal login_count
        login_count += 1
        return CallbackResult(status=200, headers={"Set-Cookie": f"raw-token={token}; Path=/"})

    # Repeat each mock so the second get_real_time call can match it again.
    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"}, repeat=True)
    aioresponses.post(LOGIN_URL, callback=login_cb, repeat=True)
    aioresponses.get(REAL_TIME_URL, payload=REAL_TIME_PAYLOAD, repeat=True)

    client = SalicruEquinoxApiClient("user@example.com", "secret")
    await client.get_real_time(123)
    await client.get_real_time(123)
    await client.close()

    assert login_count == 2


async def test_reauthenticate_forces_new_login(aioresponses):
    token1 = _make_jwt(int(time.time()) + 3600)
    token2 = _make_jwt(int(time.time()) + 7200)
    tokens = [token1, token2]
    counts = {"csrf": 0, "login": 0}

    def csrf_cb(url, **kwargs):
        counts["csrf"] += 1
        return CallbackResult(status=200, payload={"csrfToken": "csrf-abc"})

    def login_cb(url, **kwargs):
        token = tokens[counts["login"]]
        counts["login"] += 1
        return CallbackResult(status=200, headers={"Set-Cookie": f"raw-token={token}; Path=/"})

    aioresponses.get(CSRF_URL, callback=csrf_cb, repeat=True)
    aioresponses.post(LOGIN_URL, callback=login_cb, repeat=True)

    client = SalicruEquinoxApiClient("user@example.com", "secret")
    await client._login()
    assert client._token() == token1
    assert counts == {"csrf": 1, "login": 1}

    await client.reauthenticate()
    await client.close()

    assert counts == {"csrf": 2, "login": 2}
    assert client._token() == token2


async def test_reauthenticate_without_token_raises_auth_error(aioresponses):
    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"})
    aioresponses.post(LOGIN_URL, status=200)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruAuthError):
        await client.reauthenticate()
    await client.close()


async def test_reauthenticate_network_error_raises_connection_error(aioresponses):
    aioresponses.get(CSRF_URL, exception=aiohttp.ClientConnectionError("boom"))
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruConnectionError):
        await client.reauthenticate()
    await client.close()


async def test_reauthenticate_5xx_raises_connection_error(aioresponses):
    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"})
    aioresponses.post(LOGIN_URL, status=500)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruConnectionError):
        await client.reauthenticate()
    await client.close()


async def test_401_raises_auth_error(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    aioresponses.get(REAL_TIME_URL, status=401)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruAuthError):
        await client.get_real_time(123)
    await client.close()


async def test_403_raises_plant_error(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    aioresponses.get(PLANT_URL, status=403)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruPlantError):
        await client.get_plant(123)
    await client.close()


async def test_404_raises_plant_error(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    aioresponses.get(PLANT_URL, status=404)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruPlantError):
        await client.get_plant(123)
    await client.close()


async def test_500_raises_connection_error(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    aioresponses.get(REAL_TIME_URL, status=500)
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruConnectionError):
        await client.get_real_time(123)
    await client.close()


async def test_network_error_raises_connection_error(aioresponses):
    _login_responses(aioresponses, token="tok-123")
    aioresponses.get(REAL_TIME_URL, exception=aiohttp.ClientConnectionError("boom"))
    client = SalicruEquinoxApiClient("user@example.com", "secret")
    with pytest.raises(SalicruConnectionError):
        await client.get_real_time(123)
    await client.close()


async def test_no_secrets_in_logs_or_errors(aioresponses, caplog):
    token = "super-secret-token-value"
    _login_responses(aioresponses, token=token)
    aioresponses.get(REAL_TIME_URL, status=500)

    client = SalicruEquinoxApiClient("user@example.com", "super-secret-pw")
    with caplog.at_level("DEBUG"):
        with pytest.raises(SalicruConnectionError) as excinfo:
            await client.get_real_time(123)
    await client.close()

    text = caplog.text + str(excinfo.value)
    assert "super-secret-pw" not in text
    assert token not in text
