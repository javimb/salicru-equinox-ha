"""Thin async HTTP client for the Salicru EQUINOX cloud."""

import base64
import binascii
import http.cookies
import json
import time
from typing import Any

import aiohttp

from custom_components.salicru_equinox.const import API_URL, BASE_URL, USER_AGENT

# Re-login this many seconds before a token expires, to avoid racing expiry.
RELOGIN_MARGIN_SECONDS = 60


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
        OverflowError,
    ):
        return None


def _raw_token_cookie_value(response: aiohttp.ClientResponse) -> str | None:
    """Return the ``raw-token`` cookie value from a response, or ``None``."""
    cookie = response.cookies.get("raw-token")
    if cookie is None:
        # aioresponses mock responses don't populate ``response.cookies``, so
        # fall back to parsing the ``Set-Cookie`` header directly.
        set_cookie = response.headers.get("Set-Cookie")
        if set_cookie:
            jar = http.cookies.SimpleCookie()
            jar.load(set_cookie)
            cookie = jar.get("raw-token")
    return cookie.value if cookie is not None else None


class SalicruEquinoxApiClient:
    """Async client for the Salicru EQUINOX cloud API."""

    def __init__(
        self,
        email: str,
        password: str,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        self._email = email
        self._password = password
        self._token_value: str | None = None
        if session is None:
            self._session = aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar())
            self._owns_session = True
        else:
            self._session = session
            self._owns_session = False

    async def _login(self) -> None:
        try:
            async with self._session.get(
                f"{BASE_URL}/api/auth/csrf",
                headers={"User-Agent": USER_AGENT},
            ) as response:
                csrf_token = (await response.json()).get("csrfToken")
        except aiohttp.ClientError as e:
            raise SalicruConnectionError(str(e)) from e

        if csrf_token is None:
            raise SalicruAuthError("No csrfToken in CSRF response")

        form = {
            "email": self._email,
            "password": self._password,
            "redirect": "false",
            "csrfToken": csrf_token,
            "callbackUrl": f"{BASE_URL}/",
            "json": "true",
        }
        headers = {
            "Origin": BASE_URL,
            "Referer": f"{BASE_URL}/login",
            "User-Agent": USER_AGENT,
        }
        login_url = f"{BASE_URL}/api/auth/callback/credentials"
        try:
            async with self._session.post(
                login_url,
                data=form,
                headers=headers,
            ) as response:
                if response.status >= 500:
                    raise SalicruConnectionError(
                        f"HTTP {response.status} for {login_url}"
                    )
                if not 200 <= response.status < 300:
                    raise SalicruAuthError(f"HTTP {response.status} for {login_url}")
                token = _raw_token_cookie_value(response)
        except aiohttp.ClientError as e:
            raise SalicruConnectionError(str(e)) from e

        if not token:
            raise SalicruAuthError("No raw-token cookie after login")
        self._token_value = token

    async def reauthenticate(self) -> None:
        """Force a fresh login, replacing any current token."""
        await self._login()

    def _token(self) -> str | None:
        return self._token_value

    def _token_exp(self) -> float | None:
        return _decode_jwt_exp(self._token())

    async def _ensure_authenticated(self) -> None:
        token = self._token()
        if token is None:
            await self._login()
            return
        exp = self._token_exp()
        if exp is None or exp - time.time() <= RELOGIN_MARGIN_SECONDS:
            await self._login()

    async def _request(self, method: str, url: str) -> dict[str, Any]:
        await self._ensure_authenticated()
        headers = {
            "Authorization": f"Bearer {self._token()}",
            "Platform-Referer": "EquinoxWeb",
            "User-Agent": USER_AGENT,
        }
        try:
            async with self._session.request(method, url, headers=headers) as response:
                if response.status == 401:
                    raise SalicruAuthError(f"HTTP {response.status} for {url}")
                if response.status in (403, 404):
                    raise SalicruPlantError(f"HTTP {response.status} for {url}")
                if response.status >= 500:
                    raise SalicruConnectionError(f"HTTP {response.status} for {url}")
                return await response.json()
        except aiohttp.ClientError as e:
            raise SalicruConnectionError(str(e)) from e

    async def get_real_time(self, plant_id: int) -> dict[str, Any]:
        return await self._request("GET", f"{API_URL}/plants/{plant_id}/realTime")

    async def get_plant(self, plant_id: int) -> dict[str, Any]:
        return await self._request("GET", f"{API_URL}/plants/{plant_id}")

    async def close(self) -> None:
        if self._owns_session:
            await self._session.close()
