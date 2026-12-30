# Sensor Platform Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Replace the placeholder sensor platform with the full PRD v1 plant and inverter sensor catalog, availability rules, devices, unique IDs, and English/Spanish entity names.

**Architecture:** `sensor.py` defines a shared `SalicruEquinoxSensor(CoordinatorEntity, SensorEntity)` base with plant `DeviceInfo`, derived `unique_id`, and staleness-aware availability. Small explicit sensor classes implement the 12 fixed plant sensors; `SalicruInverterPowerSensor` handles per-inverter props with sub-device matching. `build_entities(entry, data)` assembles all entities and `async_setup_entry` registers them from `entry.runtime_data`.

**Tech Stack:** Python 3.14, Home Assistant 2026.10.4 (`CoordinatorEntity`, `SensorEntity`, `SensorDeviceClass`, `SensorStateClass`, `EntityCategory`, `DeviceInfo`), `pytest-homeassistant-custom-component==0.13.375`.

**Spec:** `openspec/changes/sensor-platform/specs/sensor-platform/spec.md`
**Design:** `openspec/changes/sensor-platform/design.md`

## Global Constraints

- Never log the password, `raw-token`, or full API responses.
- Keep `manifest.json` `requirements` as `[]`.
- Read-only: no writes or plant-list endpoints.
- Expose API fields as-is; never derive one field from another (only the PRD-mandated `plant_power` fallback).
- No battery entities and no unlisted API fields.
- Run tests from the worktree with `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest`.
- Home Assistant tests must include `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`.
- Comments explain why, never what.
- No tests that only pin non-behavior (config or version values, file or dependency presence, constants).

## Review Focus

- **Plant sensors**: exact keys, units, `device_class`, `state_class`, precision, diagnostic category, and as-is values; `plant_power` fallback only when primary is `None`. (Tasks 1–2)
- **Availability truth table**: failed refresh → all unavailable; stale/missing timestamp → measurement/energy + `last_update` unavailable, diagnostics available. (Tasks 1–2)
- **Devices and unique IDs**: plant device identifiers/name/manufacturer/model/firmware/serial fallback; `f"{plant_id}_{key}"` unique IDs. (Task 1)
- **Inverter sensors**: serialNumber match then index fallback, skip unmatched, sub-device `via_device`, `serialNumber` attribute, `{plant_id}_{sn}_inverter_power` unique ID, index fallback when serial missing. (Task 3)
- **Translations**: complete symmetric en/es sensor entity names. (Task 4)

---

### Task 1: Sensor base, plant measurement/energy sensors, plant device, and platform setup

**Files:**
- Modify: `custom_components/salicru_equinox/sensor.py`
- Create: `tests/test_sensor.py`

**Interfaces:**
- Produces in `sensor.py`:
  - `_plant_device_info(entry, data) -> DeviceInfo`
  - `SalicruEquinoxSensor(CoordinatorEntity[SalicruEquinoxCoordinator], SensorEntity)` base with `staleness_sensitive: bool = True`, `unique_id = f"{plant_id}_{key}"`, `has_entity_name = True`, `translation_key = key`, and `available` following design D1.
  - Fixed measurement/energy sensor classes for keys `plant_power`, `daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `self_consumption`, `grid_power`, `plant_demand`.
  - `build_entities(entry, data) -> list[SalicruEquinoxSensor]` (initially returns the 8 fixed sensors above).
- `async_setup_entry(hass, entry, async_add_entities)` reads `coordinator = entry.runtime_data`, adds `build_entities(entry, coordinator.data)` when data is not `None`, and returns `None`.

- [x] **Step 1: Write failing sensor tests**

Create `tests/test_sensor.py` with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")` and:
- A `FakeClient` (single-use outcome queues for `get_real_time`, `get_plant`, `reauthenticate`, plus `close`, like `tests/test_init.py`) and a helper that patches `salicru_equinox.SalicruEquinoxApiClient`, creates a `MockConfigEntry` with `title="Home Plant"`, `data={CONF_EMAIL: "user@example.com", CONF_PASSWORD: "secret", CONF_PLANT_ID: 123}`, adds it with `entry.add_to_hass(hass)`, calls `await hass.config_entries.async_setup(entry.entry_id)` + `await hass.async_block_till_done()`, and returns the entry/client; tests unload the entry.
- A helper to find a sensor entity id by `entity_registry.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)`.
- Sanitised payload constants: fresh timestamp computed from `datetime.now(UTC)` (e.g. epoch ms of now minus 60 s), plant id 123, serial `SN0000000000`, model `EQX2 6002-T`.
- Tests for the 8 measurement/energy sensors:
  - setup creates each expected sensor with the exact unit (`kW`/`kWh`), `device_class`, `state_class`, precision attribute (`suggested_display_precision` 3 for kW, 2 for kWh), and state equal to the parsed value (e.g. `daily_generation: 6.4` → state `6.4`; `grid_power: -1.15` → state `-1.15`).
  - `plant_power` uses `powerDailyGeneration` when present (1.73 → `1.73`), falls back to sum of non-null `invertersProps[].outputPower` when null (`1.0 + 2.0` → `3.0`), and renders `unknown` when both primary and all outputPower are null while fresh.
  - `isUpdated: false` with fresh timestamp still shows values (payload has no effect on parsed mapping).
  - stale timestamp (now minus 3 h) makes measurement/energy states `unavailable`; fresh makes them available.
  - failed refresh: fake client second `get_real_time` raises `SalicruConnectionError`, call `await entry.runtime_data.async_refresh()`, then `await hass.async_block_till_done()`, and assert measurement sensors are `unavailable`.
  - unique IDs are `123_<key>` for each plant sensor.
  - plant device registry entry has identifiers `{(DOMAIN, "123")}`, name `Home Plant`, manufacturer `Salicru`, model from `devices[0].inverters[0].model`, sw_version from `devices[0].firmware`, serial from `devices[0].iotId`; a second test covers IoT ID fallback to `devices[0].inverters[0].sn` and omission when both are missing (e.g. assertion that `serial_number` is `None`).
