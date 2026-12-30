## Context Sources

- `docs/PRD.md` §5 (`binary_sensor.py`, devices), §6 (`plant_connected` row + availability truth table), §8 (night behaviour: devices stay `CONNECTED`, `hasHeartbeat` true, `inverterAlarms` empty, `plant.status` may be `WARNING`), D6, D7, D9.
- `docs/ROADMAP.md` — Change 6 "Binary sensor (plant connected)" working items, acceptance criteria, and dependency on Change 5.
- `custom_components/salicru_equinox/sensor.py` — `_plant_device_info`, base sensor patterns, platform setup style.
- `custom_components/salicru_equinox/binary_sensor.py` — placeholder hook returning `True`.
- `openspec/specs/sensor-platform/spec.md` — plant device info, unique ID scheme, availability conventions.
- `openspec/specs/data-coordinator/spec.md` — snapshot model, `is_stale()`, parse of `devices[].status`.

## Design Summary

Replace the placeholder `binary_sensor.py` with one `PlantConnectedBinarySensor` based on `CoordinatorEntity[SalicruEquinoxCoordinator]` and `BinarySensorEntity`. Its state is `on` only when the snapshot timestamp is fresh, `plant.devices` is non-empty, and every device has `status == "CONNECTED"`; otherwise it is `off`. It stays available with a stale sample (reporting `off`) and follows the coordinator's `last_update_success` for failed refreshes, so it becomes unavailable then, matching the PRD truth table. It reuses the plant `DeviceInfo` helper from the sensor platform and uses unique ID `f"{plant_id}_plant_connected"` with `device_class: connectivity`. English and Spanish entity names are added to the translation files.

## Alternatives Considered

### Option A: Single CoordinatorEntity binary sensor with state computed from the snapshot (Agreed)

- **Approach**: `PlantConnectedBinarySensor` exposes `is_on` computed from `coordinator.data` on every access; base `CoordinatorEntity.available` handles failed refreshes, and staleness is evaluated only inside `is_on` (never in `available`).
- **Pros**: exact match to the PRD truth table; live state after refresh; no custom availability logic; reuses the sensor platform's plant device helper.
- **Cons**: none significant.
- **Why not chosen**: chosen — smallest and clearest implementation.

### Option B: Binary sensor with custom availability mirroring sensor staleness

- **Approach**: make `available` false when stale, like measurement sensors.
- **Pros**: consistent with sensor availability.
- **Cons**: violates the explicit PRD rule that `plant_connected` must stay available when stale and report `off` instead.
- **Why not chosen**: rejected — contradicts PRD §6/D6.

### Option C: Drive connectivity from `plant.status` or `hasHeartbeat`

- **Approach**: set `on` when `plant.status == NORMAL` or `hasHeartbeat` is true.
- **Pros**: uses an existing field.
- **Cons**: PRD defines connectivity strictly from `devices[].status == "CONNECTED"` plus freshness; `plant.status` becomes `WARNING` after sunset while devices remain connected; `hasHeartbeat` is not in the parsed snapshot.
- **Why not chosen**: rejected — wrong source of truth.

## Agreed Approach

Option A. `sensor.py` exposes a public `plant_device_info(entry, data)` helper (renamed from `_plant_device_info` with no behavior change). `binary_sensor.py` defines `PlantConnectedBinarySensor(CoordinatorEntity, BinarySensorEntity)` with `_attr_has_entity_name = True`, `_attr_translation_key = "plant_connected"`, `_attr_device_class = BinarySensorDeviceClass.CONNECTIVITY`, unique ID `f"{plant_id}_plant_connected"`, plant device info, `available` inherited from `CoordinatorEntity`, and `is_on` implementing the freshness + non-empty devices + all statuses CONNECTED rule. `async_setup_entry` adds the entity from `entry.runtime_data` when data exists and returns `None`.

## Key Decisions

- `plant_connected` availability follows only `coordinator.last_update_success`: failed refresh → `unavailable`; stale sample → stays available with state `off`.
- Missing/null timestamp is stale, so state is `off` (still available).
- Missing/null/empty `plant.devices` → `off`.
- Any device whose `status` is not exactly `"CONNECTED"` (including `None`/missing) → `off`.
- `plant.status == "WARNING"` after sunset does not make the sensor `off` when devices remain `CONNECTED` and the timestamp is fresh (§8).
- Unique ID is `f"{plant_id}_plant_connected"`; entity translation key is `plant_connected`.
- Entity names: en `Plant connected`, es `Planta conectada`, nested as `entity.binary_sensor.plant_connected.name`.

## Open Questions

None blocking.
