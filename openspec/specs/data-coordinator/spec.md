# data-coordinator Specification

## Purpose

Provide the runtime data layer of the Salicru Equinox integration: a single all-or-nothing coordinated refresh of real-time and plant data, a defensively parsed snapshot with the 2 h staleness rule, authentication escalation for expired sessions, and config-entry setup/unload with options-driven polling.

## Requirements

### Requirement: All-or-nothing coordinated refresh

The integration SHALL provide `SalicruEquinoxCoordinator(DataUpdateCoordinator[SalicruEquinoxData])`. Each refresh MUST fetch `get_real_time(plant_id)` and `get_plant(plant_id)` with the same client/session. A successful refresh SHALL return a `SalicruEquinoxData` snapshot built from both payloads. If either request fails, the coordinator MUST raise `UpdateFailed` and MUST NOT replace the previous snapshot with partial data.

#### Scenario: Successful refresh fetches both endpoints
- **WHEN** the coordinator refreshes and both `get_real_time` and `get_plant` return payloads
- **THEN** it returns a snapshot containing parsed fields from both payloads using the entry's `plant_id`

#### Scenario: One endpoint fails after the other succeeds
- **WHEN** `get_real_time` succeeds and `get_plant` raises a connection or plant error
- **THEN** the refresh raises `UpdateFailed` and the coordinator keeps the previous successful snapshot

#### Scenario: Initial refresh failure has no partial data
- **WHEN** the first refresh fails on either endpoint
- **THEN** the coordinator has no snapshot data and reports a failed refresh

#### Scenario: Network and server errors do not escalate to reauth
- **WHEN** a refresh request raises `SalicruConnectionError` (network, timeout, or 5xx)
- **THEN** the coordinator raises `UpdateFailed` without calling `reauthenticate`

#### Scenario: Plant access errors do not escalate to reauth
- **WHEN** a refresh request raises `SalicruPlantError` (403 or 404)
- **THEN** the coordinator raises `UpdateFailed` without calling `reauthenticate`

### Requirement: Defensive snapshot scalar parsing

`SalicruEquinoxData` SHALL parse every scalar v1 source field defensively so missing, null, or malformed values never raise. Numeric fields MUST become finite floats or `None`. `timestamp` MUST be parsed from epoch milliseconds to a timezone-aware UTC `datetime` or `None`. `plant.status` MUST be a string or `None`. Non-dict payloads SHALL be treated as empty objects.

#### Scenario: Complete payloads are parsed
- **WHEN** the coordinator builds a snapshot from valid real-time and plant payloads
- **THEN** all numeric fields are populated as floats, `timestamp` is a timezone-aware UTC datetime, and `plant_status` is the plant status string

#### Scenario: Missing or null fields are safe
- **WHEN** real-time or plant payloads are missing keys or contain null values
- **THEN** the snapshot has `None` for missing scalars without raising

#### Scenario: Malformed scalar values are safe
- **WHEN** payloads are not objects or scalar fields have wrong types (for example a string timestamp, boolean number, or non-string status)
- **THEN** snapshot construction does not raise and normalizes invalid scalars to `None`

---

### Requirement: Defensive snapshot collection parsing

`SalicruEquinoxData` SHALL parse collection fields defensively without raising. `inverterAlarms` MUST become a list or `[]`. `errorMessages` MUST become a list from a list value as-is (copied) or by decoding a JSON-encoded string to a list, and `[]` otherwise. `plant.devices` and `realTime.invertersProps` MUST become lists of typed objects that preserve input positions, including placeholder entries for malformed items.

#### Scenario: Complete collections are parsed
- **WHEN** payloads contain alarms, error messages, devices with inverters, and inverter power props
- **THEN** the snapshot exposes the alarm list, decoded error-message list, device objects (iotId, status, firmware, inverter serial and model), and inverter power props (serialNumber, outputPower)

#### Scenario: Missing or non-list collections are safe
- **WHEN** `inverterAlarms`, `errorMessages`, `devices`, or `invertersProps` are missing or not lists
- **THEN** the corresponding snapshot collection is empty without raising

#### Scenario: Error messages are parsed defensively
- **WHEN** `errorMessages` is a list or a JSON-encoded string that decodes to a list
- **THEN** the snapshot contains a list copy of the value; when it is a non-list/non-string value, invalid JSON, or JSON that does not decode to a list, the snapshot contains `[]`

#### Scenario: Malformed collection items preserve positions
- **WHEN** `devices` or `invertersProps` contains non-dict items or nested inverters contain non-dict items
- **THEN** snapshot construction does not raise and inserts placeholder typed objects at the same positions

---

### Requirement: Two-hour staleness rule

`SalicruEquinoxData.is_stale(now=None)` SHALL return `True` when `timestamp` is missing/null, and otherwise `True` only when `now - timestamp > STALE_THRESHOLD` (2 hours). Timestamps that keep advancing across overnight samples MUST remain fresh.