- Use clean payload shaping (e.g. a helper building a real_time dict and plant dict) so each test sets only relevant fields.

- [x] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_sensor.py`
Expected: FAIL — placeholder sensor platform adds no entities.

- [x] **Step 3: Implement sensor base, plant device info, measurement/energy sensors, and setup**

Implement design D1, D2, D3 (measurement/energy rows only), and D5 in `sensor.py`:
- Use `CoordinatorEntity[SalicruEquinoxCoordinator]` and `SensorEntity`; `_attr_has_entity_name = True`; translation keys per sensor key.
- Base `unique_id` is `f"{self.coordinator.plant_id}_{key}"` (or `data.plant_id`); `device_info` is plant device info.
- `available`: `super().available`; if `staleness_sensitive`, also require `data is not None and not data.is_stale()`.
- Values: read straight from `coordinator.data`; `plant_power` primary/fallback rule per D3.
- Explicit `native_unit_of_measurement`, `device_class`, `state_class`, `suggested_display_precision` for each key exactly as in the D3 table.
- `async_setup_entry` adds `build_entities(entry, coordinator.data)` when data exists and returns `None`.
- Do not log payloads or secrets.

- [x] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_sensor.py`
Expected: PASS. Then run full suite `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` and confirm all pass.

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/sensor.py tests/test_sensor.py
git commit -m "feat(sensor): add plant measurement and energy sensors"
```

---

### Task 2: Diagnostic sensors and last update

**Files:**
- Modify: `custom_components/salicru_equinox/sensor.py`
- Modify: `tests/test_sensor.py`

**Interfaces:**
- Produces fixed sensors for keys `alarm_count`, `alarms`, `plant_status`, `last_update`; `build_entities` now returns all 12 fixed plant sensors.
- `last_update` uses `SensorDeviceClass.TIMESTAMP` and `native_value = data.timestamp`.
- `alarm_count`, `alarms`, `plant_status`, `last_update` have `entity_category = EntityCategory.DIAGNOSTIC`; the first three are not staleness-sensitive, `last_update` is.

- [x] **Step 1: Write failing diagnostic sensor tests**

Extend `tests/test_sensor.py`:
- non-empty `inverterAlarms: [{"code": "A1", "message": "Demo alarm"}]` → `alarm_count` state `1`; `alarms` state is valid JSON that equals the list (`json.loads(state) == [...]`).
- empty `inverterAlarms: []` → `alarm_count` state `0`, `alarms` state `unknown`.
- `plant.status` values `NORMAL`, `WARNING`, `OFFLINE` each pass through unchanged as `plant_status` state.
- `last_update` state equals the UTC timestamp rendered by HA (compare parsed ISO/epoch to the expected datetime or verify state represents the expected UTC instant); its `device_class` attribute is `timestamp`; no unit.
- diagnostic sensors have no `unit_of_measurement`, and their entity registry entry has `entity_category == "diagnostic"`; `last_update` unique id is `123_last_update`.
- stale timestamp (now minus 3 h) or missing/null timestamp: `alarm_count`, `alarms`, `plant_status` remain available with their values/`unknown` as appropriate, while `last_update` is `unavailable`.
- failed refresh: diagnostic sensors become `unavailable` too.

- [x] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_sensor.py`
Expected: FAIL — diagnostic sensors not created.

- [x] **Step 3: Implement diagnostic sensors**

Add the four diagnostic sensor classes per design D3, wire them into `build_entities`, and ensure `alarms` encodes with `json.dumps(list, ensure_ascii=False)` (return `None` when empty), `plant_status` returns `data.plant_status` unchanged, `alarm_count` returns `len(data.inverter_alarms)`, and `last_update` returns `data.timestamp` with timestamp device class. Keep diagnostics not staleness-sensitive except `last_update`.

