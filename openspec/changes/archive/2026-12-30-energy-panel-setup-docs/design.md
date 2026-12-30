## Context

The `release-docs` change wrote a three-step "Energy panel setup" section before the first real Home Assistant install. That section maps only the energy sensors (`daily_generation`, `import_energy`, `export_energy`) and states that kW power sensors have **no slot** in the Energy panel. On HA OS 2026.12.2 the grid and solar sources accept **power sensors** under power measurement settings; without them the Energy **Now** tab computes consumption as solar production only, which looks like an integration bug. Issue #14 records the real-install steps, the home meter (HA ≥ 2026.11) caveat, optional cost tracking, troubleshooting notes, and the exact HA 2026.12 English UI field names. The integration remains read-only and exports no forecast or price sensor.

## Goals / Non-Goals

**Goals:**

- Rewrite the `README.md` "Energy panel setup" section with UI-ordered subsections: Grid connection, Solar production, Home consumption (home meter), Cost tracking (optional), and After setup / troubleshooting.
- Use the HA 2026.12 English UI field names with Spanish UI names in parentheses where useful.
- Document power measurement: Grid power = **Standard** with `grid_power`; Solar production power = `plant_power`; explain `grid_power`'s sign convention and warn against Inverted/Two sensors.
- Replace the outdated "Power sensors have no slot" sentence; mark `plant_power` and `grid_power` as power-slot sensors in the entity tables.
- Add the Now-tab requirement for power sensors, the no-power-sensor failure example, and the `solar + grid = consumption` sanity check.
- Document the home meter recommendation/caveats and cost tracking with placeholders only; link the HA Energy and Home consumption docs.
- Update the compact Spanish summary and the `release-docs` delta spec.

**Non-Goals:**

- Runtime code, entity, coordinator, translation, manifest, or changelog changes.
- Screenshots or binary image assets (optional in the issue; skipped).
- Concrete tariffs, plant names, invoices, or other user-specific data in examples.
- Per-hour or P1/P2/P3 time-of-use price sensors/helpers (out of scope in the issue).
- Editing historical `docs/PRD.md` / `docs/ROADMAP.md`.
- Tests that pin README text, or a full Spanish translation rewrite.

## Decisions

### D1 — README Energy panel setup structure

Replace the current section with:

1. **Grid connection** (Settings → Dashboards → Energy → add grid connection):
   - Grid consumption → **Import energy** (`import_energy`)
   - Return to grid → **Export energy** (`export_energy`)
   - Power measurement type → **Standard**, sensor **Grid power** (`grid_power`)
   - Notes: single signed sensor (positive = importing, negative = exporting), HA Standard convention; do not use Inverted or Two sensors. With **No power sensor**, the Now tab shows consumption = solar production only (example: solar 310 W → Consumption 310 W while importing 740 W). Display name is user preference (inherits the energy sensor name by default).
2. **Solar production** (Add solar production):
   - Solar production energy → **Daily generation** (`daily_generation`)
   - Solar production power → **Plant power** (`plant_power`) — optional but needed for Now/live views; **Inverter power** is per inverter
   - Solar production forecast → leave empty (integration provides no forecast)
3. **Home consumption / home meter (HA ≥ 2026.11)**:
   - "Home consumption" → "Add home meter" (ES: «Añadir contador doméstico»). Recommendation: do not add it; the panel already computes home consumption as solar + grid (− export), and in the sample `dailyConsumption` equals `importEnergy` + self-consumption.
   - Raw Salicru option if wanted: energy = **Daily consumption** (`daily_consumption`), power = **Plant demand** (`plant_demand`). Caveats: resets daily; after sunset the cloud `dailyConsumption` stops matching `importEnergy` + `selfConsumption` (observed `selfConsumption` reports 0 and sub-identities break; net identity `exportEnergy − importEnergy = dailyGeneration − dailyConsumption` still holds).
