## Why

The README "Energy panel setup" section predates the first real Home Assistant install (HA OS 2026.12.2). It only maps the energy sensors and says power sensors have no Energy panel slot, so users who follow it get a wrong **Now** tab: without grid and solar power sensors the panel shows consumption equal to solar production only, which looks like an integration bug. Users also need the home-meter recommendation, cost-tracking guidance, troubleshooting notes, and links to the Home Assistant Energy docs.

## What Changes

**README Energy panel setup**

- From: three-step mapping of `daily_generation`/`import_energy`/`export_energy` plus a note that kW power sensors have no Energy panel slot.
- To: UI-ordered subsections (grid connection, solar production, home consumption/home meter, optional cost tracking, after setup/troubleshooting) using the HA 2026.12 English field names with Spanish names in parentheses where useful, documenting power measurement (**Standard** with `grid_power`; `plant_power` for solar power), the `grid_power` sign convention, the Now-tab sanity check, home-meter caveats, placeholder-only cost tracking, and HA docs links.
- Reason: the Energy panel accepts power sensors and the Now tab depends on them; the old statement is wrong.
- Impact: documentation only; non-breaking.

**README entity tables and Spanish summary**

- From: `plant_power` and `grid_power` noted only as values with no Energy-panel role; Spanish summary maps only energy sensors.
- To: `plant_power` and `grid_power` marked as power-slot sensors; `daily_consumption`/`plant_demand` notes reference the optional home meter; Spanish summary includes the power-sensor mapping.
- Reason: keep the tables and translation summary consistent with the setup guide.
- Impact: documentation only; non-breaking.

**Specs**

- From: `release-docs` "README Energy panel setup" requirement saying power sensors have no slot.
- To: modified requirement with the new mappings and power-sensor guidance, plus added requirements for home consumption/cost tracking and setup troubleshooting.
- Reason: keep spec-to-README traceability.
- Impact: spec documentation only.

## Capabilities

### New Capabilities

None. The change fits the existing `release-docs` capability.

### Modified Capabilities

- `release-docs`: rewrites the "README Energy panel setup" requirement and adds requirements for power sensors/Now tab, home consumption/cost tracking, and setup troubleshooting.

## Impact

- **Modified**: `README.md`, `openspec/specs/release-docs/spec.md` (via delta spec at archive).
- **New**: none.
- **Dependencies**: none new; links only to existing Home Assistant documentation.
- **Constraints**: documentation only; no runtime, manifest, translation, changelog, or test changes; no user-specific tariffs, plant names, or invoices; screenshots skipped (optional).