- [x] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_sensor.py`
Expected: PASS. Then run full suite and confirm all pass.

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/sensor.py tests/test_sensor.py
git commit -m "feat(sensor): add diagnostic plant sensors"
```

---

### Task 3: Inverter power sensors and sub-devices

**Files:**
- Modify: `custom_components/salicru_equinox/sensor.py`
- Modify: `tests/test_sensor.py`

**Interfaces:**
- Produces helpers `_flatten_inverters(data)` and `_match_inverter_props(inverter, index, props)`, class `SalicruInverterPowerSensor`, and `build_entities` appends matched inverter sensors.
- Sub-device and unique ID rules per design D4.

- [ ] **Step 1: Write failing inverter sensor tests**

Extend `tests/test_sensor.py`:
- one plant device with two inverters (`SN1`, `SN2`) and two props entries (including one in reversed props order to prove serial matching wins over index): both sensors exist with unique IDs `123_SN1_inverter_power`, `123_SN2_inverter_power`, states equal to their matched `outputPower`, unit `kW`, `device_class: power`, `state_class: measurement`, precision 3.
- each inverter power sensor has state attribute `serialNumber` equal to the matched props entry `serialNumber`.
- sub-device for `SN1`: identifiers `{(DOMAIN, "123_SN1")}`, name `Inverter SN1`, manufacturer `Salicru`, model from `inverters[].model`, serial `SN1`, `via_device` identifier `(DOMAIN, "123")`.
- index fallback: inverter serial `SNX` with no matching props serialNumber but a props entry at the same index is created from that props entry (assert state and unique ID uses inverter sn `123_SNX_inverter_power`).
- no match: inverter with serial `SN9` and no props entry at its index produces no `inverter_power` sensor and no sub-device `(DOMAIN, "123_SN9")`.
- missing serial: inverter with `sn: null` matched by index uses index-based identity (name `Inverter {index}` and index-based unique ID) and its sensor still reports the matched props `outputPower`.
- multiple devices flatten in order (e.g. device 0 inverter `SN1`, device 1 inverter `SN2` at index 1 matches props index 1).
- stale timestamp makes inverter power sensors `unavailable`.

- [ ] **Step 2: Run tests to verify RED**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_sensor.py`
Expected: FAIL — no inverter power sensors created.

- [ ] **Step 3: Implement inverter matching and sensors**

Implement design D4 and the `build_entities` extension:
- Flatten inverters across `data.devices` in order; match props by `serial_number == inverter.sn` when serial is non-empty, else fallback to `props[index]`; skip when no props match.
- Build sub-device `DeviceInfo` with `via_device = (DOMAIN, str(plant_id))`, identifiers/name/model/serial per D4 (index fallback `f"{plant_id}_{index}"` / `Inverter {index}` when serial missing).
- `SalicruInverterPowerSensor` extends the sensor base (uses the sub-device `device_info` override), value `props.output_power`, extra attribute `serialNumber = props.serial_number`, meter metadata and staleness availability per D4.
- `build_entities` returns the 12 fixed sensors plus one inverter sensor per matched inverter.

- [ ] **Step 4: Run tests to verify GREEN**

Run: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q tests/test_sensor.py`
Expected: PASS. Then run full suite and confirm all pass.

- [ ] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/sensor.py tests/test_sensor.py
git commit -m "feat(sensor): add inverter power sensors and sub-devices"
```

---

### Task 4: English and Spanish sensor entity names

**Files:**
- Modify: `custom_components/salicru_equinox/translations/en.json`
- Modify: `custom_components/salicru_equinox/translations/es.json`

**Interfaces:**
- Produces `entity.sensor.<key>.name` for all 13 sensor keys (`plant_power`, `inverter_power`, `daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `self_consumption`, `grid_power`, `plant_demand`, `alarm_count`, `alarms`, `plant_status`, `last_update`).

- [ ] **Step 1: Update both translation files**

Add the `entity.sensor` block per design D6 table to `en.json` and `es.json`, keeping JSON valid and identical key structure. Leave all existing `config`/`options` keys unchanged.

- [ ] **Step 2: Verify JSON, keys, and tests**

No new test: translation strings are static UI labels; run:
- `python3 -m json.tool custom_components/salicru_equinox/translations/en.json > /dev/null`
- `python3 -m json.tool custom_components/salicru_equinox/translations/es.json > /dev/null`
- confirm both files define the same 13 `entity.sensor` keys with a small Python structural check
- `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` (full suite green)

- [ ] **Step 3: Commit**

```bash
git add custom_components/salicru_equinox/translations/en.json custom_components/salicru_equinox/translations/es.json
git commit -m "feat(translations): add sensor entity names"
```
