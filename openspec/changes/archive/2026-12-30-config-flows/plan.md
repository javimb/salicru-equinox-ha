# Config, Reauth & Options Flows Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Add the Salicru Equinox user config flow, reauth flow, options flow, translations, and Home Assistant test harness.

**Architecture:** `SalicruEquinoxConfigFlow` validates credentials and plant access with the existing API client before saving an entry. `SalicruEquinoxOptionsFlow` validates `poll_interval >= 60`. Constants live in `const.py`; flow tests use the Home Assistant test harness.

**Tech Stack:** Python 3.14, Home Assistant 2026.10.4 (`probatio` schemas), `pytest-homeassistant-custom-component==0.13.375`, `aioresponses`.

**Spec:** `openspec/changes/config-flows/specs/config-flows/spec.md`
**Design:** `openspec/changes/config-flows/design.md`

## Global Constraints

- Never log the password, `raw-token`, or full API responses.
- Keep `manifest.json` `requirements` as `[]`.
- One config entry per plant; `unique_id = str(plant_id)`.
- Run tests from the worktree with `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest`.
- Flow tests must include `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`.
- Use `probatio` for flow schemas; do not pass `config_entry` to `OptionsFlow.__init__`.

## Review Focus

- **Connection test before save**: invalid credentials/plant/network never create an entry. (Task 2)
- **Error mapping**: `SalicruAuthError → invalid_auth`, `SalicruPlantError → invalid_plant`, `SalicruConnectionError → cannot_connect`. (Task 2)
- **Plant ID**: `" 123 "` becomes `123`; non-positive/non-numeric rejected by schema. (Task 2)
- **Unique ID/duplicate**: `"123"`; second entry aborts `already_configured`. (Task 2)
- **Title fallback**: empty/missing `plant.name` → `Salicru Equinox 123`. (Task 2)
- **Reauth**: email prefilled; success updates data + schedules reload + aborts `reauth_successful`; failure preserves data. (Task 3)
- **Options**: default 300; `< 60` returns field error `invalid_poll_interval`; 60 accepted. (Task 4)
- **Translations**: en + es contain all required strings. (Task 5)

---

### Task 1: Home Assistant test harness upgrade

**Files:**
- Modify: `custom_components/salicru_equinox/requirements_test.txt`
- Modify: `pytest.ini`
- Create: `tests/conftest.py`

**Interfaces:**
- Produces: a test environment where `hass` fixtures from `pytest-homeassistant-custom-component` work and existing `aioresponses` tests still pass.

- [x] **Step 1: Update `requirements_test.txt`**

Contents:
```text
pytest
pytest-asyncio
aioresponses
pytest-aioresponses
pytest-homeassistant-custom-component==0.13.375
habluetooth<10
```
Remove the `aiohttp<3.14` pin.

- [x] **Step 2: Update `pytest.ini`**

Add `asyncio_default_fixture_loop_scope = function` under `[pytest]`. Keep `asyncio_mode = auto`, `testpaths = tests`, `pythonpath = .`.

- [x] **Step 3: Create `tests/conftest.py`**

Add a compatibility shim for `aioresponses 0.7.9` under `aiohttp 3.14`: subclass `aiohttp.ClientResponse` so `__init__(self, method, url, **kwargs)` sets `kwargs.setdefault("stream_writer", Mock())` before calling `super().__init__`, then assign it to `aioresponses.core.ClientResponse` at import time. Include a short docstring explaining why.

- [x] **Step 4: Verify**

