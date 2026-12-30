## Context Sources

- `docs/PRD.md` §5 (devices, unique_id scheme, sub-device matching), §6 (entity catalog, availability truth table, diagnostics, units/precision), §8 (night behaviour, as-is values), D4, D5, D6, D7, D9.
- `docs/ROADMAP.md` — Change 5 "Sensor platform (plant sensors + inverter power)" working items, acceptance criteria, and dependencies.
- `custom_components/salicru_equinox/coordinator.py` — `SalicruEquinoxData`, `SalicruDevice`, `SalicruInverter`, `SalicruInverterPower`, `is_stale()`.
- `custom_components/salicru_equinox/__init__.py` — entry setup stores the coordinator in `entry.runtime_data` and forwards to sensor/binary_sensor platforms.
- `custom_components/salicru_equinox/config_flow.py` — config entry title is `plant.name` with fallback `Salicru Equinox {plant_id}`.
- `openspec/specs/data-coordinator/spec.md` — snapshot model and staleness rule.

## Design Summary

Replace the placeholder `sensor.py` with native `SensorEntity` classes built on `CoordinatorEntity[SalicruEquinoxCoordinator]`. Twelve fixed plant sensors expose the measurement, energy, diagnostic, and last-update data from `SalicruEquinoxData`; one `inverter_power` sensor is created per matched inverter. All values come straight from API fields parsed by the coordinator; only `plant_power` uses the PRD-approved fallback (`sum(invertersProps[].outputPower)`) when `powerDailyGeneration` is missing. Availability implements the PRD truth table: every entity follows `coordinator.last_update_success`; measurement/energy sensors and `last_update` additionally become unavailable when the sample is stale; diagnostics stay available while refresh succeeds. Plant and inverter devices follow the PRD identifiers, serial/model/firmware rules, and name-derived-free `unique_id` scheme. Entity names use translation keys with English and Spanish entries.

## Alternatives Considered

### Option A: One sensor module with a shared base class and typed subclasses (Agreed)

- **Approach**: `sensor.py` defines `SalicruEquinoxSensor` (common device info, unique id, availability) and small subclasses/descriptors for each sensor key, plus pure helper functions for plant device info and inverter-to-props matching and a `build_entities` helper used by `async_setup_entry`.
- **Pros**: metadata and availability rules live in one place; unique_id and availability behavior is uniform; matching/device-info helpers are directly unit-testable.
- **Cons**: more classes in one module than a single generic descriptor table.
- **Why not chosen**: chosen — matches HA conventions and keeps the availability/unique-id rules centralized.

### Option B: Single generic `SalicruSensor` driven by a descriptor table

- **Approach**: a list of dataclass descriptors (`key`, source callable, unit, device classes, staleness-sensitive flag) creating generic sensor instances.
- **Pros**: less boilerplate; catalog visible in one table.
- **Cons**: dynamic attribute plumbing is harder to type and read; diagnostics need different formatting (JSON/unknown, timestamp) and per-inverter values need per-entity context; harder for HA tooling and reviewers to follow.
- **Why not chosen**: rejected because the availability and value rules already vary enough that explicit classes are clearer.

### Option C: Derive sensors dynamically from raw payload keys

- **Approach**: iterate parsed API fields and expose every field as a sensor.
- **Pros**: no per-key code; exposes future fields automatically.
- **Cons**: violates the PRD v1 entity list and no-battery/no-derived-fields constraints; wrong units/device classes; exposes diagnostic/irrelevant fields.
- **Why not chosen**: rejected — v1 entity catalog is fixed by the PRD.

## Agreed Approach

Option A. `sensor.py` exposes:

- `SalicruEquinoxSensor(CoordinatorEntity, SensorEntity)` base with derived `unique_id` (`f"{plant_id}_{key}"`), plant `DeviceInfo`, and overridable availability (`staleness_sensitive`).
- Fixed sensor classes for `plant_power`, `daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `self_consumption`, `grid_power`, `plant_demand`, `alarm_count`, `alarms`, `plant_status`, `last_update`.
- `SalicruInverterPowerSensor` with sub-device `DeviceInfo`, `unique_id` `f"{plant_id}_{sn}_inverter_power"` (index fallback when serial is missing), `serialNumber` extra attribute, and the same staleness availability as power sensors.
- Helpers: plant device info builder, flattened inverter list, inverter-to-`invertersProps` matcher (serialNumber then index fallback, skip if neither matches), and `build_entities(entry, data)` assembling the full list.
- `async_setup_entry` reads `entry.runtime_data` and calls `async_add_entities(build_entities(entry, coordinator.data))`.

Entity names use `_attr_translation_key` + `_attr_has_entity_name = True`; `translations/en.json` and `es.json` gain matching `entity.sensor` keys.

## Key Decisions

- `plant_power` uses `powerDailyGeneration` when present; only when it is `None` does it sum available `invertersProps[].outputPower` values (returns `None` if no numeric output power exists).
- All energy/power sensors are `staleness_sensitive`; diagnostics (`alarm_count`, `alarms`, `plant_status`) are not; `last_update` is staleness-sensitive per the PRD rule.
- `alarms` native value is `json.dumps(inverter_alarms, ensure_ascii=False)` when non-empty, else `None` (renders `unknown`); `alarm_count` is `len(inverter_alarms)`.
- `plant_status` passes through the API string as-is (`NORMAL`/`WARNING`/`OFFLINE`), never mapped.
- Inverter matching iterates plant inverters (flattened across `devices` in order): match `invertersProps[]` by equal `serialNumber` when the inverter has a serial, else fall back to the same index; if no props entry exists, create no sub-device and no sensor.
- Inverter sub-device identity uses `inv.sn` when present, otherwise index fallback `f"{plant_id}_{index}"` (name `Inverter {index}`); sensor `unique_id` uses `sn` when present, otherwise the same index fallback.
- Plant device name comes from `entry.title`; manufacturer is always `Salicru`; model/sw_version/serial are included only when the API provides them.
- No entity derives a different field from another except the PRD-mandated `plant_power` fallback; `isUpdated` false does not affect availability.

## Open Questions

None blocking. The exact translation strings are fixed in the plan so both locale files stay aligned.
