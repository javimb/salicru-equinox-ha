## Why

The coordinator now produces a reliable, defensively parsed snapshot, but `sensor.py` is still a placeholder, so users see no plant data or Energy-dashboard sensors. This change turns that snapshot into the v1 sensor catalog with correct units, device classes, availability, devices, and unique IDs so the integration is useful and Energy-dashboard compatible out of the box.

## What Changes

**Sensor platform**

- From: placeholder `sensor.py` hook that adds no entities.
- To: a native sensor platform exposing 12 fixed plant sensors (`plant_power`, `daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `self_consumption`, `grid_power`, `plant_demand`, `alarm_count`, `alarms`, `plant_status`, `last_update`) plus one `inverter_power` sensor per matched inverter, with PRD units, `device_class`, `state_class`, display precision, diagnostic category, and staleness-aware availability.
- Reason: deliver the PRD §6 entity catalog and Energy-dashboard semantics.
- Impact: non-breaking; `sensor` platform starts adding entities.

**Devices and unique IDs**

- From: no device registry entries.
- To: one plant device (`(DOMAIN, str(plant_id))`) with manufacturer/model/firmware/serial from the plant payload, plus per-inverter sub-devices (`via_device` plant) matched to `invertersProps[]` by serial number with index fallback; unique IDs follow `f"{plant_id}_{key}"` and `f"{plant_id}_{sn}_inverter_power"`.
- Reason: stable entity identity and grouped devices; never name-derived IDs.
- Impact: non-breaking; new device registry entries on next setup.

**Entity translations**

- From: `entity` sections are empty.
- To: English and Spanish entity names for all sensor keys.
- Reason: PRD D9 bilingual UI.
- Impact: UI-only.

## Capabilities

### New Capabilities

- `sensor-platform`: plant and inverter sensor catalog, values, availability truth table, device registry and unique ID model, and entity names.

### Modified Capabilities

None. Coordinator, API, and config-flow contracts are unchanged.

## Impact

- **Modified**: `custom_components/salicru_equinox/sensor.py`, `translations/en.json`, `translations/es.json`.
- **New**: `tests/test_sensor.py`.
- **Dependencies**: none new; runtime `manifest.json` `requirements` stays `[]`.
- **Constraints**: read-only; expose API fields as-is (only the PRD-mandated `plant_power` fallback); no battery entities; no secret logging.