No new test: test infrastructure only; run `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` and confirm the existing 19 API tests pass.

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/requirements_test.txt pytest.ini tests/conftest.py
git commit -m "test(harness): add Home Assistant test harness"
```

---

### Task 2: Constants and user config flow with connection test

**Files:**
- Modify: `custom_components/salicru_equinox/const.py`
- Modify: `custom_components/salicru_equinox/config_flow.py`
- Create: `tests/test_config_flow.py`

**Interfaces:**
- Produces in `const.py`: `CONF_EMAIL = "email"`, `CONF_PASSWORD = "password"`, `CONF_PLANT_ID = "plant_id"`, `CONF_POLL_INTERVAL = "poll_interval"`.
- Produces in `config_flow.py`: `CONNECTION_TEST_TIMEOUT = 15`, `SalicruEquinoxConfigFlow(ConfigFlow, domain=DOMAIN)` with `async_step_user` and helper `_async_validate(email, password, plant_id) -> dict` that returns the plant payload after calling both API methods under `asyncio.timeout(CONNECTION_TEST_TIMEOUT)` and closing the client.

- [x] **Step 1: Write failing flow tests**

Create `tests/test_config_flow.py` with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")` and tests covering:
- valid user input creates entry with data `{email, password, plant_id: 123}`, `unique_id == "123"`, title from `plant["name"]`;
- `" 123 "` plant ID is coerced to `123`;
- schema rejects `"abc"`, `"0"`, `"-1"` (`probatio` failure surfaces as `homeassistant.data_entry_flow.InvalidData` from `async_configure`, and no entry is created);
- `SalicruAuthError` → base error `invalid_auth`, no entry;
- `SalicruPlantError` → base error `invalid_plant`, no entry;
- `SalicruConnectionError` → base error `cannot_connect`, no entry;
- connection test exceeding `CONNECTION_TEST_TIMEOUT` → base error `cannot_connect`, no entry, client closed;
- duplicate plant aborts `already_configured`;
- missing/empty `plant["name"]` title falls back to `Salicru Equinox 123`.

Use `hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})` and `async_configure`. Patch `SalicruEquinoxApiClient` in `custom_components.salicru_equinox.config_flow` with a fake whose async `get_plant`/`get_real_time` return payloads or raise the chosen errors, and assert `close()` was awaited.

- [x] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest tests/test_config_flow.py -q`
Expected: FAIL — flow not implemented / integration has no config flow.

- [x] **Step 3: Implement constants and user flow**

Add the four constants to `const.py`. In `config_flow.py`:
- import `probatio`, `ConfigFlow`, `ConfigFlowResult`, error classes, `SalicruEquinoxApiClient`, and constants;
- define `CONNECTION_TEST_TIMEOUT = 15`;
- `async_step_user(self, user_input=None)`: on `None`, show form; on input, strip/coerce via probatio schema `{Required(CONF_EMAIL): str, Required(CONF_PASSWORD): str, Required(CONF_PLANT_ID): All(Strip, Coerce(int), Positive())}`; call `_async_validate`; map `SalicruAuthError` → `invalid_auth`, `SalicruPlantError` → `invalid_plant`, `SalicruConnectionError` and `TimeoutError` → `cannot_connect` on `errors["base"]`; on success set unique ID `str(plant_id)` with `raise_on_progress=False`, call `_abort_if_unique_id_configured()`, compute title `plant_name if isinstance(plant_name, str) and plant_name.strip() else f"Salicru Equinox {plant_id}"`, and return `async_create_entry(title=title, data={CONF_EMAIL: email, CONF_PASSWORD: password, CONF_PLANT_ID: plant_id})`;
- `_async_validate`: create `client = SalicruEquinoxApiClient(email, password)`, in `try` wrap `plant = await client.get_plant(plant_id)` then `await client.get_real_time(plant_id)` in `async with asyncio.timeout(CONNECTION_TEST_TIMEOUT)`, return `plant`, and in `finally` `await client.close()`;
- no logging of passwords.

- [x] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_config_flow.py tests/test_api.py`
Expected: PASS.

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/const.py custom_components/salicru_equinox/config_flow.py tests/test_config_flow.py
git commit -m "feat(config_flow): add user flow with connection test"
```

---

### Task 3: Reauth flow

**Files:**
- Modify: `custom_components/salicru_equinox/config_flow.py`
- Modify: `tests/test_config_flow.py`

**Interfaces:**
- Consumes: `_async_validate`, error mapping from Task 2.
- Produces: `async_step_reauth(entry_data)` and `async_step_reauth_confirm(user_input)`.

- [x] **Step 1: Write failing reauth tests**

Add tests that create an existing config entry with `{email: "user@example.com", password: "old", plant_id: 123}`, start reauth via `hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id}, data=entry.data)`, and assert:
- `reauth_confirm` form schema has default `email == "user@example.com"` and no default password;
- valid email/password calls API with the entry's plant id, updates entry data, aborts `reauth_successful`, and schedules reload (await `hass.async_block_till_done()`);
- API failure re-shows form with mapped error and leaves entry data unchanged.

- [x] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_config_flow.py -k reauth`
Expected: FAIL — reauth steps are not implemented.

- [x] **Step 3: Implement reauth steps**

