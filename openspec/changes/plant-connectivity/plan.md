# Plant Connectivity Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Replace the placeholder binary sensor platform with the PRD `plant_connected` connectivity entity and its English/Spanish name.

**Architecture:** `sensor.py` exposes its plant `DeviceInfo` builder as public `plant_device_info`; `binary_sensor.py` defines one `PlantConnectedBinarySensor(CoordinatorEntity, BinarySensorEntity)` whose `is_on` evaluates freshness, non-empty devices, and all-`CONNECTED` statuses from the live snapshot, while availability inherits `CoordinatorEntity.last_update_success`. Translations gain the nested `entity.binary_sensor.plant_connected.name` entry.

**Tech Stack:** Python 3.14, Home Assistant 2026.10.4 (`CoordinatorEntity`, `BinarySensorEntity`, `BinarySensorDeviceClass`), `pytest-homeassistant-custom-component==0.13.375`.

**Spec:** `openspec/changes/plant-connectivity/specs/plant-connectivity/spec.md`
**Design:** `openspec/changes/plant-connectivity/design.md`

## Global Constraints

- Never log the password, `raw-token`, or full API responses.
- Keep `manifest.json` `requirements` as `[]`.
- Read-only: no writes or plant-list endpoints.
- Expose API fields as-is; never derive one field from another.
- No battery entities and no unlisted API fields.
- Run tests from the worktree with `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest`.
- Home Assistant tests must include `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`.
- Comments explain why, never what.
- No tests that only pin non-behavior (config or version values, file or dependency presence, constants).

## Review Focus

- **State rule**: `on` only when fresh timestamp + non-empty devices + every device `CONNECTED`; stale/missing timestamp or missing/empty devices → `off`; `plant.status: WARNING` does not force `off`. (Task 1)
- **Availability**: failed refresh → `unavailable`; stale sample stays available and reports `off`. (Task 1)
- **Identity/device**: `unique_id` `f"{plant_id}_plant_connected"`; plant device identifiers/name/manufacturer/model/firmware/serial reused from sensor platform. (Task 1)
- **Translations**: nested `entity.binary_sensor.plant_connected.name` en/es; resolved English name. (Task 2)

---

### Task 1: Plant connected binary sensor, shared device helper, and setup

**Files:**
- Modify: `custom_components/salicru_equinox/sensor.py` (rename `_plant_device_info` to public `plant_device_info`)
- Modify: `custom_components/salicru_equinox/binary_sensor.py`
- Create: `tests/test_binary_sensor.py`

**Interfaces:**
- Produces in `sensor.py`: `plant_device_info(entry: ConfigEntry, data: SalicruEquinoxData) -> DeviceInfo` (same behavior as `_plant_device_info`; update `SalicruEquinoxSensor` to use it).
- Produces in `binary_sensor.py`:
  - `PlantConnectedBinarySensor(CoordinatorEntity[SalicruEquinoxCoordinator], BinarySensorEntity)`
  - `async_setup_entry(hass, entry, async_add_entities) -> None`

- [x] **Step 1: Write failing binary sensor tests**

Create `tests/test_binary_sensor.py` with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")` and:
- A `FakeClient` (single-use outcome queues for `get_real_time`, `get_plant`, `reauthenticate`, plus `close`) and setup helper that patches `salicru_equinox.SalicruEquinoxApiClient`, creates a `MockConfigEntry` with `title="Home Plant"`, `data={CONF_EMAIL: "user@example.com", CONF_PASSWORD: "secret", CONF_PLANT_ID: 123}`, adds it, calls `await hass.config_entries.async_setup(entry.entry_id)` + `await hass.async_block_till_done()`, and returns entry/client; tests unload entries.
- Sanitised payload helpers: fresh timestamp computed from current UTC time (minus 60 s), plant id 123, device payload with `iotId`, `status`, `firmware`, `inverters`, and optionally `hasHeartbeat`; realTime with `inverterAlarms`.
- Entity lookup helper: `entity_registry.async_get(hass).async_get_entity_id("binary_sensor", DOMAIN, "123_plant_connected")`.
- Tests:
  - `on` when timestamp fresh, one device `status: "CONNECTED"` (and a variant with two devices both `CONNECTED`).
  - `off` when two devices and one has `status: "DISCONNECTED"` (or `OFFLINE`/missing status/`null` status).
  - `off` when `plant.devices` is `[]`, missing, or `null`, with fresh timestamp.
  - `off` and state not `unavailable` when timestamp is stale (now minus 3 h) with connected devices; likewise when timestamp is missing/null.
  - `unavailable` after failed refresh: fake client second `get_real_time` raises `SalicruConnectionError`, call `await entry.runtime_data.async_refresh()` + `await hass.async_block_till_done()`, assert state `unavailable`.
  - night/§8 scenario: fresh timestamp, `plant.status: "WARNING"`, device `status: "CONNECTED"`, `hasHeartbeat: true`, `inverterAlarms: []` → state `on`.
  - metadata: state attributes have `device_class == "connectivity"`; unique ID `123_plant_connected`; entity registry entry's `device_id` matches the plant device `(DOMAIN, "123")` in device registry with name `Home Plant`, manufacturer `Salicru`, model/firmware/serial from the plant payload.
  - Do not assert translation names in this task (translations arrive in Task 2); assert the entity exists by unique ID.

