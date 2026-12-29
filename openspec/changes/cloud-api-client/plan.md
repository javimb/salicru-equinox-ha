# Cloud API Client Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Build `api.py`, a thin async aiohttp client that logs into the Salicru EQUINOX cloud (NextAuth) and fetches `realTime` and `plant` data.

**Architecture:** One `SalicruEquinoxApiClient` owns an `aiohttp.ClientSession` + `CookieJar`. `_login()` runs CSRF → credentials callback → captures the `raw-token` cookie value. `get_real_time()` / `get_plant()` ensure auth then GET the endpoints with `Authorization: Bearer <raw-token>` and `Platform-Referer: EquinoxWeb`. Failures raise typed exceptions under a `SalicruApiError` base. No secrets are logged.

**Tech Stack:** Python 3.13, aiohttp, pytest + pytest-asyncio + aioresponses.

**Spec:** `openspec/changes/cloud-api-client/specs/cloud-api-client/spec.md`
**Design:** `openspec/changes/cloud-api-client/design.md`

## Global Constraints

- No secrets in logs: never log the password, the `raw-token` value, or full responses.
- `manifest.json` `requirements` stays `[]` (aiohttp ships with Home Assistant); no new runtime dependencies.
- Static `User-Agent` from `const.py` (`USER_AGENT = "SalicruEquinox/1.0.0"`).
- Endpoints from `const.py`: `BASE_URL = "https://equinox.salicru.com"`, `API_URL = "https://api.equinox.salicru.com"`.
- Do not call plant-list endpoints or `POST /plants`.

## Review Focus

- **Token missing from callback**: the credentials callback returns 200 without setting `raw-token` → `SalicruAuthError`, never a silent proceed. (Task 2)
- **Malformed / exp-less JWT**: `_decode_jwt_exp` on a non-JWT or a payload without `exp` → `None`, never raises. (Task 1)
- **401 vs 403/404 on plant endpoints**: a 401 → `SalicruAuthError`; a 403/404 → `SalicruPlantError`. (Task 5)
- **5xx / network failure**: a 500 or a connection error → `SalicruConnectionError`, never `SalicruAuthError`. (Task 5)
- **Header correctness**: `Authorization` is `Bearer <token>` and `Platform-Referer` is exactly `EquinoxWeb` on every API call, not just the first. (Task 3)

---

### Task 1: Test scaffolding, error hierarchy, and JWT `exp` decode

**Files:**
- Create: `pytest.ini`
- Create: `custom_components/salicru_equinox/requirements_test.txt`
- Create: `custom_components/salicru_equinox/api.py`
- Create: `tests/test_api.py`

**Interfaces:**
- Produces:
  - `SalicruApiError(Exception)` — base for all client errors.
  - `SalicruAuthError(SalicruApiError)`, `SalicruConnectionError(SalicruApiError)`, `SalicruPlantError(SalicruApiError)`.
  - `_decode_jwt_exp(token: str) -> float | None` — returns the JWT `exp` claim (seconds since epoch), or `None` when the token cannot be decoded or has no `exp`. No signature verification.

- [x] **Step 1: Write the failing tests**

Create `pytest.ini`:
```ini
[pytest]
asyncio_mode = auto
testpaths = tests
pythonpath = .
```

Create `custom_components/salicru_equinox/requirements_test.txt`:
```
pytest
pytest-asyncio
aioresponses
pytest-aioresponses
aiohttp<3.14
```

Create `tests/test_api.py`:
```python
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
```

- [x] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_api.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'custom_components.salicru_equinox.api'`.

- [x] **Step 3: Implement the error classes and `_decode_jwt_exp` in `api.py`**

Add the module docstring `"""Thin async HTTP client for the Salicru EQUINOX cloud."""`, the four exception classes, and `_decode_jwt_exp`. The helper splits the token on `.`, takes the second segment, adds `=` padding to a multiple of 4, base64url-decodes it as UTF-8 JSON, and returns `payload.get("exp")` as a number (or `None`). Wrap the whole body in `try/except (IndexError, ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError, binascii.Error)` returning `None`. Do not verify the signature.

- [x] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_api.py -v`
Expected: PASS (all four).

- [x] **Step 5: Commit**

```bash
git add pytest.ini custom_components/salicru_equinox/requirements_test.txt custom_components/salicru_equinox/api.py tests/test_api.py
git commit -m "feat(api): add error hierarchy and JWT exp decode"
```

---

### Task 2: Authentication flow (CSRF → credentials callback → `raw-token`)

**Files:**
- Modify: `custom_components/salicru_equinox/api.py`
- Modify: `tests/test_api.py`

