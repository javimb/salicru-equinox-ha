# config-flows Specification

## Purpose

Provide the user-facing Home Assistant setup path for Salicru Equinox: a single-step config flow with connection validation, reauthentication for changed credentials, and an options flow for the polling interval, with stable unique IDs and translated UI strings.

## Requirements

### Requirement: User config flow with connection test

The integration SHALL provide a single-step user config flow with `email`, `password`, and `plant_id` fields. `plant_id` MUST be stripped of surrounding whitespace and validated as a positive integer. Before creating the config entry, the flow SHALL authenticate and verify the plant by calling `get_plant(plant_id)` and `get_real_time(plant_id)`.

#### Scenario: Valid credentials and plant create an entry
- **WHEN** the user submits an email, password, and positive plant ID that pass the connection test
- **THEN** the flow creates a config entry storing `email`, `password`, and the integer `plant_id`

#### Scenario: Plant ID whitespace is stripped
- **WHEN** the user submits `plant_id` as `" 123 "`
- **THEN** the flow stores `plant_id` as the integer `123` and tests plant `123`

#### Scenario: Invalid plant ID is rejected by the form schema
- **WHEN** the user submits a non-numeric, zero, or negative `plant_id`
- **THEN** the form schema rejects the input before any API call is made

#### Scenario: Connection test calls both endpoints
- **WHEN** the user submits a valid form
- **THEN** the flow calls `get_plant(plant_id)` and `get_real_time(plant_id)` using the submitted credentials before saving the entry

### Requirement: Config flow error mapping

The user config flow SHALL bound the connection test with a timeout, close the API client on every outcome, and map API failures to form errors without saving an entry: `SalicruAuthError` to `invalid_auth`, `SalicruPlantError` to `invalid_plant`, and `SalicruConnectionError` or a connection-test timeout (`TimeoutError`) to `cannot_connect`.

#### Scenario: Login failure
- **WHEN** the connection test raises `SalicruAuthError`
- **THEN** the flow re-shows the user form with base error `invalid_auth` and creates no entry

#### Scenario: Plant not accessible
- **WHEN** the connection test raises `SalicruPlantError`
- **THEN** the flow re-shows the user form with base error `invalid_plant` and creates no entry

#### Scenario: Network or server failure
- **WHEN** the connection test raises `SalicruConnectionError`
- **THEN** the flow re-shows the user form with base error `cannot_connect` and creates no entry

#### Scenario: Connection test timeout
- **WHEN** the connection test exceeds the configured timeout
- **THEN** the flow re-shows the user form with base error `cannot_connect`, creates no entry, and closes the API client

### Requirement: Config entry identity and title

The config flow SHALL set the config entry unique ID to `str(plant_id)` and SHALL prevent duplicate entries for the same plant. The entry title MUST be `plant.name` when that is a non-empty string, and MUST fall back to `Salicru Equinox {plant_id}` otherwise.

#### Scenario: Unique ID is the plant ID string
- **WHEN** a valid entry is created for plant `123`
- **THEN** the config entry unique ID is `"123"`

#### Scenario: Duplicate plant is aborted
- **WHEN** an entry with unique ID `"123"` already exists and the user submits plant `123` again
- **THEN** the flow aborts with `already_configured`

#### Scenario: Plant name is used as the title
- **WHEN** the plant response contains a non-empty `name`
- **THEN** the config entry title equals that name

#### Scenario: Missing plant name uses fallback title
- **WHEN** the plant response has a missing, null, or empty `name`
- **THEN** the config entry title is `Salicru Equinox {plant_id}`

### Requirement: Reauthentication flow

The integration SHALL provide a reauth flow with a `reauth_confirm` step that asks for `email` (prefilled from the existing entry) and `password`. On submit it SHALL validate the credentials against the existing plant, map API failures with the same error mapping as the user flow, and on success update the entry's email and password, schedule a reload, and abort with `reauth_successful`.

#### Scenario: Reauth form prefills email
- **WHEN** reauth starts for an entry whose email is `user@example.com`
- **THEN** the `reauth_confirm` form has a default value of `user@example.com` for `email`

#### Scenario: Successful reauth updates credentials
- **WHEN** the user submits valid email and password for the existing plant
- **THEN** the config entry data is updated with the new email and password, the entry reload is scheduled, and the flow aborts with `reauth_successful`

#### Scenario: Reauth failure keeps existing credentials
- **WHEN** the reauth connection test fails with an API error
- **THEN** the flow re-shows the form with the mapped error and does not change the config entry

### Requirement: Options flow for poll interval

The integration SHALL provide an options flow whose `init` step edits `poll_interval` in seconds with default `300` and minimum `60`. Values below 60 MUST be rejected with field error `invalid_poll_interval` and MUST NOT save options.

#### Scenario: Options form shows current interval
- **WHEN** the options flow opens for an entry without saved options
- **THEN** the form default for `poll_interval` is `300`

#### Scenario: Valid interval is saved
- **WHEN** the user submits `poll_interval` of `120`
- **THEN** the flow creates the options entry with `{"poll_interval": 120}`

#### Scenario: Interval below minimum is rejected
- **WHEN** the user submits `poll_interval` of `59`
- **THEN** the flow re-shows the options form with field error `invalid_poll_interval` and saves nothing

#### Scenario: Minimum interval is accepted
- **WHEN** the user submits `poll_interval` of `60`
- **THEN** the flow saves `{"poll_interval": 60}`

### Requirement: Flow translations in English and Spanish

The integration SHALL provide English and Spanish translations for the config, reauth, and options step titles, field labels, error strings (`invalid_auth`, `invalid_plant`, `cannot_connect`, `invalid_poll_interval`), and the `reauth_successful` abort reason.

#### Scenario: Both languages contain the flow strings
- **WHEN** `translations/en.json` and `translations/es.json` are loaded
- **THEN** each contains the config step labels, reauth step, error strings, abort reason, and options step/error strings
