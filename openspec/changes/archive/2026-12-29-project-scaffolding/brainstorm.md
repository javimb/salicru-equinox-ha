## Context Sources

- `docs/PRD.md` — "Salicru Equinox for Home Assistant", rev. 2026-12-28, status "ready for implementation". Full spec with decisions D1–D12, API reference (§4), integration design (§5), entity table (§6), packaging and quality gates (§7), and measured night behaviour (§8).
- `docs/ROADMAP.md` — splits the PRD into 7 ordered OpenSpec changes. This change is **Change 1 — Project scaffolding & packaging**, the first and unblocked change.

## Design Summary

This change delivers the installable skeleton of the "Salicru Equinox" Home Assistant custom integration. It creates the `custom_components/salicru_equinox/` package layout (manifest, modules, translations, brand icon), the HACS/Marketplace metadata (`hacs.json`), the MIT licence, and the CI gates (hassfest + HACS validation). No API client or entities yet — those are later changes. The output must pass the two CI actions and be loadable by HACS from the UI.

The major delivery forks are already resolved in the PRD (D1, D2, D8, D10, D11); this brainstorm records them rather than re-opening them.

## Alternatives Considered

### Option A: Custom integration (`custom_components/`), distributed via HACS/Marketplace — CHOSEN
- **Approach**: A standard Home Assistant custom integration packaged under `custom_components/salicru_equinox/`, installed from the UI (Marketplace / HACS custom repository). It uses native entities. Distribution via a GitHub repository plus `hacs.json` metadata.
- **Pros**: Creates native entities with correct `device_class` / `state_class` (Energy dashboard works out of the box). Works on any HA install type. No MQTT broker, no add-on, no file copying. Matches D1 and D11.
- **Cons**: Requires the user to install via the Marketplace; a private cloud API underpins it (see D8 disclaimer). HACS/Marketplace validation gates must pass.
- **Why chosen**: Only this form can expose native Energy-dashboard entities while staying UI-only and broker-free (D1).

### Option B: Home Assistant add-on (Mosquitto + MQTT discovery)
- **Approach**: Ship a container add-on plus a Mosquitto broker (as done by the community add-on `aeespigares/salicru-equinox-ha`).
- **Pros**: Self-contained device-level deployment; historically proven by a community project.
- **Cons**: An add-on cannot create native entities — it can only push states over the REST API (no `device_class`/`state_class` semantics) or use MQTT Discovery. Needs a broker, which the PRD excludes. The reference community add-on publishes kWh sensors without `state_class`, so they cannot be used in the Energy dashboard.
- **Why not chosen**: MQTT is out of scope (PRD intro and D1); add-ons lose native entity semantics.

### Option C: Local Modbus RS485 direct polling
- **Approach**: Read the inverter registers over the local RS485/Modbus link, bypassing the cloud.
- **Pros**: Fully local, no cloud dependency, no account needed.
- **Cons**: The register map is not public, and the 24 h monitoring kit is already the bus master. Untested against the real device.
- **Why not chosen**: The PRD verified the local path will not work (D2); the cloud API provides everything the official app shows.

## Agreed Approach

Option A. Build the packaging skeleton exactly as the ROADMAP's Change 1 specifies, drawing on PRD §2, §5, §7 and decisions D1, D8, D10, D11:

- Create `custom_components/salicru_equinox/` with `manifest.json`, `const.py`, `__init__.py`, `config_flow.py`, `coordinator.py`, `api.py`, `sensor.py`, `binary_sensor.py`, `brand/icon.png`, `translations/en.json`, `translations/es.json`.
- `const.py`: `DOMAIN = "salicru_equinox"`, the two cloud endpoints, defaults (`POLL_INTERVAL = 300`, `MIN_POLL_INTERVAL = 60`, 2 h `STALE_THRESHOLD`), and a static `User-Agent`.
- `manifest.json` per PRD §7 (domain, name, `version: "1.0.0"`, `integration_type: "hub"`, `config_flow: true`, `iot_class: "cloud_polling"`, `categories: ["energy"]`, `connectivity: ["cloud"]`; no `author` key).
- `hacs.json`: `{"name": "Salicru Equinox", "homeassistant": "2026.11.0"}` (no `content_in_root`, no `render_readme`).
- `LICENSE` (MIT, human author) and `brand/icon.png` (simple sun, not the Salicru trademark logo).
- `.github/workflows/` with the hassfest and HACS/Marketplace validation actions.
- Skeleton `README.md` and empty translation stubs.

## Key Decisions

- Delivery method is a custom integration distributed through the Marketplace, not an add-on and not local Modbus (PRD D1, D2, D11).
- Domain `salicru_equinox`, name "Salicru Equinox", MIT licence, version `1.0.0`, no `author` key in the manifest (D10).
- Own sun icon, not the Salicru trademark logo, plus the unofficial/private-API disclaimer (D8).

## Open Questions

None. The PRD is marked "ready for implementation" and the ROADMAP defines Change 1's working items and acceptance criteria precisely.