**Interfaces:**
- Consumes: `_decode_jwt_exp`, the error classes (Task 1).
- Produces:
  - `SalicruEquinoxApiClient.__init__(self, email: str, password: str, session: aiohttp.ClientSession | None = None)` — stores the credentials; creates its own `ClientSession` with a `CookieJar` when `session` is `None`, and records whether it owns the session.
  - `SalicruEquinoxApiClient._login(self) -> None` — GETs `/api/auth/csrf`, POSTs the credentials callback, then raises `SalicruAuthError` if no `raw-token` cookie is present. Stores the captured token value on the client.
  - `SalicruEquinoxApiClient._token(self) -> str | None` — returns the captured `raw-token` value, or `None`.
  - `SalicruEquinoxApiClient.close(self) -> None` — closes the session if the client owns it.

- [x] **Step 1: Write the failing tests**

Append to `tests/test_api.py` (add imports at the top):
```python
import pytest
from aioresponses import CallbackResult

from custom_components.salicru_equinox.api import SalicruEquinoxApiClient
from custom_components.salicru_equinox.const import BASE_URL

CSRF_URL = f"{BASE_URL}/api/auth/csrf"
LOGIN_URL = f"{BASE_URL}/api/auth/callback/credentials"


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
    assert captured["headers"]["Origin"] == BASE_URL
    assert captured["headers"]["Referer"] == f"{BASE_URL}/login"
```

- [x] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_api.py -v -k "login"`
Expected: FAIL — `SalicruEquinoxApiClient` is not defined.

- [x] **Step 3: Implement `SalicruEquinoxApiClient.__init__`, `_login`, `_token`, `close` in `api.py`**

`__init__` stores `self._email`, `self._password`; when `session` is `None` it creates `aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar())` and sets `self._owns_session = True`, otherwise `False`. `_login` first GETs `{BASE_URL}/api/auth/csrf` and reads `csrfToken` from the JSON body; then POSTs `{BASE_URL}/api/auth/callback/credentials` with form data `{"email": ..., "password": ..., "redirect": "false", "csrfToken": ..., "callbackUrl": f"{BASE_URL}/", "json": "true"}` and headers `Origin: {BASE_URL}` and `Referer: {BASE_URL}/login`. It then reads the `raw-token` cookie from the callback response (`response.cookies.get("raw-token")`; if the test mock does not surface `response.cookies`, parse the `Set-Cookie` header with `http.cookies.SimpleCookie`) and stores its `.value` in `self._token_value`; if absent or empty, raise `SalicruAuthError("No raw-token cookie after login")`. `_token` returns `self._token_value`. `close` closes the session only when `self._owns_session` is true.

- [x] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_api.py -v -k "login"`
Expected: PASS (all three).

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/api.py tests/test_api.py
git commit -m "feat(api): add NextAuth login flow"
```

---

### Task 3: Data fetch methods and authenticated headers

**Files:**
- Modify: `custom_components/salicru_equinox/api.py`
- Modify: `tests/test_api.py`

**Interfaces:**
- Consumes: `_login`, `_token` (Task 2).
- Produces:
  - `SalicruEquinoxApiClient.get_real_time(self, plant_id: int) -> dict[str, Any]`
  - `SalicruEquinoxApiClient.get_plant(self, plant_id: int) -> dict[str, Any]`
  - `SalicruEquinoxApiClient._request(self, method: str, url: str) -> dict[str, Any]` — ensures auth, sends the request with the auth headers, returns the decoded JSON body.

- [x] **Step 1: Write the failing tests**

Append to `tests/test_api.py`:
```python
from custom_components.salicru_equinox.const import API_URL

REAL_TIME_URL = f"{API_URL}/plants/123/realTime"
PLANT_URL = f"{API_URL}/plants/123"

REAL_TIME_PAYLOAD = {"dailyGeneration": 6.4, "timestamp": 1798375990724, "inverterAlarms": []}
PLANT_PAYLOAD = {"name": "Test Plant", "status": "NORMAL"}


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
```

- [x] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_api.py -v -k "real_time or plant"`
Expected: FAIL — `get_real_time` / `get_plant` are not defined.

- [x] **Step 3: Implement `_request`, `get_real_time`, `get_plant` in `api.py`**

`get_real_time(plant_id)` returns `self._request("GET", f"{API_URL}/plants/{plant_id}/realTime")`; `get_plant(plant_id)` returns `self._request("GET", f"{API_URL}/plants/{plant_id}")`. `_request` first calls `_ensure_authenticated()` (add the method in this task as: if `_token()` is falsy, `await self._login()`; Task 4 refines it), then `await self._session.request(method, url, headers={"Authorization": f"Bearer {self._token()}", "Platform-Referer": "EquinoxWeb", "User-Agent": USER_AGENT})`, reads the body, and returns `await response.json()`. Import `USER_AGENT` from `const`.

