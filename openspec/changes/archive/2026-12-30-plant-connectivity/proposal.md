## Why

The sensor platform exposes plant measurements and diagnostics, but users still lack the PRD `plant_connected` connectivity entity that tells them at a glance whether the plant's devices are reporting. This change adds the binary sensor with the exact freshness/device-status truth table and bilingual name, completing the v1 entity catalog.

## What Changes

**Plant connected binary sensor**

- From: placeholder `binary_sensor.py` hook that adds no entities.
- To: one `PlantConnectedBinarySensor` (`device_class: connectivity`) on the plant device, `on` only when the snapshot timestamp is fresh, `plant.devices` is non-empty, and every device status is `CONNECTED`; otherwise `off`. Stale samples keep the entity available and report `off`; failed refreshes follow `CoordinatorEntity` availability.
- Reason: PRD §6/D6 connectivity semantics.
- Impact: non-breaking; `binary_sensor` platform starts adding the entity.

**Shared plant device helper**

- From: private `_plant_device_info` in `sensor.py`.
- To: public `plant_device_info` reused by both sensor and binary_sensor platforms.
- Reason: single source of truth for plant device metadata.
- Impact: internal refactor, no behavior change.

**Translations**

- From: no `entity.binary_sensor` names.
- To: nested `entity.binary_sensor.plant_connected.name` with English `Plant connected` and Spanish `Planta conectada`.
- Reason: PRD D9 bilingual UI.
- Impact: UI-only.

## Capabilities

### New Capabilities

- `plant-connectivity`: `plant_connected` binary sensor state rule, availability, unique ID, device reuse, and entity names.

### Modified Capabilities

None. Sensor, coordinator, and config-flow contracts are unchanged.

## Impact

- **Modified**: `custom_components/salicru_equinox/binary_sensor.py`, `sensor.py` (helper rename), `translations/en.json`, `translations/es.json`.
- **New**: `tests/test_binary_sensor.py`.
- **Dependencies**: none new; runtime `manifest.json` `requirements` stays `[]`.
- **Constraints**: read-only; expose API fields as-is; no battery entities; no secret logging.
