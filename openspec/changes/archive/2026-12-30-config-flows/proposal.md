## Why

Home Assistant users cannot yet add a Salicru EQUINOX plant through the UI: `config_flow.py` is only a placeholder. The cloud API client from Change 2 can authenticate and fetch data, but without a config entry there is nothing to store the credentials and plant ID. This change adds the user config flow with a connection test, the reauth flow for expired credentials, and the options flow for the polling interval, and upgrades the test harness so Home Assistant flow behavior is covered by automated tests.

## What Changes

**Config flow**

- From: `config_flow.py` placeholder docstring only; no UI setup path.
- To: single-step user flow with `email`, `password`, and `plant_id` (positive integer, spaces stripped), connection test via `get_plant` + `get_real_time`, error mapping (`invalid_auth`, `invalid_plant`, `cannot_connect`), `unique_id = str(plant_id)`, and title `plant.name` (fallback `Salicru Equinox {plant_id}`).
- Reason: one config entry per plant, validated before saving, with stable identity.
- Impact: non-breaking; new UI flow.

**Reauth flow**

- From: no recovery path when credentials fail.
- To: `reauth_confirm` step with prefilled email and new password; validates against the existing plant, updates entry data, schedules reload, aborts `reauth_successful`.
- Reason: credentials can change and the coordinator will raise `ConfigEntryAuthFailed` in Change 4.
- Impact: non-breaking.

**Options flow**

- From: no way to change polling interval.
- To: `init` step with `poll_interval` default 300 s, minimum 60 s, field error `invalid_poll_interval` below the minimum.
- Reason: user control over cloud polling cadence within the polite-client limit.
- Impact: non-breaking.

**Translations**

- From: minimal step titles only.
- To: complete English and Spanish labels, errors, and abort strings for config, reauth, and options flows.
- Impact: non-breaking.

**Test harness**

- From: minimal pytest configuration incompatible with Home Assistant flow tests and pinned to `aiohttp<3.14`.
- To: `pytest-homeassistant-custom-component==0.13.375`, `habluetooth<10`, explicit asyncio fixture loop scope, and a scoped `aioresponses` compatibility shim.
- Reason: needed to test Home Assistant config flows and keep existing API tests green.
- Impact: test dependencies only; runtime `manifest.json` requirements stay `[]`.

## Capabilities

### New Capabilities

- `config-flows`: the Home Assistant config, reauth, and options flows for Salicru Equinox, including connection validation, error mapping, unique IDs, entry titles, and options validation.

### Modified Capabilities

None. The existing `cloud-api-client` and `integration-packaging` requirements are unchanged; this change consumes them.

## Impact

- **Modified**: `custom_components/salicru_equinox/const.py`, `config_flow.py`, `translations/en.json`, `translations/es.json`, `requirements_test.txt`, `pytest.ini`.
- **New**: `tests/conftest.py`, `tests/test_config_flow.py`.
- **Dependencies**: test-only additions listed above; runtime requirements unchanged.
- **Constraints**: no secret logging, read-only API usage, one entry per plant.