#### Scenario: Missing timestamp is stale
- **WHEN** the snapshot has no timestamp
- **THEN** `is_stale` returns `True`

#### Scenario: Timestamp older than two hours is stale
- **WHEN** `now - timestamp` is greater than 2 hours
- **THEN** `is_stale` returns `True`

#### Scenario: Timestamp within two hours is fresh
- **WHEN** `now - timestamp` is less than or equal to 2 hours
- **THEN** `is_stale` returns `False`

#### Scenario: Overnight sample with advancing timestamp is fresh
- **WHEN** overnight snapshots carry timestamps that advance with the current time (for example 21:34, 23:30, 00:30, and 09:30)
- **THEN** each snapshot is not stale at its own time

### Requirement: Authentication escalation on 401

On a `SalicruAuthError` from a refresh request, the coordinator SHALL call `client.reauthenticate()` once. If re-authentication succeeds, the coordinator SHALL retry both GETs once. The coordinator MUST raise `ConfigEntryAuthFailed` only when re-authentication fails with `SalicruAuthError` (bad credentials or no `raw-token`). A connection error during re-authentication, a retry that still fails, and all other retry errors MUST raise `UpdateFailed` without a second re-authentication attempt.

#### Scenario: 401 recovers after one re-login and retry
- **WHEN** a refresh request returns 401 and `reauthenticate()` succeeds and the retried both-GET refresh succeeds
- **THEN** the coordinator returns the new snapshot after exactly one reauthentication call and one retry of both endpoints

#### Scenario: Re-login bad credentials raises auth failed
- **WHEN** a refresh request raises `SalicruAuthError` and `reauthenticate()` raises `SalicruAuthError`
- **THEN** the coordinator raises `ConfigEntryAuthFailed`

#### Scenario: Re-login network failure raises update failed
- **WHEN** a refresh request raises `SalicruAuthError` and `reauthenticate()` raises `SalicruConnectionError`
- **THEN** the coordinator raises `UpdateFailed` without raising `ConfigEntryAuthFailed`

#### Scenario: Retry after successful re-login still fails
- **WHEN** `reauthenticate()` succeeds but the retried refresh raises `SalicruAuthError`, `SalicruPlantError`, or `SalicruConnectionError`
- **THEN** the coordinator raises `UpdateFailed` and does not call `reauthenticate()` again

### Requirement: Config entry setup lifecycle

`async_setup_entry` SHALL create the coordinator with the entry's credentials and plant ID, run the first refresh, store the coordinator in `entry.runtime_data`, register an options update listener, and forward setup to the `sensor` and `binary_sensor` platforms. If the first refresh fails, setup MUST close the API client and shut down the coordinator before propagating the error.

#### Scenario: Setup loads the entry and forwards platforms
- **WHEN** a config entry is set up and the first refresh succeeds
- **THEN** the entry reaches the loaded state, `runtime_data` holds the coordinator with snapshot data, and `sensor` and `binary_sensor` platforms are forwarded

#### Scenario: Setup failure closes the client
- **WHEN** the first refresh fails with `ConfigEntryAuthFailed` or `UpdateFailed`
- **THEN** setup closes the API client, shuts down the coordinator, and propagates the setup error

---

### Requirement: Config entry unload lifecycle

`async_unload_entry` SHALL unload the forwarded platforms. When unloading succeeds, it MUST cancel the coordinator refresh timer and close the API client.

#### Scenario: Unload cancels polling and closes the client
- **WHEN** a loaded config entry is unloaded
- **THEN** the platforms are unloaded, the coordinator refresh timer is cancelled, and the API client is closed

---

### Requirement: Options-driven poll interval

The coordinator SHALL read `poll_interval` from entry options with default `300` seconds and MUST clamp the interval to at least `60` seconds, falling back to `300` for invalid values. When entry options change, the integration SHALL update `coordinator.update_interval` from the resolved interval and request a coordinator refresh.

#### Scenario: Default interval is five minutes
- **WHEN** the coordinator is created for an entry without a `poll_interval` option
- **THEN** its `update_interval` is 300 seconds

#### Scenario: Configured interval is applied
- **WHEN** the entry has `poll_interval` set to `120`
- **THEN** the coordinator's `update_interval` is 120 seconds

#### Scenario: Interval below minimum is clamped
- **WHEN** the entry has `poll_interval` below `60` or an invalid value is present
- **THEN** the coordinator uses `60` seconds for a numeric value below 60 and `300` seconds for an invalid value

#### Scenario: Options change updates interval and refreshes
- **WHEN** the entry's `poll_interval` option changes to `120`
- **THEN** the update listener sets `coordinator.update_interval` to 120 seconds and requests a coordinator refresh
