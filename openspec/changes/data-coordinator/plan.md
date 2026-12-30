# Data Coordinator Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Add the coordinator refresh loop, defensively parsed snapshot model with staleness helper, 401 re-login escalation, and config entry setup/unload with options-driven polling.

**Architecture:** `SalicruEquinoxData` (in `coordinator.py`) normalizes `realTime` and `plant` payloads into immutable typed fields and exposes `is_stale(now)`. `SalicruEquinoxCoordinator` performs all-or-nothing two-GET refreshes with one forced re-login retry on 401. `__init__.py` wires setup, unload, and an options update listener; placeholder `sensor.py`/`binary_sensor.py` expose minimal setup hooks for forwarding.

**Tech Stack:** Python 3.14, Home Assistant 2026.10.4 (`DataUpdateCoordinator`, `ConfigEntryAuthFailed`, `UpdateFailed`), `pytest-homeassistant-custom-component==0.13.375`, `aioresponses`.

**Spec:** `openspec/changes/data-coordinator/specs/data-coordinator/spec.md`
**Design:** `openspec/changes/data-coordinator/design.md`

## Global Constraints

- Never log the password, `raw-token`, or full API responses.
- Keep `manifest.json` `requirements` as `[]`.
- Read-only: no writes or plant-list endpoints.
- Expose API fields as-is; never derive one field from another.
- Run tests from the worktree with `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest`.
- Home Assistant tests must include `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`.
- Comments explain why, never what.
- No tests that only pin non-behavior (config or version values, file or dependency presence, constants).

## Review Focus

- **All-or-nothing refresh**: both GETs use the same client; one failure raises `UpdateFailed` and keeps the previous snapshot. (Task 3)
- **Defensive parsing**: missing/null/wrong-type fields never raise; timestamp epoch ms → UTC; `errorMessages` JSON string → list; `devices`/`invertersProps` preserve positions. (Task 1)
- **Staleness**: missing/null timestamp stale; `> 2 h` stale; boundary fresh; advancing overnight timestamps fresh. (Task 1)
- **Auth escalation**: 401 → `reauthenticate()` once → retry both GETs once; only reauth `SalicruAuthError` → `ConfigEntryAuthFailed`; reauth connection error and retry failures → `UpdateFailed`. (Task 3)
- **Client `reauthenticate()`**: forces fresh login despite valid token; typed errors. (Task 2)
- **Lifecycle**: setup first-refresh/runtime_data/platform forwarding; failure closes client; unload cancels timer and closes client; options listener updates clamped interval and requests refresh. (Task 4)

---

### Task 1: Snapshot data model, defensive parsing, and staleness helper

**Files:**
- Modify: `custom_components/salicru_equinox/coordinator.py`
- Create: `tests/test_coordinator.py`

**Interfaces:**
- Produces in `coordinator.py`:
  - `SalicruInverter(sn: str | None, model: str | None)`
  - `SalicruDevice(iot_id: str | None, status: str | None, firmware: str | None, inverters: list[SalicruInverter])`
  - `SalicruInverterPower(serial_number: str | None, output_power: float | None)`
  - `SalicruEquinoxData` dataclass (`frozen=True`) with fields `plant_id: int`, `timestamp: datetime | None`, `daily_generation`, `daily_consumption`, `self_consumption`, `import_energy`, `export_energy`, `power_daily_generation`, `power_daily_consumption`, `power_self_consumption`, `grid_power` (all `float | None`), `inverter_alarms: list[Any]`, `error_messages: list[Any]`, `plant_status: str | None`, `devices: list[SalicruDevice]`, `inverters_props: list[SalicruInverterPower]`.
  - `SalicruEquinoxData.from_payloads(cls, plant_id: int, real_time: Any, plant: Any) -> SalicruEquinoxData`
  - `SalicruEquinoxData.is_stale(self, now: datetime | None = None) -> bool`

- [ ] **Step 1: Write failing snapshot tests**

