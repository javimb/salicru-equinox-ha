## Context

Change 6 of 7 in `docs/ROADMAP.md`. Changes 1–5 provide the package, API client, config flows, coordinator snapshot, sensor catalog, plant device info, and translations structure. `binary_sensor.py` is still a placeholder returning `True`. `sensor.py` has `_plant_device_info(entry, data) -> DeviceInfo` used for all plant sensors.

## Goals / Non-Goals

**Goals:**

- Expose one `plant_connected` binary sensor with `device_class: connectivity` and the PRD truth table.
- Reuse the plant device info and unique ID scheme from Change 5.
- Add English and Spanish entity names.

**Non-Goals:**

- New sensors, coordinator fields, or parsing rules.
- Notification/automation logic or alert entities (PRD non-goal).
- Other binary sensors.

## Decisions

### D1 — Plant connected state rule

`is_on` computes:

1. `data = self.coordinator.data`; if `data is None` → `False`.
2. If `data.is_stale()` → `False` (missing/null timestamp counts as stale).
3. If not `data.devices` → `False`.
4. Return `all(device.status == "CONNECTED" for device in data.devices)`.

`plant.status` and `hasHeartbeat` are not consulted. `plant.status == "WARNING"` with connected devices and a fresh timestamp stays `on` (§8 night behaviour). `isUpdated: false` has no effect.

### D2 — Availability

The binary sensor inherits `CoordinatorEntity.available`, which follows `coordinator.last_update_success`. It must NOT apply the sensor staleness rule to `available`: a stale sample keeps the entity available and reports `off`; a failed refresh makes it `unavailable`.

### D3 — Entity, device info, unique ID, and setup

`binary_sensor.py` defines:

- `PlantConnectedBinarySensor(CoordinatorEntity[SalicruEquinoxCoordinator], BinarySensorEntity)`
  - `_attr_has_entity_name = True`
  - `_attr_translation_key = "plant_connected"`
  - `_attr_device_class = BinarySensorDeviceClass.CONNECTIVITY`
  - `_attr_unique_id = f"{self.coordinator.plant_id}_plant_connected"`
  - `_attr_device_info = plant_device_info(coordinator.entry, coordinator.data)`
  - `is_on` per D1; no extra state attributes.
- `async_setup_entry(hass, entry, async_add_entities) -> None`
  - `coordinator = entry.runtime_data`
  - if `coordinator.data is not None`: `async_add_entities([PlantConnectedBinarySensor(coordinator)])`.

Reuse the plant device info helper: rename `_plant_device_info` in `sensor.py` to public `plant_device_info(entry, data)` (same signature and behavior), update its use in `SalicruEquinoxSensor`, and import it in `binary_sensor.py`. No other sensor behavior changes.

The plant device registry entry is created by the sensor platform (Change 5) or, if no sensors exist, by this binary sensor's `device_info`; identifiers remain `{(DOMAIN, str(plant_id))}`.

### D4 — Translations

Add nested `entity.binary_sensor.plant_connected.name`:

- `en.json`: `"Plant connected"`
- `es.json`: `"Planta conectada"`

Keep existing `entity.sensor` and `config`/`options` blocks unchanged and identical key structure across locales.

### D5 — Test strategy

New `tests/test_binary_sensor.py` with `pytestmark = pytest.mark.usefixtures("enable_custom_integrations")`, sanitised payloads, the existing FakeClient/MockConfigEntry setup pattern (title `"Home Plant"`, plant id `123`), entity lookup via entity registry `async_get_entity_id("binary_sensor", DOMAIN, "123_plant_connected")`, and entry unload per test. Coverage:

- `on` when fresh timestamp, non-empty devices, every device `status == "CONNECTED"` (including multiple devices).
- `off` when any device status differs (e.g. `DISCONNECTED`/`OFFLINE`) or is missing.
- `off` when devices are empty, missing, or null.
- `off` but still available when timestamp is stale (older than 2 h) or missing/null.
- `unavailable` after a failed refresh.
- Night/§8 scenario: `plant.status: WARNING`, device `CONNECTED` with `hasHeartbeat: true`, `inverterAlarms: []`, fresh timestamp → state `on`.
- Metadata: `device_class: connectivity`, unique ID `123_plant_connected`, entity belongs to plant device `(DOMAIN, "123")` with plant `DeviceInfo` metadata.
- Translation resolution: entity name resolves to `"Plant connected"` in English (proves nested `.name` shape).

## Risks / Trade-offs

- [Stale boundary changes only at refresh] → availability/state re-evaluates each time HA reads state after coordinator updates; same pattern as sensors.
- [No devices in plant payload] → state `off`, which the PRD explicitly requires.
- [Shared helper rename] → update `sensor.py` usage and run full sensor suite; tests access helper only through entities.

## Migration Plan

Replaces placeholder `binary_sensor.py`; adds `entity.binary_sensor` translations; renames a private helper in `sensor.py` with no behavior change. Rollback reverts `binary_sensor.py`, `sensor.py` rename, translations, and the new test file.

## Open Questions

None blocking.