4. **Cost tracking (optional — no price data from the integration)**:
   - Grid consumption → cost tracking → fixed price per kWh (user's own tariff; for a 3-period 2.0TD tariff, weighted average of P1/P2/P3 energy prices, VAT included) — placeholder values only.
   - Return to grid → export compensation → fixed price per kWh of the user's compensation, if any.
   - No price sensor is exported: API `price`/`paidPrice` are app defaults, not the contracted tariff.
   - HA accepts one fixed price per sensor; per-hour/time-of-use pricing needs a separate price sensor (out of scope).
5. **After setup / troubleshooting**:
   - Statistics start when sensors are added; no backfill.
   - Now tab (ES: «Ahora») computes consumption = solar + grid (signed); sanity check `solar + grid = consumption` (e.g. 310 W solar, −100 W grid → 210 W consumption).
   - Official Salicru app shows "Updated at" and refreshes every few minutes; check that timestamp before suspecting the integration.
   - At night `plant_status` may show `WARNING` while everything else keeps reporting; daily counters reset at midnight and HA handles `total_increasing` resets.

Use tables or compact bullet lists to keep the longer section scannable; preserve the entity IDs note. Add links to HA Energy (`https://www.home-assistant.io/docs/energy/`) and Home consumption (`https://www.home-assistant.io/docs/energy/home-consumption/`).

Alternatives rejected: minimal patch keeping the three-step list and appending scattered notes (misses sections 1–4); moving the guide to `docs/energy-panel.md` (splits the primary Marketplace-facing setup doc).

### D2 — UI field names and Spanish names

Use the exact HA 2026.12 English field names from issue #14 in bold, with Spanish names in parentheses where useful (existing Spanish summary labels: «Producción solar», «Consumo de red», «Retorno a red», «Generación diaria», «Consumo diario», plus the issue's «Añadir contador doméstico» and «Ahora»). Keep entity keys in backticks.

### D3 — Entity tables and Spanish summary

- Entity table notes:
  - `plant_power` → Energy panel solar production power slot (Instantaneous plant production).
  - `grid_power` → Energy panel grid power (Standard) slot; positive = importing, negative = exporting.
  - `daily_consumption` → optional home meter energy; not recommended (see Energy panel setup).
  - `plant_demand` → optional home meter power (see Energy panel setup).
  - `inverter_power` note stays per inverter; not the plant power slot.
- Remove the "Power sensors: ... have no slot" paragraph entirely.
- Spanish summary: update the Energy panel bullet to include power measurement (Standard, `grid_power`, `plant_power`) while remaining compact.

### D4 — Spec delta

Modify `release-docs` capability (no new capability):

- **MODIFIED** `README Energy panel setup`: full updated requirement covering grid/solar slot mapping, power measurement, grid_power sign convention, Now-tab notes/sanity check, removal of the no-slot sentence, entity-table notes, Spanish summary, and HA docs links.
- **ADDED** `README Energy panel power sensors and Now tab`: grid_power sign convention, Standard vs Inverted/Two sensors, solar power mapping, No-power-sensor Now-tab note, `solar + grid = consumption` sanity check.
- **ADDED** `README Energy panel home consumption`: home meter recommendation/caveats.
- **ADDED** `README Energy panel cost tracking`: cost tracking placeholders/limits.
- **ADDED** `README Home Assistant Energy documentation links`: Energy and Home consumption doc links.
- **ADDED** `README Energy panel setup troubleshooting`: statistics start/no backfill, Salicru app timestamp check, night WARNING/midnight reset.

### D5 — Verification

`No new test: documentation only`. Use the existing commands: `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` (155 tests), `openspec validate --all --strict --json`, `curl` HTTP 200 checks on the two HA docs links, and grep checks for required field names, the sanity-check formula, absence of "no slot", absence of user-specific data, and exact doc links. Screenshots are skipped (optional).

## Risks / Trade-offs

- [HA UI labels drift in later releases] → Label the guide for HA 2026.12 using the issue-verified field names; keep entity keys in backticks so readers can match sensors regardless of label wording.
- [Home meter guidance could look contradictory] → State clearly that the home meter is not recommended and present the raw `daily_consumption`/`plant_demand` option as optional with caveats.
- [Cost examples could look like real tariffs/user data] → Use explicit placeholders (e.g. `0.XX €/kWh`) and add a "use your own tariff" note; grep for numbers/plant names in review.
- [Spec delta + README drift] → Keep the delta spec's requirements aligned with every README section; verify spot-checks design/spec coherence and `openspec validate --all --strict`.
- [Longer README section hurts scannability] → Use numbered subsections and bullets/tables; keep the existing emoji heading and horizontal rules.
- [PRD still says power sensors have no slot] → Leave the historical PRD untouched (issue scopes README + spec); the README is the user-facing source of truth.

## Migration Plan

Documentation-only change: replace the README Energy panel section, update entity-table notes and the Spanish summary, and add the `release-docs` delta spec; rollback restores the previous README/spec state.

## Open Questions

None blocking.
