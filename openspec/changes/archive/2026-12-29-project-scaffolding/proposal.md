## Why

There is no official or installable community integration for Salicru solar inverters in Home Assistant today — only UPS integrations and one add-on that requires Mosquitto and publishes sensors without `state_class`. This change lays the installable, UI-only skeleton for a native "Salicru Equinox" custom integration, so its Energy-dashboard-ready sensors can be built on it. Starting with scaffolding lets the CI gates (hassfest + HACS validation) go green before any feature code exists.

## What Changes

**Custom-integration package**
- From: an empty repository with only planning documents.
- To: a `custom_components/salicru_equinox/` package with a valid `manifest.json`, stub modules (`const.py`, `__init__.py`, `config_flow.py`, `coordinator.py`, `api.py`, `sensor.py`, `binary_sensor.py`), translation files (`en.json`, `es.json`), and a brand icon.
- Reason: HACS and the Marketplace need a well-formed integration package to install from the UI.
- Impact: non-breaking; greenfield addition.

**Distribution metadata and licence**
- From: no packaging metadata.
- To: `hacs.json` (`{"name": "Salicru Equinox", "homeassistant": "2026.11.0"}`) and an MIT `LICENSE` with the human author.
- Reason: enables UI-only install (PRD D11) and clean ownership (PRD D10).
- Impact: non-breaking.

**CI quality gates**
- From: no CI.
- To: `.github/workflows/` with the hassfest action and the HACS/Marketplace validation action, both required to pass.
- Reason: packaging must be validated on every change.
- Impact: non-breaking.

## Capabilities

### New Capabilities

- `integration-packaging`: installable custom-integration skeleton — package layout, manifest and HACS metadata, MIT licence, brand icon, translation stubs, and the hassfest/HACS validation CI gates.

### Modified Capabilities

None. `openspec/specs/` is empty; this change introduces the first capability.

## Impact

- **New files**: `custom_components/salicru_equinox/**`, `hacs.json`, `LICENSE`, `.github/workflows/` (hassfest + HACS validation), skeleton `README.md`.
- **Repositories/metadata**: introduces domain `salicru_equinox`, version `1.0.0`, MIT licence, and `codeowners`.
- **No runtime behaviour**: modules are placeholders; API client, coordinator, and entity platforms arrive in Changes 2–6.