- [x] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_binary_sensor.py`
Expected: FAIL — placeholder binary sensor adds no entity.

- [x] **Step 3: Implement shared helper, binary sensor, and setup**

In `sensor.py`, rename `_plant_device_info` to `plant_device_info` and update its call site in `SalicruEquinoxSensor`; behavior unchanged.

In `binary_sensor.py`, implement design D1–D3:
- `PlantConnectedBinarySensor` with `has_entity_name`, `translation_key = "plant_connected"`, `device_class = BinarySensorDeviceClass.CONNECTIVITY`, `unique_id = f"{self.coordinator.plant_id}_plant_connected"` (or from `coordinator.entry.data[CONF_PLANT_ID]`), `device_info = plant_device_info(coordinator.entry, coordinator.data)`.
- Do not override `available`; inherit `CoordinatorEntity.available`.
- `is_on` returns `False` if `data is None`, `data.is_stale()`, `not data.devices`, or any `device.status != "CONNECTED"`; otherwise `True`.
- `async_setup_entry` adds the entity only when `coordinator.data is not None` and returns `None`.
- No logging of payloads or secrets.

- [x] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_binary_sensor.py`
Expected: PASS. Then run full suite `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` and confirm all pass (sensor tests must stay green after helper rename).

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/sensor.py custom_components/salicru_equinox/binary_sensor.py tests/test_binary_sensor.py
git commit -m "feat(binary_sensor): add plant connected sensor"
```

---

### Task 2: English and Spanish binary sensor name

**Files:**
- Modify: `custom_components/salicru_equinox/translations/en.json`
- Modify: `custom_components/salicru_equinox/translations/es.json`
- Modify: `tests/test_binary_sensor.py`

**Interfaces:**
- Produces nested `entity.binary_sensor.plant_connected.name` in both locales: en `Plant connected`, es `Planta conectada`. Existing `entity.sensor` and `config`/`options` blocks unchanged.

- [x] **Step 1: Write failing translation resolution test**

Add a test in `tests/test_binary_sensor.py` that sets up the entry, looks up the entity registry entry for unique ID `123_plant_connected`, and asserts its `original_name` resolves to `"Plant connected"` (the English locale default in tests). Also assert the entity's state attributes `friendly_name` contains `Plant connected`. Confirm RED against current translation files (missing key yields fallback name like `Connectivity`).

- [x] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_binary_sensor.py -k translation` (or the new test name).
Expected: FAIL — name does not resolve to `Plant connected` before translations are added.

- [x] **Step 3: Update both translation files**

Add nested:
```json
"binary_sensor": {
  "plant_connected": {
    "name": "Plant connected"
  }
}
```
under `entity` in `en.json`, and with `"Planta conectada"` in `es.json`. Keep all existing blocks unchanged and key structure symmetric.

- [x] **Step 4: Run tests to verify GREEN**

Run:
- `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_binary_sensor.py`
- `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` (full suite)
- `python3 -m json.tool custom_components/salicru_equinox/translations/en.json > /dev/null` and the same for `es.json`
- a small Python structural check that both locales have identical nested keys including `entity.binary_sensor.plant_connected.name`
Expected: PASS.

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/translations/en.json custom_components/salicru_equinox/translations/es.json tests/test_binary_sensor.py
git commit -m "feat(translations): add plant connected entity name"
```
