## Context

Change 5 of 7 in `docs/ROADMAP.md`. Changes 1–4 provide the package skeleton, API client, config/reauth/options flows, and the `SalicruEquinoxCoordinator` with the immutable defensively parsed `SalicruEquinoxData` snapshot and `is_stale()` helper. `sensor.py` is still a placeholder hook returning `True`; `translations` have no `entity` names yet. Change 6 will add `plant_connected` and reuse the plant device info from this change.

## Goals / Non-Goals

**Goals:**

- Expose all v1 plant sensors from PRD §6 with correct `device_class`, `state_class`, units, display precision, names, and diagnostic categories.
- Expose one `inverter_power` sensor per matched inverter, with its sub-device and `serialNumber` attribute.
- Implement the PRD availability truth table using `CoordinatorEntity` + `is_stale()`.
- Register plant and inverter devices with the PRD identifiers and unique_id scheme.
- Add English and Spanish entity names.

**Non-Goals:**

- `plant_connected` binary sensor (Change 6).
- New coordinator fields or parsing changes (Change 4).
- Energy dashboard configuration, README, or release docs (Change 7).
- Battery, derived, or lifetime-total entities (PRD non-goals).

## Decisions

### D1 — Sensor base class and shared behavior

`sensor.py` defines `SalicruEquinoxSensor(CoordinatorEntity[SalicruEquinoxCoordinator], SensorEntity)`:

- `_attr_has_entity_name = True`
- `_attr_translation_key = _key`
- `_attr_unique_id = f"{plant_id}_{_key}"` (or property) where `plant_id = coordinator.plant_id`
- plant `device_info` from `_plant_device_info(entry, data)` where `entry = coordinator.entry`
- `staleness_sensitive: bool = True` class flag; `available` returns `super().available` and, when `staleness_sensitive`, also requires `data is not None` and `not data.is_stale()`.

`super().available` from `CoordinatorEntity` already follows `coordinator.last_update_success`, so a failed refresh makes every entity unavailable with no extra code.

### D2 — Plant device info

`_plant_device_info(entry, data) -> DeviceInfo`:

- `identifiers = {(DOMAIN, str(plant_id))}`
- `name = entry.title or f"Salicru Equinox {plant_id}"`
- `manufacturer = "Salicru"`
- From the first device `data.devices[0]` if present:
  - `model = first inverter model` (`devices[0].inverters[0].model`) when present
  - `sw_version = devices[0].firmware` when present
  - `serial_number = devices[0].iot_id` when present; else `devices[0].inverters[0].sn` when present; omit the key when both are missing/None.
- Optional keys are omitted rather than set to `None`.

`plant_id` comes from `data.plant_id` (equal to `coordinator.plant_id`).

### D3 — Fixed plant sensors

| Key | Source (`SalicruEquinoxData`) | Unit | device_class | state_class | precision | category | staleness-sensitive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `plant_power` | `power_daily_generation`; fallback sum of `inverters_props[].output_power` | kW | power | measurement | 3 | — | yes |
| `daily_generation` | `daily_generation` | kWh | energy | total_increasing | 2 | — | yes |
| `daily_consumption` | `daily_consumption` | kWh | energy | total_increasing | 2 | — | yes |
| `import_energy` | `import_energy` | kWh | energy | total_increasing | 2 | — | yes |
| `export_energy` | `export_energy` | kWh | energy | total_increasing | 2 | — | yes |
| `self_consumption` | `self_consumption` | kWh | energy | total_increasing | 2 | — | yes |
| `grid_power` | `grid_power` | kW | power | measurement | 3 | — | yes |
| `plant_demand` | `power_daily_consumption` | kW | power | measurement | 3 | — | yes |
| `alarm_count` | `len(inverter_alarms)` | — | — | — | — | diagnostic | no |
| `alarms` | `json.dumps(inverter_alarms, ensure_ascii=False)` when non-empty, else `None` | — | — | — | — | diagnostic | no |
| `plant_status` | `plant_status` passed through as-is | — | — | — | — | diagnostic | no |
| `last_update` | `timestamp` (datetime UTC) | — | timestamp | — | — | diagnostic | yes |

Rules:

- Every sensor sets `native_unit_of_measurement` explicitly when it has a unit; `suggested_display_precision` is 3 for kW and 2 for kWh.
- `plant_power`: if `power_daily_generation is not None` use it; otherwise sum all non-None `output_power` values across `inverters_props`; if there are no numeric values return `None`. Never modify the API value otherwise.
- `alarms`: returning `None` renders the HA state `unknown`; non-empty lists encode deterministically with `json.dumps(list, ensure_ascii=False)`.
- `plant_status`: no mapping, no WARNING-as-alarm interpretation.
- `last_update`: `device_class = SensorDeviceClass.TIMESTAMP`; `native_value` is the snapshot `datetime` (UTC-aware); no unit or state_class.
- None field values on an available sensor render `unknown`; staleness controls availability separately.

### D4 — Inverter power sensors and sub-device matching

Helpers:

- `_flatten_inverters(data) -> list[tuple[int, SalicruInverter]]`: walk `data.devices` in order and each `device.inverters` in order; global index 0..N-1.
- `_match_inverter_props(inverter, index, props) -> SalicruInverterPower | None`:
  - If `inverter.sn` is a non-empty string, return the first props entry whose `serial_number == inverter.sn`.
  - Otherwise (or if no serial match), return `props[index]` when `0 <= index < len(props)`.
  - Return `None` when neither matches.
- For each flattened inverter with a matched props entry, create one `SalicruInverterPowerSensor`:
  - `native_value = props.output_power`
  - `serialNumber` extra state attribute = `props.serial_number` (API field as-is; may be `None`) when matched; if a later refresh has no matching props entry, the sensor stays available, reports `unknown`, and omits the attribute
  - `device_info`: sub-device with `identifiers = {(DOMAIN, f"{plant_id}_{sn}")}` when `inverter.sn` is a non-empty string, else `{(DOMAIN, f"{plant_id}_{index}")}`; `name = f"Inverter {sn}"` or `f"Inverter {index}"`; `manufacturer = "Salicru"`; `model = inverter.model` when present; `serial_number = inverter.sn` when present; `via_device = (DOMAIN, str(plant_id))`.
  - `unique_id = f"{plant_id}_{sn}_inverter_power"` when `inverter.sn` is a non-empty string, else `f"{plant_id}_{index}_inverter_power"`.
  - `device_class = POWER`, `state_class = MEASUREMENT`, unit kW, precision 3, staleness-sensitive availability.
- Inverters with no matched props entry produce no sub-device and no sensor.

### D5 — Platform setup and entity assembly

`build_entities(entry, data) -> list[SalicruEquinoxSensor]` builds the 12 fixed sensors plus the matched inverter sensors. `async_setup_entry(hass, entry, async_add_entities)` reads `coordinator: SalicruEquinoxCoordinator = entry.runtime_data`, and calls `async_add_entities(build_entities(entry, coordinator.data))`; if `coordinator.data is None` it adds nothing. The function returns `None` (standard HA platform setup). The placeholder return-True hook is removed.

`entry.title` is used for the plant device name; `MockConfigEntry(title=...)` in tests sets it.

### D6 — Entity translations

Add `entity.sensor` names to `translations/en.json` and `translations/es.json`, keeping identical key structure:

| key | en | es |
| --- | --- | --- |
| `plant_power` | Plant power | Potencia de la planta |
| `inverter_power` | Inverter power | Potencia del inversor |
| `daily_generation` | Daily generation | Generación diaria |
| `daily_consumption` | Daily consumption | Consumo diario |
| `import_energy` | Import energy | Energía importada |
| `export_energy` | Export energy | Energía exportada |
| `self_consumption` | Self-consumption | Autoconsumo |
| `grid_power` | Grid power | Potencia de red |
| `plant_demand` | Plant demand | Demanda de la planta |
| `alarm_count` | Alarm count | Número de alarmas |
| `alarms` | Alarms | Alarmas |
| `plant_status` | Plant status | Estado de la planta |
| `last_update` | Last update | Última actualización |

`binary_sensor` translation key arrives in Change 6.

### D7 — Test strategy

New `tests/test_sensor.py` with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`, sanitised payloads (fake plant name, IDs, serials, alarm entries), and a setup helper that patches `salicru_equinox.SalicruEquinoxApiClient` with a fake client and sets up a `MockConfigEntry` titled e.g. `"Home Plant"`. Tests inspect entities through the entity registry by `unique_id` and `hass.states`, and inspect devices via the device registry; each test unloads its entry. Coverage: states, units, device_class, state_class, precision, unique_ids, device info, alarms JSON/unknown, plant status pass-through, last_update UTC/timestamp, staleness availability (measurement/energy/last_update unavailable, diagnostics available), failed refresh all unavailable, inverter matching by serial, index fallback, unmatched skipped, sub-device info/attribute.

## Risks / Trade-offs

- [Inverter matching ambiguity when `invertersProps` order differs from `devices` order] → prefer serial match; use index only as fallback, as the PRD requires; skip when neither matches.
- [Plant device name source] → entry title is already `plant.name` or fallback from Change 3; do not re-fetch plant in the sensor platform.
- [Staleness availability in tests] → compute fresh/stale epochs relative to current UTC time in test fixtures; do not hardcode an epoch that becomes stale.
- [Translation loading in tests] → tests look up entities by registry `unique_id`, not generated entity ids; translation keys are static UI strings verified by JSON validity and symmetric key structure.

## Migration Plan

Replaces the placeholder `sensor.py` hook and adds entity names to both translation files. No config-entry, coordinator, or API changes; rollback reverts `sensor.py`, the two translation files, and `tests/test_sensor.py`.

## Open Questions

None blocking. If a plant inverter has no serial and no indexed props entry, it is skipped; if it has no serial but an indexed props entry exists, `Inverter {index}` naming and index-based identifiers apply as defined in D4.