- [x] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_api.py -v -k "real_time or plant"`
Expected: PASS (both).

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/api.py tests/test_api.py
git commit -m "feat(api): add get_real_time and get_plant with auth headers"
```

---

### Task 4: Session reuse and re-login on expiry

**Files:**
- Modify: `custom_components/salicru_equinox/api.py`
- Modify: `tests/test_api.py`

**Interfaces:**
- Consumes: `_login`, `_token`, `_decode_jwt_exp` (Tasks 1–3).
- Produces:
  - `SalicruEquinoxApiClient._token_exp(self) -> float | None` — `_decode_jwt_exp(self._token())`.
  - `SalicruEquinoxApiClient._ensure_authenticated(self) -> None` — logs in when there is no token or the token is within `RELOGIN_MARGIN_SECONDS` of expiring; otherwise does nothing.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_api.py`:
```python
async def test_session_reused_while_token_valid(aioresponses):
    token = _make_jwt(int(time.time()) + 3600)
    login_count = 0

    def login_cb(url, **kwargs):
        nonlocal login_count
        login_count += 1
        return CallbackResult(status=200, headers={"Set-Cookie": f"raw-token={token}; Path=/"})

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

    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"}, repeat=True)
    aioresponses.post(LOGIN_URL, callback=login_cb, repeat=True)
    aioresponses.get(REAL_TIME_URL, payload=REAL_TIME_PAYLOAD, repeat=True)

    client = SalicruEquinoxApiClient("user@example.com", "secret")
    await client.get_real_time(123)
    await client.get_real_time(123)
    await client.close()

    assert login_count == 2
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_api.py -v -k "session_reused or relogin"`
Expected: FAIL — `test_relogin_when_token_near_expiry` fails (`login_count` is `1`, not `2`): the provisional `_ensure_authenticated` reuses the token regardless of expiry; `test_session_reused_while_token_valid` already passes against it.

- [ ] **Step 3: Implement `_token_exp` and `_ensure_authenticated` in `api.py`**

Add module constant `RELOGIN_MARGIN_SECONDS = 60`. `_ensure_authenticated()`: when `_token()` is `None`, or `_token_exp()` is `None`, or `_token_exp() - time.time() <= RELOGIN_MARGIN_SECONDS`, `await self._login()`; otherwise do nothing. Replace the inline auth check in `_request` with `await self._ensure_authenticated()`. On decode failure (`_token_exp()` returns `None`), fall through to re-login — do not raise.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_api.py -v -k "session_reused or relogin"`
Expected: PASS (both).

- [ ] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/api.py tests/test_api.py
git commit -m "feat(api): reuse session and re-login on token expiry"
```

---

### Task 5: Error mapping and no-secret logging

**Files:**
- Modify: `custom_components/salicru_equinox/api.py`
- Modify: `tests/test_api.py`

**Interfaces:**
- Consumes: `_request`, `_login`, the error classes (Tasks 1–4).
- Produces: the finalized error mapping inside `_request` and `_login`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_api.py` (add `import aiohttp` at the top):
```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_api.py -v -k "raises or no_secrets"`
Expected: FAIL — non-200 responses and network errors currently escape as raw `aiohttp` exceptions, not the typed ones.

- [ ] **Step 3: Implement error mapping in `_request` and `_login` in `api.py`**

In `_request`: wrap the `self._session.request(...)` call in `try/except aiohttp.ClientError` (covers `ClientConnectionError`, `ServerTimeoutError`, etc.) → raise `SalicruConnectionError(str(e)) from e`. On the response, before parsing the body, map the status: `401` → `SalicruAuthError`; `403`/`404` → `SalicruPlantError`; `>= 500` → `SalicruConnectionError`. Each exception message includes the status and URL only — never the body. In `_login`, a non-2xx callback response or a missing cookie raises `SalicruAuthError` with no password or token in the message. Ensure no `_LOGGER` call logs `self._password`, `self._token_value`, or the full response body (log at most the URL and status).

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_api.py -v -k "raises or no_secrets"`
Expected: PASS (all five).

- [ ] **Step 5: Run the full suite**

Run: `pytest tests/ -v`
Expected: PASS (all tests from Tasks 1–5).

- [ ] **Step 6: Commit**

```bash
git add custom_components/salicru_equinox/api.py tests/test_api.py
git commit -m "feat(api): map failures to typed errors and never log secrets"
```
