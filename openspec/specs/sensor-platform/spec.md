# sensor-platform Specification

## Purpose

Native sensor entities for the Salicru Equinox integration. The platform exposes the PRD v1 plant and inverter power catalog with correct units, device classes, availability, devices, unique IDs, and bilingual entity names.

## Requirements

### Requirement: Fixed plant sensor catalog

The sensor platform SHALL expose exactly these fixed plant sensor keys: `plant_power`, `daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `self_consumption`, `grid_power`, `plant_demand`, `alarm_count`, `alarms`, `plant_status`, and `last_update`.

#### Scenario: Fixed sensors are created on setup

- **WHEN** a config entry is loaded with a valid coordinator snapshot
- **THEN** the platform adds all 12 fixed plant sensors

#### Scenario: No battery or unrelated entities are created

- **WHEN** the platform adds entities for a snapshot
- **THEN** no sensor exists for battery fields, lifetime totals, or unlisted API fields

### Requirement: Energy and power sensor metadata

Energy sensors (`daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `self_consumption`) SHALL use `device_class: energy`, `state_class: total_increasing`, explicit unit kWh, and suggested display precision 2.

#### Scenario: Energy metadata

- **WHEN** an energy sensor entity is inspected
- **THEN** its `device_class` is `energy`, its `state_class` is `total_increasing`, its unit is `kWh`, and its suggested display precision is 2

Power sensors (`plant_power`, `grid_power`, `plant_demand`) SHALL use `device_class: power`, `state_class: measurement`, explicit unit kW, and suggested display precision 3.

#### Scenario: Power metadata

- **WHEN** a plant power sensor entity is inspected
- **THEN** its `device_class` is `power`, its `state_class` is `measurement`, its unit is `kW`, and its suggested display precision is 3

### Requirement: Sensor values are exposed as-is

Measurement and energy sensors SHALL return the corresponding snapshot field unchanged, except `plant_power` which SHALL use `power_daily_generation` when present and otherwise sum non-null `inverters_props[].output_power` values.

#### Scenario: Direct value mapping

- **WHEN** the snapshot contains `daily_generation: 6.4` and `grid_power: -1.15`
- **THEN** the `daily_generation` state is 6.4 kWh and the `grid_power` state is -1.15 kW

#### Scenario: Plant power uses primary field

- **WHEN** the snapshot contains `power_daily_generation: 1.73` and `inverters_props` has `output_power: 1.73`
- **THEN** `plant_power` reports 1.73 kW without summing

#### Scenario: Plant power falls back to inverter sum

- **WHEN** `power_daily_generation` is null and `inverters_props` has non-null `output_power` values 1.0 and 2.0
- **THEN** `plant_power` reports 3.0 kW

#### Scenario: Plant power has no fallback values

- **WHEN** `power_daily_generation` is null and no `inverters_props[].output_power` is numeric
- **THEN** `plant_power` state is `unknown` while the sensor is available

#### Scenario: isUpdated false does not alter value mapping

- **WHEN** the payload reports `isUpdated: false` with a fresh timestamp and values
- **THEN** sensors keep showing the parsed API values

### Requirement: Diagnostic sensor formatting

`alarm_count` SHALL report `len(inverter_alarms)`; `alarms` SHALL report a JSON-encoded list of the alarm entries, or `unknown` when the list is empty; `plant_status` SHALL pass through the API string unchanged; `last_update` SHALL report the sample timestamp as a UTC-aware datetime.

#### Scenario: Alarms encoded and counted

- **WHEN** `inverter_alarms` is a non-empty list of alarm entries
- **THEN** `alarm_count` equals the list length and `alarms` state parses as the same JSON list

#### Scenario: Empty alarms render unknown

- **WHEN** `inverter_alarms` is empty
- **THEN** `alarm_count` is 0 and `alarms` state is `unknown`

#### Scenario: Plant status passes through

- **WHEN** the plant status is `NORMAL`, `WARNING`, or `OFFLINE`
- **THEN** `plant_status` reports that exact text without mapping

#### Scenario: Last update timestamp metadata

- **WHEN** the snapshot timestamp is a UTC-aware datetime
- **THEN** `last_update` reports that datetime with `device_class: timestamp`

### Requirement: Availability truth table

Every sensor SHALL be a `CoordinatorEntity` so a failed refresh makes all sensors unavailable. On a successful refresh, measurement/energy sensors and `last_update` SHALL be available only while `timestamp` exists and is not stale; diagnostic sensors SHALL remain available while the refresh succeeds.

#### Scenario: Failed refresh makes all sensors unavailable

