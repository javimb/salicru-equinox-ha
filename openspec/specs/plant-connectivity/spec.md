# plant-connectivity Specification

## Purpose

Native `plant_connected` binary sensor for the Salicru Equinox integration. It reports plant connectivity from sample freshness and device statuses, stays available with stale samples, and reuses the plant device and bilingual naming.

## Requirements

### Requirement: Plant connected state rule

The platform SHALL expose a `plant_connected` binary sensor with `device_class: connectivity`. It SHALL be `on` only when the snapshot timestamp exists and is not stale, `plant.devices` is non-empty, and every device has `status == "CONNECTED"`; in all other cases it SHALL be `off`.

#### Scenario: Fresh snapshot with all devices connected

- **WHEN** the snapshot timestamp is fresh and `plant.devices` has one or more devices all with `status: "CONNECTED"`
- **THEN** `plant_connected` state is `on`

#### Scenario: Multiple devices must all be connected

- **WHEN** the snapshot is fresh and one of two devices has a status other than `CONNECTED`
- **THEN** `plant_connected` state is `off`

#### Scenario: Empty or missing devices report off

- **WHEN** `plant.devices` is empty, null, or missing while the timestamp is fresh
- **THEN** `plant_connected` state is `off`

#### Scenario: Device with missing status reports off

- **WHEN** a device entry has no status or a non-`CONNECTED` status
- **THEN** `plant_connected` state is `off`

#### Scenario: Stale sample reports off while available

- **WHEN** the snapshot timestamp is older than two hours or is missing/null
- **THEN** `plant_connected` state is `off` and the entity remains available

#### Scenario: Night behaviour with plant warning

- **WHEN** the snapshot is fresh, `plant.status` is `WARNING`, the device status is `CONNECTED`, `hasHeartbeat` is true, and `inverterAlarms` is empty
- **THEN** `plant_connected` state is `on`

### Requirement: Plant connected availability

`plant_connected` SHALL be a `CoordinatorEntity` whose availability follows `coordinator.last_update_success`; it SHALL NOT become unavailable only because the sample is stale.

#### Scenario: Failed refresh makes it unavailable

- **WHEN** a coordinator refresh fails with `UpdateFailed`
- **THEN** `plant_connected` state is `unavailable`

#### Scenario: Stale success stays available

- **WHEN** the last refresh succeeded but the sample timestamp is stale
- **THEN** `plant_connected` is available

### Requirement: Plant connected identity and device

`plant_connected` SHALL belong to the plant device, use `unique_id` `f"{plant_id}_plant_connected"`, and reuse the plant `DeviceInfo` metadata from the sensor platform.

#### Scenario: Entity identity and device

- **WHEN** `plant_connected` is registered for plant 123
- **THEN** its unique ID is `123_plant_connected` and its entity is attached to the plant device identified by `(DOMAIN, "123")` with the plant model, firmware, and serial metadata

### Requirement: Plant connected translations

`plant_connected` SHALL define `entity.binary_sensor.plant_connected.name` in both `translations/en.json` and `translations/es.json` so Home Assistant resolves the entity name.

#### Scenario: Entity name resolves in English

- **WHEN** a config entry is loaded in English
- **THEN** `plant_connected` entity name resolves to `Plant connected`

#### Scenario: Spanish name is defined

- **WHEN** the Spanish translation file is inspected
- **THEN** `entity.binary_sensor.plant_connected.name` is `Planta conectada`
