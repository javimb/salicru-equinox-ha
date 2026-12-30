## Context Sources

- GitHub issue #14 — "docs: expand Energy panel setup (power sensors, Now tab, home meter, cost tracking)" with acceptance criteria, exact HA 2026.12 UI field names, a real-install walkthrough (HA OS 2026.12.2), and reference links.
- `README.md` — current "Energy panel setup" section (lines 136–149), entity tables (lines 99–115), and Spanish summary (lines 204–217). The old section omits power sensors and claims power sensors "have no slot in the Energy panel".
- `openspec/specs/release-docs/spec.md` — existing "README Energy panel setup" requirement plus title/author/badge/visual-structure requirements.
- `docs/PRD.md` — D5 and §8 pre-install notes (Power sensors have no slot; night behaviour; net arithmetic identity). Issue #14 supersedes the power-sensor claim with real-install observations.
- Home Assistant docs links referenced by the issue: `https://www.home-assistant.io/docs/energy/` and `https://www.home-assistant.io/docs/energy/home-consumption/` (both verified HTTP 200).
- Read-only integration sensors: `plant_power`, `grid_power`, `plant_demand`, `daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `inverter_power` (per inverter). No runtime changes are requested.

## Design Summary

Rewrite the `README.md` "Energy panel setup" section as a step-by-step guide in Home Assistant 2026.12 UI order, using the exact English field names (with Spanish names in parentheses where useful):

1. **Grid connection** — Grid consumption → Import energy (`import_energy`); Return to grid → Export energy (`export_energy`); Power measurement type → **Standard** with Grid power (`grid_power`); explain the signed convention (positive = importing, negative = exporting; not Inverted/Two sensors) and the "No power sensor" Now-tab failure mode.
2. **Solar production** — Solar production energy → Daily generation (`daily_generation`); Solar production power → Plant power (`plant_power`, optional but needed for the Now/live views; Inverter power is per inverter); Solar production forecast left empty.
3. **Home consumption (HA 2026.11+)** — recommend not adding the home meter; explain why and give the raw `daily_consumption` / `plant_demand` option with caveats.
4. **Cost tracking (optional)** — fixed price per kWh for grid consumption, export compensation fixed price for return to grid, placeholder values only, no price sensor, one fixed price per sensor, time-of-use needs a separate price sensor (out of scope).
5. **After setup / troubleshooting** — statistics start at sensor add with no backfill; Now-tab sanity check `solar + grid = consumption`; check the Salicru app "Updated at" timestamp before suspecting the integration; night `plant_status` WARNING and midnight counter resets.

Also: replace the "Power sensors have no slot" sentence, update entity-table notes so `plant_power` and `grid_power` are marked as Energy-panel power-slot sensors (and `daily_consumption`/`plant_demand` as optional home-meter sources), update the compact Spanish summary, add links to the HA Energy and Home consumption docs, and update the `release-docs` delta spec. Screenshots are optional in the issue and skipped.

## Alternatives Considered

### Option A: Expand the README section in place and update surrounding notes + spec delta (Agreed)

- **Approach**: Rewrite the existing "Energy panel setup" section into four numbered subsections plus troubleshooting, update entity-table notes and the Spanish summary, and modify/add `release-docs` requirements to keep traceability.
- **Pros**: Keeps the setup guide where readers and the Marketplace already look; fixes all outdated claims in one place; no new files or binary assets; docs-only and easily reversible.
- **Cons**: The section becomes longer; tables/bullets are needed to stay scannable.
- **Why not chosen**: chosen.

### Option B: Minimal patch — replace the "no slot" sentence and append a few bullets

- **Approach**: Keep the existing three-step list, delete the power-sensor claim, and append the missing power/home-meter/cost notes as prose.
- **Pros**: Smallest diff.
- **Cons**: Leaves the guide out of sync with the real HA 2026.12 add-grid/add-solar dialogs and mixes scattered notes; misses the acceptance criterion for sections 1–4.
- **Why not chosen**: rejected — does not meet the issue's rewrite scope.

### Option C: Move the detailed setup into a separate `docs/energy-panel.md` page linked from README

- **Approach**: Keep a short pointer in README and host the full guide, screenshots, and troubleshooting in a standalone docs page.
- **Pros**: More room for long-form content and future screenshots.
- **Cons**: Splits the primary setup documentation; Marketplace/HACS render the README as the main entry point; extra maintenance and cross-file drift risk.
- **Why not chosen**: rejected — the README is the primary setup doc and the issue asks to rewrite its section.

## Agreed Approach

Option A. Rewrite the `README.md` "Energy panel setup" section in place as four UI-ordered subsections plus an "After setup / troubleshooting" subsection, using the exact HA 2026.12 English field names with Spanish names in parentheses where useful. Replace the outdated "no slot" claim, update entity-table notes and the Spanish summary, link the HA Energy and Home consumption docs, and modify/add `release-docs` delta requirements. Documentation only; no runtime code, manifest, translations, changelog, or tests change.

## Key Decisions

- **Section order follows the HA UI**: Grid connection → Solar production → Home consumption (home meter) → Cost tracking (optional) → After setup / troubleshooting.
- **Power measurement type**: **Standard** with `Grid power` (`grid_power`); document `grid_power` as one signed sensor (positive = importing, negative = exporting) and warn against **Inverted** / **Two sensors**.
- **Solar power slot**: `Plant power` (`plant_power`); note `Inverter power` is per inverter and that `Solar production forecast` stays empty.
- **No power sensor warning**: the Now tab then shows consumption = solar production only (example: solar 310 W → Consumption 310 W while importing 740 W).
- **Home meter**: recommend not adding it; document the raw Salicru option (`daily_consumption` energy, `plant_demand` power) with its daily reset and after-sunset caveats.
- **Cost tracking**: optional; placeholders only (`0.XX €/kWh`-style), no user-specific tariffs/plant names/invoices; no price sensor; one fixed price per sensor; time-of-use needs a separate price sensor (out of scope).
- **Entity tables**: mark `plant_power` and `grid_power` as power-slot sensors; update `daily_consumption`/`plant_demand` notes; remove the "no slot" statement.
- **Spanish summary**: keep it short but include the power-sensor mapping.
- **Screenshots**: skipped (optional in issue, no screenshot assets/tooling in repo, README stays text/Mermaid).
- **Docs links**: `https://www.home-assistant.io/docs/energy/` and `https://www.home-assistant.io/docs/energy/home-consumption/`.
- **Spec**: modify the existing `release-docs` "README Energy panel setup" requirement and add focused requirements for Now tab/power sensors, home consumption/cost tracking, and troubleshooting.
- **Historical docs**: leave `docs/PRD.md` and `docs/ROADMAP.md` untouched; they predate the real install and the issue scopes the change to README plus spec delta.

## Open Questions

None blocking; resolution happens autonomously under `/sdd/batch` with decisions recorded in `openspec/batches/2026-12-30-energy-panel-setup-docs.md`.