- **WHEN** a coordinator refresh fails with `UpdateFailed`
- **THEN** every sensor state is `unavailable`

#### Scenario: Stale sample hides measurements and last update

- **WHEN** the snapshot timestamp is older than two hours
- **THEN** measurement/energy sensors and `last_update` are `unavailable` while `alarm_count`, `alarms`, and `plant_status` remain available

#### Scenario: Missing timestamp hides measurements

- **WHEN** the snapshot timestamp is `None`
- **THEN** measurement/energy sensors and `last_update` are `unavailable` and diagnostics remain available

#### Scenario: Fresh sample shows all sensors

- **WHEN** the snapshot timestamp is fresh
- **THEN** measurement/energy, diagnostic, and last-update sensors are available

### Requirement: Plant device registry and unique IDs

The platform SHALL register a plant device with identifiers `(DOMAIN, str(plant_id))`, name from the config entry title, manufacturer `Salicru`, model from `devices[0].inverters[0].model`, `sw_version` from `devices[0].firmware`, and serial from `devices[0].iotId` with fallback to `devices[0].inverters[0].sn` (omit serial when both are missing). Plant sensor unique IDs SHALL be `f"{plant_id}_{key}"`.

#### Scenario: Plant device metadata

- **WHEN** the plant payload contains device firmware, IoT ID, and inverter model
- **THEN** the plant device registry entry has manufacturer Salicru, that model, that firmware, and that IoT ID

#### Scenario: Serial fallback and omission

- **WHEN** `devices[0].iotId` is missing
- **THEN** the plant device serial uses `devices[0].inverters[0].sn`, and if that is also missing the serial field is omitted

#### Scenario: Plant sensor unique IDs

- **WHEN** a plant sensor for key `daily_generation` is registered for plant 123
- **THEN** its unique ID is `123_daily_generation`

### Requirement: Inverter power sensors and sub-devices

The platform SHALL create one `inverter_power` sensor per plant inverter matched to an `invertersProps[]` entry by equal `serialNumber`, falling back to the same index; inverters with no match at setup SHALL produce no sub-device and no sensor. The sensor SHALL use unit kW, `device_class: power`, `state_class: measurement`, precision 3, `unique_id` `f"{plant_id}_{sn}_inverter_power"`, and a `serialNumber` extra state attribute when matched.

#### Scenario: Inverter matched by serial number

- **WHEN** a plant inverter with serial `SN1` matches a props entry with `serialNumber: "SN1"` and `outputPower: 1.5`
- **THEN** an `inverter_power` sensor exists with unique ID `123_SN1_inverter_power` and state 1.5 kW

#### Scenario: Inverter matched by index fallback

- **WHEN** the inverter serial does not match any props entry but a props entry exists at the same index
- **THEN** the sensor is created from that indexed props entry

#### Scenario: Inverter with no match is skipped

- **WHEN** an inverter has no matching serialNumber and no props entry at its index
- **THEN** no sub-device and no inverter power sensor are created for it

#### Scenario: Inverter sub-device metadata

- **WHEN** an inverter matches a props entry
- **THEN** its sub-device has identifiers `(DOMAIN, f"{plant_id}_{sn}")`, `via_device` the plant device, model from `inverters[].model`, serial from `inverters[].sn`, and name `Inverter {sn}`

#### Scenario: Inverter missing serial uses index fallback

- **WHEN** an inverter has no serial and matches a props entry by index
- **THEN** its identity uses the index fallback and its name is `Inverter {index}`

#### Scenario: Inverter serialNumber attribute

- **WHEN** an inverter power sensor is inspected after a successful match
- **THEN** its `serialNumber` extra state attribute equals the matched props entry `serialNumber` value

#### Scenario: Inverter sensor after refresh without matching props

- **WHEN** a coordinator refresh produces `inverters_props` with no matching entry for an existing inverter sensor
- **THEN** the sensor remains available, reports `unknown`, and omits the `serialNumber` attribute

### Requirement: Entity names in English and Spanish

Entity translation keys SHALL be defined as `entity.sensor.<key>.name` for every sensor key in both `translations/en.json` and `translations/es.json` with matching key structure, so Home Assistant resolves each entity name.

#### Scenario: Both locale files define all sensor names

- **WHEN** the sensor translation files are inspected
- **THEN** each file contains `entity.sensor.<key>.name` entries for all 13 sensor keys with the same structure

#### Scenario: Entity names resolve from translations

- **WHEN** a config entry is loaded in English
- **THEN** each sensor's entity name resolves to its translated name such as `Plant power`, `Daily generation`, `Alarms`, or `Last update`