Create `tests/test_coordinator.py` with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`. Use module constants for a complete `REAL_TIME_PAYLOAD` and `PLANT_PAYLOAD` (sanitized, no real addresses/emails/serials/plant IDs; e.g. plant id `123`, serial `SN0000000000`, model `EQX2 6002-T`) and tests covering:
- complete payloads: all numeric fields parsed; timestamp epoch ms `1798375990724` becomes UTC `datetime`; `inverterAlarms` list; `errorMessages: "[]"` → `[]` and a JSON list string decodes; `plant_status == "NORMAL"`; `devices[0]` has `iot_id`, `status`, `firmware`, and `inverters[0]` has `sn` and `model`; `inverters_props[0]` has `serial_number` and `output_power`.
- missing/null fields: `from_payloads(123, {}, {})` yields `None` scalars, `[]` collections, `timestamp is None`, `plant_status is None`; null values behave the same.
- malformed input: non-dict payloads, boolean numbers (`True`), string timestamp garbage, non-list `inverterAlarms`, invalid JSON `errorMessages`, non-list JSON `errorMessages`, non-dict device and inverter entries, non-dict inverter prop entry all parse without raising, preserving list positions with placeholder objects.
- `is_stale`: missing timestamp → `True`; age > 2 h → `True`; age exactly 2 h → `False`; age 5 min → `False`; overnight advancing timestamps (21:34, 23:30, 00:30, 09:30 local/UTC sequence, each snapshot evaluated at its own timestamp) → all `False`.

- [ ] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_coordinator.py`
Expected: FAIL — `coordinator.py` has no data model.

- [ ] **Step 3: Implement data model and parsing**

In `coordinator.py`, define the dataclasses and helper functions described in design D1:
- `_as_float`: reject `bool`; accept finite `int`/`float` or numeric strings; else `None`.
- `_as_str`: `isinstance(value, str)` else `None`.
- `_parse_timestamp`: reject `bool`; accept `int`/`float`; `datetime.fromtimestamp(float(value) / 1000, tz=UTC)`; catch `(OSError, OverflowError, ValueError)` → `None`.
- `_parse_error_messages`: list as-is; string → `json.loads`, return list result or `[]`; invalid JSON/wrong type → `[]`.
- `_parse_devices` and `_parse_inverter_props`: non-list → `[]`; non-dict items → placeholder entries with `None` fields preserving index positions.
- `from_payloads` coerces non-dict `real_time`/`plant` to `{}` and populates every field.
- `is_stale(now=None)` returns `True` when `timestamp is None`, else `(now or datetime.now(UTC)) - self.timestamp > STALE_THRESHOLD`.
- Import `STALE_THRESHOLD` from `const.py`; no logging of payloads.

- [ ] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_coordinator.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/coordinator.py tests/test_coordinator.py
git commit -m "feat(coordinator): add snapshot model with defensive parsing"
```

---

### Task 2: Client forced reauthentication method

**Files:**
- Modify: `custom_components/salicru_equinox/api.py`
- Modify: `tests/test_api.py`

**Interfaces:**
- Produces: `SalicruEquinoxApiClient.reauthenticate() -> None` calling `_login()` unconditionally.

- [ ] **Step 1: Write failing reauthenticate tests**

Add tests to `tests/test_api.py`:
- with a valid unexpired token, `await client.reauthenticate()` performs a new login (CSRF + credentials callback count increases by one) and stores the new token;
- `reauthenticate()` raises `SalicruAuthError` when the login callback sets no `raw-token`;
- `reauthenticate()` raises `SalicruConnectionError` on a network error or 500 during login.

Use `aioresponses` with repeat/callback mocks as existing tests do; close the client after each test.

- [ ] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_api.py -k reauthenticate`
Expected: FAIL — `SalicruEquinoxApiClient` has no `reauthenticate` attribute.

- [ ] **Step 3: Implement `reauthenticate`**

Add to `SalicruEquinoxApiClient`:

```python
async def reauthenticate(self) -> None:
    """Force a fresh login, replacing any current token."""
    await self._login()
```

No logging; reuse existing `_login` error behavior.