In `SalicruEquinoxConfigFlow`:
- `async_step_reauth(self, entry_data)` returns `await self.async_step_reauth_confirm()`;
- `async_step_reauth_confirm(self, user_input=None)`: `entry = self._get_reauth_entry()`; on submit, validate with `_async_validate(user_input[CONF_EMAIL], user_input[CONF_PASSWORD], entry.data[CONF_PLANT_ID])`, map the same three errors to `errors["base"]`; on success update entry data with `{**entry.data, CONF_EMAIL: email, CONF_PASSWORD: password}` via `self.hass.config_entries.async_update_entry`, call `self.hass.config_entries.async_schedule_reload(entry.entry_id)`, return `self.async_abort(reason="reauth_successful")`;
- show `reauth_confirm` form with `probatio.Schema({probatio.Required(CONF_EMAIL, default=entry.data.get(CONF_EMAIL, "")): str, probatio.Required(CONF_PASSWORD): str})` and errors. The password field has no default.

- [x] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_config_flow.py tests/test_api.py`
Expected: PASS.

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/config_flow.py tests/test_config_flow.py
git commit -m "feat(config_flow): add reauth flow"
```

---

### Task 4: Options flow for poll interval

**Files:**
- Modify: `custom_components/salicru_equinox/config_flow.py`
- Modify: `tests/test_config_flow.py`

**Interfaces:**
- Produces: `SalicruEquinoxOptionsFlow(OptionsFlow)` with `async_step_init`, and `SalicruEquinoxConfigFlow.async_get_options_flow(config_entry)` staticmethod callback returning `SalicruEquinoxOptionsFlow()`.

- [x] **Step 1: Write failing options tests**

Add tests that create an entry for plant 123 and start the options flow via `hass.config_entries.options.async_init(entry.entry_id)`:
- form `init` has `poll_interval` default `300`;
- submitting `{"poll_interval": 120}` returns create-entry with `{"poll_interval": 120}` and updates `entry.options`;
- submitting `{"poll_interval": 59}` re-shows form with field error `invalid_poll_interval` and leaves options unchanged;
- submitting `{"poll_interval": 60}` succeeds.

- [x] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_config_flow.py -k options`
Expected: FAIL — options flow not implemented.

- [x] **Step 3: Implement options flow**

Add `SalicruEquinoxOptionsFlow(OptionsFlow)`; use `self.config_entry.options.get(CONF_POLL_INTERVAL, POLL_INTERVAL)` as the current default. Schema: `probatio.Schema({probatio.Required(CONF_POLL_INTERVAL, default=current): probatio.Coerce(int)})` (using a selector is optional; the default must be 300 when unset). In the handler, validate the integer is `>= MIN_POLL_INTERVAL`; if not, set `errors[CONF_POLL_INTERVAL] = "invalid_poll_interval"` and re-show the form; otherwise return `self.async_create_entry(title="", data={CONF_POLL_INTERVAL: interval})`. Add `@staticmethod @callback def async_get_options_flow(config_entry) -> OptionsFlow: return SalicruEquinoxOptionsFlow()` to the config flow class. Import `callback` from `homeassistant.core`, `OptionsFlow` from `homeassistant.config_entries`, and `POLL_INTERVAL`, `MIN_POLL_INTERVAL`.

- [x] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q`
Expected: all tests pass.

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/config_flow.py tests/test_config_flow.py
git commit -m "feat(config_flow): add options flow for poll interval"
```

---

### Task 5: English and Spanish flow translations

**Files:**
- Modify: `custom_components/salicru_equinox/translations/en.json`
- Modify: `custom_components/salicru_equinox/translations/es.json`

**Interfaces:**
- Produces translation keys consumed by the flows: `config.step.user`, `config.step.reauth_confirm`, `config.error.{invalid_auth,invalid_plant,cannot_connect}`, `config.abort.reauth_successful`, `options.step.init`, `options.error.invalid_poll_interval`.

- [x] **Step 1: Update both translation files**

Add field labels (`data`) for `email`, `password`, `plant_id`, `poll_interval`; titles; descriptions where useful; error strings for config and options; and abort reason `reauth_successful`. Write natural Spanish in `es.json` (keep the same key structure as `en.json`). Keep `entity` as `{}`.

- [x] **Step 2: Verify JSON and keys**

No new test: translation strings only; run `python3 -m json.tool` on both files and `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q`, then confirm both files share the same key structure.

- [x] **Step 3: Commit**

```bash
git add custom_components/salicru_equinox/translations/en.json custom_components/salicru_equinox/translations/es.json
git commit -m "feat(translations): add config, reauth and options strings"
```
