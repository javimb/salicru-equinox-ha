## Context

This change is **Change 1 — Project scaffolding & packaging** from `docs/ROADMAP.md`, the first of seven ordered changes for the "Salicru Equinox" Home Assistant custom integration. The integration is read-only: it reads data for a Salicru EQUINOX2 solar inverter from the EQUINOX cloud platform and exposes it as native HA entities. This change only delivers the installable skeleton — no API client, no entities, no coordinator.

Constraint: the package must be loadable as a custom integration from the UI (Marketplace / HACS custom repository), and its two CI gates (hassfest and HACS/Marketplace validation) must pass. Global constraints from the ROADMAP apply: domain `salicru_equinox`, package `custom_components/salicru_equinox/`, repo `salicru-equinox-ha`, MIT licence, version `1.0.0`, no `author` key in the manifest, English + Spanish translations.

## Goals / Non-Goals

**Goals:**

- Create the full `custom_components/salicru_equinox/` package layout with stub modules so HACS can discover a valid integration.
- Provide a correct `manifest.json` and `hacs.json` per PRD §7.
- Provide `const.py` with domain, endpoints, and defaults used by later changes.
- Add the two CI workflow gates (hassfest, HACS validation) and ensure they pass.
- Add the MIT `LICENSE` and a simple-sun `brand/icon.png` (not the Salicru trademark logo).

**Non-Goals:**

- No API client (Change 2), no config/reauth/options flows (Change 3), no coordinator (Change 4), no sensor/binary-sensor platforms (Changes 5–6), no full README or release (Change 7).
- No wiring of real logic in the stub modules; they are placeholders that later changes fill in.
- No tests beyond what the CI gates require.

## Decisions

- **Custom integration, not an add-on** (PRD D1): only `custom_components/` can create native entities with correct `device_class`/`state_class`. An add-on cannot, and MQTT is out of scope.
- **Cloud API as data source** (PRD D2): local Modbus RS485 will not work (register map not public; the 24 h kit is bus master). This change records the endpoint constants for that client.
- **`manifest.json` shape** (PRD §7): `domain: "salicru_equinox"`, `name: "Salicru Equinox"`, `version: "1.0.0"`, `integration_type: "hub"`, `config_flow: true`, `iot_class: "cloud_polling"`, `categories: ["energy"]`, `connectivity: ["cloud"]`; `requirements` only what HA does not ship (prefer none/stdlib). No `author` key — the human author goes in README/LICENSE, the handle in `codeowners`.
- **`hacs.json` shape** (PRD §7): `{"name": "Salicru Equinox", "homeassistant": "2026.11.0"}`; no `content_in_root`, no `render_readme` (no longer exists).
- **Own brand icon** (PRD D8): a simple sun, not the Salicru trademark logo; the unofficial/private-API disclaimer ships with the README in Change 7.
- **Distribution via GitHub repo + Marketplace URL** (PRD D11): UI-only install from day one; default-catalogue inclusion requested once stable.
- **Licence/ownership** (PRD D10): MIT, human author in README/LICENSE, `codeowners` = maintainer handle; code written from scratch (the community add-on has no licence — never copy it).

## Risks / Trade-offs

- **CI gates reject the packaging** (hassfest/HACS validation fail on a manifest key or missing translation) → pin the exact manifest/hacs key set from PRD §7 and keep translations stubbed with valid empty keys.
- **Using a private cloud API** is fragile and can break any time → out of scope for this packaging change; the disclaimer (D8) ships with the README in Change 7, and robustness lives in the API client change (Change 2).
- **Trademark risk** with the Salicru logo → use an original simple-sun icon, never the trademark.
- **Licence contamination** from the community add-on → write all code from scratch; the add-on has no licence and must not be copied.

## Migration Plan

None. This is a greenfield package skeleton with no existing users or data to migrate. Rollback is trivially deleting the new package directory and workflow files before merge.

## Open Questions

None. The PRD and ROADMAP fully specify this change; the remaining scope belongs to Changes 2–7.
