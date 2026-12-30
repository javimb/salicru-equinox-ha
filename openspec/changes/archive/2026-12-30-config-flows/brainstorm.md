## Context Sources

- `docs/PRD.md` §2 (one entry per plant), §5 (config flow, reauth, options, title/device fallback), §7 (tests with Home Assistant harness), D12 (`poll_interval` 300 s default, 60 s minimum).
- `docs/ROADMAP.md` — Change 3 "Config, reauth & options flows" working items and acceptance criteria.
- `openspec/specs/cloud-api-client/spec.md` — typed exception contract from Change 2: `SalicruAuthError`, `SalicruConnectionError`, `SalicruPlantError`.
- `custom_components/salicru_equinox/api.py` — existing `SalicruEquinoxApiClient.get_plant` / `get_real_time` methods and error classes.
- `openspec/changes/archive/2026-12-30-cloud-api-client/` — previous change style and existing test suite (19 API tests).

## Design Summary

Implement a single-step Home Assistant config flow for Salicru Equinox. The user enters `email`, `password`, and `plant_id` (positive integer; surrounding spaces are stripped). Before saving, the flow creates an API client and runs a connection test (`get_plant` plus `get_real_time`), maps failures to `invalid_auth`, `invalid_plant`, or `cannot_connect`, sets `unique_id = str(plant_id)`, and creates one config entry per plant titled with `plant.name` (fallback `Salicru Equinox {plant_id}`). Reauth asks for the email (prefilled from the entry) and a new password, validates them against the existing plant, then updates the entry and reloads it. The options flow edits `poll_interval` in seconds (default 300, minimum 60) and rejects values below 60 with a field error. English and Spanish translations provide all step labels, field labels, errors, and abort strings.

The test harness is upgraded to `pytest-homeassistant-custom-component==0.13.375` (Home Assistant 2026.10.4) with `habluetooth<10` and a small `aioresponses` compatibility shim so Home Assistant flow tests and the existing API tests run in the same environment.

## Alternatives Considered

### Option A: connection test through `get_plant` + `get_real_time` in the flow (Agreed)

- **Approach**: instantiate `SalicruEquinoxApiClient(email, password)`, call `get_plant(plant_id)` and `get_real_time(plant_id)`, close the client in `finally`, and use the plant response to choose the entry title. Map the existing typed exceptions to flow errors.
- **Pros**: verifies both the login criterion and that the account can see the plant and its real-time endpoint; reuses the tested client; the plant name comes from the same request.
- **Cons**: two API calls during setup; slightly more test mocking.
- **Why not chosen**: chosen — it matches the PRD connection test and provides the real plant name for the title.

### Option B: connection test with `get_plant` only

- **Approach**: call only `get_plant(plant_id)` before saving.
- **Pros**: one call; still validates credentials and plant access.
- **Cons**: does not verify that the real-time endpoint works; a plant could pass setup and then fail on every coordinator refresh.
- **Why not chosen**: rejected because Change 2's login success criterion requires the first API call to return 200 and the integration depends on both endpoints.

### Option C: save the entry without a connection test

- **Approach**: create the config entry immediately and let the coordinator's first refresh validate credentials.
- **Pros**: simplest flow code.
- **Cons**: invalid credentials or an invalid plant ID would be stored as a broken entry; does not meet the ROADMAP "connection test before save" item.
- **Why not chosen**: rejected — the PRD explicitly requires a connection test before saving and error mapping in the flow.

## Agreed Approach

Option A. `config_flow.py` defines `SalicruEquinoxConfigFlow(ConfigFlow, domain=DOMAIN)` with:

- `async_step_user`: probatio schema for `email`, `password`, and stripped/coerced positive `plant_id`; connection test via the API client; error mapping `SalicruAuthError → invalid_auth`, `SalicruPlantError → invalid_plant`, `SalicruConnectionError → cannot_connect`; `unique_id = str(plant_id)`; title `plant.name` or `Salicru Equinox {plant_id}`.
- `async_step_reauth` / `async_step_reauth_confirm`: prefilled email + password, same connection mapping for the entry's plant, update entry data and schedule a reload, abort `reauth_successful`.
- `SalicruEquinoxOptionsFlow` registered via `ConfigFlow.async_get_options_flow`: `poll_interval` default 300, minimum 60, field error `invalid_poll_interval` for values below the minimum.
- Translations in both `en.json` and `es.json`.

## Key Decisions

- Plant ID is stored as an `int` after stripping whitespace and validating it is positive.
- The API client owns and closes its own aiohttp session per flow attempt, keeping the cookie jar isolated from other config entries.
- Reauth validates against the existing plant ID and calls `hass.config_entries.async_update_entry` followed by `async_schedule_reload`, then aborts with `reauth_successful`.
- Options flow validates `poll_interval >= 60` inside the handler so a bad value returns a form field error instead of raising `InvalidData`.
- The test harness includes a scoped `aioresponses` / `aiohttp 3.14` compatibility shim in `tests/conftest.py`; the `aiohttp<3.14` pin is removed.

## Open Questions

None blocking. Exact translation wording and options selector presentation are settled at implementation time.