- [ ] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_api.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/api.py tests/test_api.py
git commit -m "feat(api): add forced reauthenticate method"
```

---

### Task 3: Coordinator refresh, auth escalation, and poll interval resolution

**Files:**
- Modify: `custom_components/salicru_equinox/coordinator.py`
- Modify: `tests/test_coordinator.py`

**Interfaces:**
- Produces in `coordinator.py`:
  - `resolve_poll_interval(options: Mapping[str, Any]) -> int`
  - `SalicruEquinoxCoordinator(DataUpdateCoordinator[SalicruEquinoxData])` with `__init__(hass, entry, client=None)`, attributes `client`, `plant_id`, `entry`, and `_async_update_data()`.

- [ ] **Step 1: Write failing coordinator tests**

Add tests to `tests/test_coordinator.py` using a fake client class with async `get_real_time`, `get_plant`, `reauthenticate`, `close`, recording calls and configurable errors/results:
- successful refresh calls `get_real_time(123)` and `get_plant(123)` on the same injected client and returns a snapshot; parameterizing through `coordinator._async_update_data()`.
- initial refresh failure (e.g. `SalicruPlantError` on `get_plant` after `get_real_time` succeeds) raises `UpdateFailed`; after a successful refresh, a later failure leaves `coordinator.data` as the previous snapshot object and `last_update_success` false after `await coordinator.async_refresh()`.
- `SalicruConnectionError` on `get_real_time` → `UpdateFailed`, `reauthenticate` not called.
- initial `SalicruAuthError` → calls `reauthenticate` once, retries both GETs once, returns new snapshot.
- initial `SalicruAuthError` + `reauthenticate` raises `SalicruAuthError` → `ConfigEntryAuthFailed`.
- initial `SalicruAuthError` + `reauthenticate` raises `SalicruConnectionError` → `UpdateFailed`.
- initial `SalicruAuthError` + `reauthenticate` succeeds + retry raises `SalicruAuthError` / `SalicruPlantError` / `SalicruConnectionError` → `UpdateFailed` and `reauthenticate` call count stays 1.
- `SalicruPlantError` (403/404) on initial `get_plant` → `UpdateFailed`, `reauthenticate` not called.
- `resolve_poll_interval`: missing → 300; `120` → 120; `30` → 60; `60` → 60; invalid (`"abc"`, `None`, `True`) → 300; coordinator constructed with entry options `{}` has `update_interval == timedelta(seconds=300)`, with `{"poll_interval": 120}` → 120 s, with `{"poll_interval": 30}` → 60 s.

Use `MockConfigEntry(domain=DOMAIN, data={CONF_EMAIL: "user@example.com", CONF_PASSWORD: "secret", CONF_PLANT_ID: 123}, options=...)` added with `entry.add_to_hass(hass)`, or construct coordinator with that entry. Never log credentials.

- [ ] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_coordinator.py -k "coordinator or poll_interval"`
Expected: FAIL — coordinator class not implemented.

- [ ] **Step 3: Implement coordinator**

Implement `resolve_poll_interval` per design D6: read `CONF_POLL_INTERVAL` from options, default `POLL_INTERVAL`, reject `bool`, try `int(...)`, fallback `POLL_INTERVAL` on `(TypeError, ValueError)`, return `max(seconds, MIN_POLL_INTERVAL)`.

Implement `SalicruEquinoxCoordinator`:
- constructor: set `self.entry = entry`, `self.plant_id = entry.data[CONF_PLANT_ID]`, `self.client = client or SalicruEquinoxApiClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])`, call `super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=resolve_poll_interval(entry.options)))`.
- `_fetch`: `real_time = await self.client.get_real_time(self.plant_id)`, `plant = await self.client.get_plant(self.plant_id)`, return both.
- `_async_update_data`: implement design D5 exactly:
  - initial `try: real_time, plant = await self._fetch()`;
  - `except SalicruAuthError`: `try: await self.client.reauthenticate()`; `except SalicruAuthError as err: raise ConfigEntryAuthFailed("Salicru Equinox credentials are no longer valid") from err`; `except (SalicruConnectionError, TimeoutError) as err: raise UpdateFailed("Unable to reauthenticate with Salicru Equinox") from err`; then retry `_fetch()` in `try/except (SalicruApiError, TimeoutError) as err: raise UpdateFailed("Failed to refresh Salicru Equinox data after reauthentication") from err`;
  - `except (SalicruApiError, TimeoutError) as err: raise UpdateFailed("Failed to refresh Salicru Equinox data") from err`;
  - return `SalicruEquinoxData.from_payloads(self.plant_id, real_time, plant)`.
- messages/logs contain no secrets; logger `_LOGGER = logging.getLogger(__name__)`.

