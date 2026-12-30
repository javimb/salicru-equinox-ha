# release-docs Specification

## Purpose

Documentation and release requirements for the Salicru Equinox integration: complete English README with a short Spanish section, Energy panel setup, example automation, disclaimer, references, changelog, and a `1.0.0` release tag matching `manifest.json`.

## Requirements

### Requirement: README installation and configuration

`README.md` SHALL document Marketplace installation via the repository URL, UI configuration with email/password/Plant ID, how to find the Plant ID in `equinox.salicru.com/plant/<id>/measures`, the polling interval options (default 300 s, minimum 60 s), and reauthentication.

#### Scenario: User can install and configure from the README

- **WHEN** a user reads `README.md`
- **THEN** it states the Marketplace repository URL, the Add-integration steps, and where the Plant ID appears in the EQUINOX web URL

### Requirement: README monitoring scope and hardening

`README.md` SHALL state that the integration is read-only and for monitoring, not real-time control, that the cloud cadence is about 5 minutes, and that an optional dedicated EQUINOX account can be invited as `sharedUser`.

#### Scenario: Monitoring scope is explicit

- **WHEN** a user reads `README.md`
- **THEN** it contains the monitoring-not-real-time-control statement, the ~5-minute cloud cadence note, and the `sharedUser` hardening note

### Requirement: README Energy panel setup

`README.md` SHALL include a step-by-step Energy panel setup section mapping `daily_generation` to Solar production, `import_energy` to Grid consumption, and `export_energy` to Grid return, explaining that `daily_consumption` is not added because the panel computes consumption as solar + import − export, and noting that kW power sensors have no Energy panel slot.

#### Scenario: Sensor-to-slot mapping is explicit

- **WHEN** a user follows the Energy panel section
- **THEN** the README names where to open the Energy panel, the three required sensors and their slots, the double-counting reason to omit `daily_consumption`, and that power sensors are for cards/automations

### Requirement: README automation example

`README.md` SHALL include an example automation that alerts when `plant_power` is zero at midday while the sun is up.

#### Scenario: Automation example is present and usable

- **WHEN** a user copies the example automation
- **THEN** it checks a midday trigger, sun elevation, and plant power near zero, and creates a notification, with instructions to replace the illustrative entity ID

### Requirement: README disclaimer, references, and Spanish section

`README.md` SHALL contain the D8 disclaimer (unofficial, private web API, can break at any time, no affiliation), a references section per PRD §9, and a short Spanish section.

#### Scenario: Legal notice and references exist

- **WHEN** a user reads `README.md`
- **THEN** the disclaimer, references list, and Spanish section are present

### Requirement: Changelog

`CHANGELOG.md` SHALL contain a `1.0.0` entry dated 2026-12-30 summarizing the initial release.

#### Scenario: Changelog has the 1.0.0 entry

- **WHEN** `CHANGELOG.md` is inspected
- **THEN** a `[1.0.0] - 2026-12-30` section exists

### Requirement: Release version and tag

The release tag SHALL be `1.0.0` and match `manifest.json` `version`, with the full test suite and hassfest/HACS validation passing.

#### Scenario: Version matches tag

- **WHEN** the release is tagged
- **THEN** the tag is `1.0.0` and `custom_components/salicru_equinox/manifest.json` has `"version": "1.0.0"`
