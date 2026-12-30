## Why

Home Assistant cannot read a Salicru EQUINOX2 inverter today: there is no native integration, and the community add-on needs MQTT and lacks Energy-dashboard sensors. The new integration reads the inverter from the Salicru EQUINOX cloud. This change builds the cloud API client — the authentication and data-fetch layer — that every later change (config flow, coordinator, sensors) depends on.

## What Changes

**API client module**

- From: `custom_components/salicru_equinox/api.py` is a placeholder stub (a docstring only).
- To: a thin async aiohttp client that authenticates with NextAuth and exposes `get_real_time(plant_id)` and `get_plant(plant_id)`.
- Reason: the integration needs authenticated access to the two read endpoints before the coordinator and sensors can exist.
- Impact: non-breaking; greenfield module.

**Authentication**

- From: no way to obtain or reuse a cloud session.
- To: CSRF → credentials callback → `raw-token` JWT capture, with proactive re-login when the token expires.
- Reason: every API call needs `Authorization: Bearer <raw-token>` and `Platform-Referer: EquinoxWeb`.
- Impact: non-breaking.

**Error contract**

- From: no error model.
- To: typed exceptions (`SalicruAuthError`, `SalicruConnectionError`, `SalicruPlantError`) so later changes map them to `invalid_auth` / `cannot_connect` / `invalid_plant`.
- Impact: non-breaking.

**Tests**

- From: no test suite for the client.
- To: sanitised fixtures for both endpoints plus a mocked HTTP client, covering auth, token capture, re-login, and error surfacing.
- Impact: non-breaking.

## Capabilities

### New Capabilities

- `cloud-api-client`: authenticated read access to the Salicru EQUINOX cloud — NextAuth login, `realTime` and `plant` endpoints, session reuse with re-login on expiry, no secret logging, and typed errors.

### Modified Capabilities

None. `openspec/specs/` only contains `integration-packaging` (Change 1); this change introduces a new capability rather than changing an existing one.

## Impact

- **New files**: `api.py` (filled in), `tests/` fixtures and client tests.
- **Dependencies**: none new — aiohttp ships with Home Assistant, so `manifest.json` `requirements` stays `[]`.
- **Affected modules**: `const.py` is consumed (endpoints, `USER_AGENT`); it is not modified.
- **Constraints**: no secret logging; static User-Agent; do not call plant-list endpoints or `POST /plants`.