- [ ] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_coordinator.py tests/test_api.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/coordinator.py tests/test_coordinator.py
git commit -m "feat(coordinator): add refresh with auth escalation"
```

---

### Task 4: Entry setup, unload, options listener, and placeholder platform hooks

**Files:**
- Modify: `custom_components/salicru_equinox/__init__.py`
- Modify: `custom_components/salicru_equinox/sensor.py`
- Modify: `custom_components/salicru_equinox/binary_sensor.py`
- Create: `tests/test_init.py`

**Interfaces:**
- Produces in `__init__.py`:
  - `PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]`
  - `async_setup_entry(hass, entry) -> bool`
  - `async_unload_entry(hass, entry) -> bool`
  - options update listener function
- Produces minimal `async_setup_entry(hass, entry, async_add_entities) -> bool` returning `True` in `sensor.py` and `binary_sensor.py` placeholders.

- [ ] **Step 1: Write failing lifecycle tests**

Create `tests/test_init.py` with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")` and a fake client patched onto `custom_components.salicru_equinox.SalicruEquinoxApiClient` (patch where it is imported/used; fake provides `get_real_time`, `get_plant`, `reauthenticate`, `close`, with a `closed` flag and call log). Create `MockConfigEntry(domain=DOMAIN, data={CONF_EMAIL: "user@example.com", CONF_PASSWORD: "secret", CONF_PLANT_ID: 123}, options={...})`, add to hass, and test:
- setup loads entry (`entry.state is ConfigEntryState.LOADED`), `entry.runtime_data` is coordinator with snapshot data, platforms forwarded (can assert integration config entries loaded; no errors), client not closed.
- first refresh auth failure (`SalicruAuthError` twice: initial and reauthenticate) closes client and entry ends in `SETUP_ERROR`/reauth? Assert `hass.config_entries.async_setup(entry.entry_id)` returns False and `client.closed is True`, and `entry.state` is not loaded. Also check failure with connection error (`UpdateFailed` → setup retry state) closes client.
- unload: `await hass.config_entries.async_unload(entry.entry_id)` returns True, `entry.state is ConfigEntryState.NOT_LOADED`, `client.closed is True`, and coordinator timer cancelled (`coordinator._unsub_refresh is None` or `coordinator._shutdown_requested is True`).
- options update listener: after setup, update entry options to `{CONF_POLL_INTERVAL: 120}` via `hass.config_entries.async_update_entry(entry, options={CONF_POLL_INTERVAL: 120})` and `await hass.async_block_till_done()`; assert `coordinator.update_interval == timedelta(seconds=120)` and fake client received an extra refresh (`get_real_time`/`get_plant` call count increased). Test clamp: update options to `{CONF_POLL_INTERVAL: 30}` (direct update bypassing flow) and assert interval becomes 60 s (client may refresh).

- [ ] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_init.py`
Expected: FAIL — `__init__.py` has no `async_setup_entry`.

- [ ] **Step 3: Implement lifecycle**

In `__init__.py`:
- imports: `logging`, `timedelta`, `Platform`, `ConfigEntry`, `HomeAssistant`, `async_forward_entry_setups`? Use `hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)` per HA 2026.10 pattern; `hass.config_entries.async_unload_platforms(entry, PLATFORMS)`.
- `PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]`.
- `async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None`: `coordinator: SalicruEquinoxCoordinator = entry.runtime_data`; `coordinator.update_interval = timedelta(seconds=resolve_poll_interval(entry.options))`; `await coordinator.async_request_refresh()`.
- `async def async_setup_entry(hass, entry) -> bool`:
  - create `client = SalicruEquinoxApiClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])` and `coordinator = SalicruEquinoxCoordinator(hass, entry, client=client)`;
  - `try: await coordinator.async_config_entry_first_refresh()` except `Exception`: `await coordinator.async_shutdown()`; `await client.close()`; `raise`;
  - `entry.runtime_data = coordinator`;
  - `entry.async_on_unload(entry.add_update_listener(_async_options_updated))`;
  - `await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)`;
  - `return True`.
- `async def async_unload_entry(hass, entry) -> bool`:
  - `unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)`;
  - if not `unload_ok`: return `False`;
  - `coordinator: SalicruEquinoxCoordinator = entry.runtime_data`;
  - `await coordinator.async_shutdown()`;
  - `await coordinator.client.close()`;
  - return `True`.
- `sensor.py` and `binary_sensor.py`: keep placeholder docstring and add `async def async_setup_entry(hass, entry, async_add_entities) -> bool: return True` (brief comment why placeholder exists until Changes 5–6).
- No secrets logged.

- [ ] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q`
Expected: full suite passes.

- [ ] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/__init__.py custom_components/salicru_equinox/sensor.py custom_components/salicru_equinox/binary_sensor.py tests/test_init.py
git commit -m "feat(init): wire coordinator setup, options listener and unload"
```
