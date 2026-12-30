## Context

Change 3 of 7 in `docs/ROADMAP.md`. Changes 1–2 provide the package skeleton, `const.py` defaults, and the tested `SalicruEquinoxApiClient` with typed errors (`SalicruAuthError`, `SalicruConnectionError`, `SalicruPlantError`). `config_flow.py` is still a placeholder. Home Assistant 2026.10 uses `probatio` for flow schemas and `OptionsFlow.config_entry` instead of passing the entry to the options flow constructor.

## Goals / Non-Goals

**Goals:**

- Single-step user config flow (`email`, `password`, `plant_id`) with a connection test before saving.
- Correct error mapping: `invalid_auth`, `invalid_plant`, `cannot_connect`.
- `unique_id = str(plant_id)` and entry title `plant.name` with fallback `Salicru Equinox {plant_id}`.
- Reauth flow with prefilled email and password update.
- Options flow with `poll_interval` default 300 s, minimum 60 s, field error below minimum.
- English and Spanish translations for all flow steps, fields, errors, and abort reasons.
- A working Home Assistant test harness in the repository.

**Non-Goals:**

- Coordinator setup, refresh loop, options update listener, or unload logic (Change 4).
- Sensors and binary sensor (Changes 5–6).
- Plant discovery or plant-list API calls (no such endpoint; user types the Plant ID).

## Decisions

### D1 — Connection test calls both `get_plant` and `get_real_time`

Create `SalicruEquinoxApiClient(email, password)`, call `get_plant(plant_id)` and `get_real_time(plant_id)` under a timeout, and close the client in `finally`. `get_plant` returns the plant name used for the title; both calls validate that the account can use the plant. Alternative: `get_plant` only. Rejected because the integration needs both endpoints on every refresh.

### D2 — Error mapping from the Change 2 exception contract

- `SalicruAuthError` → `invalid_auth`
- `SalicruPlantError` → `invalid_plant`
- `SalicruConnectionError` → `cannot_connect`

The same mapping is used in the user step and reauth step. Reauth success is only declared after the connection test passes.

### D3 — Plant ID parsing with probatio

Define the user schema with `probatio.Required(CONF_EMAIL): str`, `probatio.Required(CONF_PASSWORD): str`, and `probatio.Required(CONF_PLANT_ID): probatio.All(probatio.Strip, probatio.Coerce(int), probatio.Positive())`. This strips spaces, converts to `int`, and rejects zero or negative values (form-level schema errors). Store the parsed integer in entry data.

### D4 — Entry identity and title

After the connection test: `await self.async_set_unique_id(str(plant_id), raise_on_progress=False)` then `self._abort_if_unique_id_configured()`. Title is `plant["name"]` when it is a non-empty string, otherwise `f"Salicru Equinox {plant_id}"`. Entry data stores `email`, `password`, and `plant_id` (int).

### D5 — Reauth flow

`async_step_reauth(entry_data)` delegates to `async_step_reauth_confirm`. The confirm form has `email` prefilled from the existing entry and an empty required `password`. On submit, validate against the existing `plant_id`. On success, update the entry data with the new email/password via `self.hass.config_entries.async_update_entry(entry, data={...})`, call `self.hass.config_entries.async_schedule_reload(entry.entry_id)`, and abort with `reauth_successful`. Alternative: `async_update_reload_and_abort`; avoided because the future update listener (Change 4) makes the schedule-reload path explicit and warning-free.

### D6 — Options flow with handler-level minimum validation

Register `@staticmethod @callback def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow: return SalicruEquinoxOptionsFlow()`. Inside `SalicruEquinoxOptionsFlow.async_step_init`, read the current `poll_interval` from `self.config_entry.options` (fallback `POLL_INTERVAL`). The probatio schema accepts the field with default 300 and coerces to `int`; the handler checks `int(value) >= MIN_POLL_INTERVAL` and returns the form with `errors[CONF_POLL_INTERVAL] = "invalid_poll_interval"` when below 60. On success, `async_create_entry(title="", data={CONF_POLL_INTERVAL: interval})`.

### D7 — Test harness and compatibility shim

Update `requirements_test.txt` to install `pytest-homeassistant-custom-component==0.13.375`, `habluetooth<10`, and remove the `aiohttp<3.14` pin. Set `asyncio_default_fixture_loop_scope = function` in `pytest.ini`. Add `tests/conftest.py` with a compatibility subclass of `aiohttp.ClientResponse` that supplies a mock `stream_writer` when `aioresponses 0.7.9` omits it under aiohttp 3.14, and patch `aioresponses.core.ClientResponse` before tests import it. HA flow tests use `pytest.mark.usefixtures("enable_custom_integrations")`.

### D8 — Translations

Add `config.step.user`, `config.step.reauth_confirm`, `config.error`, `config.abort.reauth_successful`, `options.step.init`, and `options.error` strings in both `translations/en.json` and `translations/es.json`. Keep `entity` as an empty object for later changes.

## Risks / Trade-offs

- [HA test harness version drifts from CI or local venv] → pin `pytest-homeassistant-custom-component==0.13.375` and `habluetooth<10` in `requirements_test.txt`.
- [Flow tests need custom integration discovery] → mark test modules with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`.
- [Probatio schema errors surface as `InvalidData` instead of form errors] → keep positive-int validation in the schema for user input, and keep options minimum validation in the handler so `< 60` is a field error.
- [Credential leakage in logs or exception text] → never log passwords; error messages come from URL/status only.
- [Reauth reload race in tests] → test awaits `hass.async_block_till_done()` and asserts the config entry data via `hass.config_entries.async_get_entry`.

## Migration Plan

Non-breaking and greenfield. Existing API tests remain and must pass under the new harness. The change is isolated to `const.py`, `config_flow.py`, translations, test configuration, and new flow tests. Rollback is a revert of those files.

## Open Questions

None blocking.
