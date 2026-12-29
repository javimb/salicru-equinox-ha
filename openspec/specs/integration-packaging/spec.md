# integration-packaging Specification

## Purpose

This capability delivers the installable, UI-only skeleton of the "Salicru Equinox" Home Assistant custom integration so that the Marketplace and HACS can discover and install it, and so the packaging CI gates pass before any feature code exists.

## Requirements

### Requirement: Loadable integration package

The repository SHALL provide a `custom_components/salicru_equinox/` package containing the stub modules required for Home Assistant to load the integration: `const.py`, `__init__.py`, `config_flow.py`, `coordinator.py`, `api.py`, `sensor.py`, and `binary_sensor.py`.

#### Scenario: Integration is discoverable
- **WHEN** the package is present at `custom_components/salicru_equinox/`
- **THEN** the Marketplace and HACS can discover and install the `salicru_equinox` integration from the UI

#### Scenario: Stub modules exist
- **WHEN** a later change (Changes 2–6) needs to fill in runtime logic
- **THEN** a placeholder module already exists for the API client, config flow, coordinator, and each entity platform

### Requirement: Manifest metadata

The `custom_components/salicru_equinox/manifest.json` file SHALL declare `domain` as `salicru_equinox`, `name` as `Salicru Equinox`, `version` as `1.0.0`, `integration_type` as `hub`, `config_flow` as `true`, `iot_class` as `cloud_polling`, `categories` as `["energy"]`, and `connectivity` as `["cloud"]`. The manifest SHALL NOT contain an `author` key, and `requirements` SHALL list only dependencies that Home Assistant does not already ship.

#### Scenario: Marketplaces read the manifest
- **WHEN** the integration is loaded by HACS or the Marketplace
- **THEN** the domain, name, version, and integration type are read successfully from `manifest.json`

#### Scenario: No author key
- **WHEN** the manifest is validated by hassfest
- **THEN** the `author` key is absent, and no validation error is raised for author attribution

### Requirement: HACS metadata

The repository SHALL provide a root-level `hacs.json` file containing exactly `{"name": "Salicru Equinox", "homeassistant": "2026.11.0"}`. It SHALL NOT include a `content_in_root` key or a `render_readme` key.

#### Scenario: UI-only install
- **WHEN** a user adds the repository as a HACS custom repository
- **THEN** the integration is installable from the UI using the metadata in `hacs.json`

### Requirement: Translation stubs

The package SHALL provide Home Assistant translation files in English (`translations/en.json`) and Spanish (`translations/es.json`), each with minimal config-flow and options-flow step content (`config.step.user` and `options.step.init`) plus an empty `entity` section.

#### Scenario: Translations validate
- **WHEN** hassfest validates the translation files
- **THEN** both `en.json` and `es.json` pass with no missing-key errors

### Requirement: Brand icon and licence

The package SHALL provide a `brand/icon.png` that is an original simple-sun graphic (not the Salicru trademark logo), and the repository SHALL provide a root-level `LICENSE` file using the MIT licence with the human author attributed. The repository SHALL also provide an `OWNERS` or CODEOWNERS entry naming the maintainer handle.

#### Scenario: Ownership is unambiguous
- **WHEN** a consumer or reviewer inspects the repository
- **THEN** the MIT licence names the human author and the codeowners file names the maintainer handle

#### Scenario: No trademark logo
- **WHEN** the brand icon is displayed
- **THEN** the icon is an original simple sun and does not reproduce the Salicru trademark

### Requirement: CI validation gates

The repository SHALL provide GitHub Actions workflows under `.github/workflows/` that run the hassfest validation action and the HACS/Marketplace validation action, and both workflows MUST be required to pass on every change.

#### Scenario: Packaging is validated on every change
- **WHEN** a pull request is opened or updated
- **THEN** both the hassfest workflow and the HACS/Marketplace validation workflow run and must pass before merge
