# Energy Panel Setup Docs Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Rewrite the README "Energy panel setup" section with the HA 2026.12 grid/solar power measurement steps, Now-tab guidance, home-meter and cost-tracking guidance, and troubleshooting notes, while updating entity-table notes, the Spanish summary, and the `release-docs` spec delta.

**Architecture:** Documentation-only change. `README.md` gets an expanded UI-ordered setup section, corrected entity-table notes, and a compact Spanish power-sensor addition. The delta spec modifies the existing `release-docs` "README Energy panel setup" requirement and adds focused requirements for power sensors/Now tab, home consumption, cost tracking, HA docs links, and troubleshooting. No runtime files change.

**Tech Stack:** GitHub-flavored Markdown, Home Assistant 2026.12 Energy panel UI terminology, `curl`, pytest 155 tests, OpenSpec validation.

**Spec:** `openspec/changes/energy-panel-setup-docs/specs/release-docs/spec.md`
**Design:** `openspec/changes/energy-panel-setup-docs/design.md`

## Global Constraints

- Documentation only; do not modify integration code, `manifest.json`, `CHANGELOG.md`, translations, `docs/PRD.md`, or `docs/ROADMAP.md`.
- Keep all existing `release-docs` README requirements intact: Marketplace URL install, UI configuration with email/password/Plant ID discovery, polling interval options (default 300 s, minimum 60 s), reauthentication, monitoring scope + `sharedUser`, automation example with entity-ID replacement, disclaimer, references, title/author/badge/visual layout, and the entity/availability/staleness/night notes.
- Use the exact HA 2026.12 English UI field names from issue #14, with Spanish UI names in parentheses where useful (issue gives «Añadir contador doméstico» and «Ahora»; existing Spanish summary gives «Producción solar», «Consumo de red», «Retorno a red», «Generación diaria», «Consumo diario»).
- No user-specific data in examples: no real tariffs, plant names, or invoices — cost examples use placeholders such as `0.XX €/kWh`.
- Do not state that power sensors have no Energy panel slot anywhere in `README.md`.
- Keep the README scannable: use numbered subsections and short bullets/tables; separate main sections with `---`.
- No screenshots or binary assets.
- No tests that pin README text.
- Comments explain why, never what (not applicable to docs, but applies to any incidental code).

## Review Focus

- **Contradictory home-meter guidance**: the README must clearly recommend *not* adding the home meter while still documenting the optional raw `daily_consumption`/`plant_demand` option and its caveats; "Home consumption" wording and the old "do not add Daily consumption to avoid double counting" rationale must not conflict. (Task 1)
- **Placeholder-only cost data**: no concrete tariff values, plant names, or invoice figures appear in the cost-tracking or Spanish sections; placeholders like `0.XX €/kWh` must be obvious. (Task 1)
- **Power-sensor wording**: `grid_power` sign convention (positive = importing, negative = exporting; **Standard**, never Inverted/Two sensors), `plant_power` vs per-inverter `inverter_power`, and the No-power-sensor Now-tab failure example must be unambiguous. (Task 1)
- **Exact UI labels and links**: HA 2026.12 English field names and both HA docs URLs must appear exactly; the Now-tab sanity check `solar + grid = consumption` must be present. (Task 1, Task 2)
- **Spanish summary consistency**: the Español Energy panel bullet must not contradict the new English guidance and must mention the power-sensor mapping. (Task 1)

---

### Task 1: Rewrite README Energy panel setup, entity notes, and Spanish summary

**Files:**
- Modify: `README.md`

**Interfaces:**
- Produces the user-facing README content required by `openspec/changes/energy-panel-setup-docs/specs/release-docs/spec.md`.

- [ ] **Step 1: Update entity-table notes**

In `README.md`'s plant entity table, replace the notes for these rows:

| Entity | Key | New note |
| --- | --- | --- |
| Plant power | `plant_power` | `Instantaneous plant production; Energy panel solar production power slot` |
| Daily consumption | `daily_consumption` | `Optional home meter energy; not recommended (see Energy panel setup)` |
| Grid power | `grid_power` | `Energy panel grid power (Standard) slot; positive = importing, negative = exporting` |
| Plant demand | `plant_demand` | `Optional home meter power (see Energy panel setup)` |

In the inverter sub-device table, update the `inverter_power` note to:
`One sensor per inverter; not the solar production power slot (see Energy panel setup)`.

- [ ] **Step 2: Replace the `## 📊 Energy panel setup` section**

Replace the current "Energy panel setup" section (intro, 3-step list, Daily consumption callout, and the "Power sensors ... have no slot" paragraph) with this structure. Keep `---` separators around the section and keep the entity IDs note at the end.

Intro line: open the Energy panel from the sidebar **Energy**, or go to **Settings → Dashboards → Energy**.

`### 1. Grid connection`

- **Grid consumption** (ES: «Consumo de red») → **Import energy** (`import_energy`)
- **Return to grid** (ES: «Retorno a red») → **Export energy** (`export_energy`)
- **Power measurement type** (ES: «Tipo de medición de potencia») → **Standard** (ES: «Estándar»), with sensor **Grid power** (`grid_power`)
- Note: `grid_power` is a single signed sensor: positive = importing, negative = exporting. That is Home Assistant's **Standard** convention — do not use **Inverted** or **Two sensors** (the integration provides no separate import/export power sensors).
- Note: with **No power sensor**, the Now tab shows consumption = solar production only (for example, solar 310 W → "Consumption 310 W" while the plant is importing 740 W). Call this out explicitly because it looks like a wrong data source.
- Note: display name is the user's preference (by default it inherits the energy sensor's name).

`### 2. Solar production`

- **Solar production energy** → **Daily generation** (`daily_generation`)
- **Solar production power** → **Plant power** (`plant_power`) — optional, but needed for the Now / live views; **Inverter power** is per inverter
- **Solar production forecast** → leave empty (the integration provides no forecast)

`### 3. Home consumption (HA ≥ 2026.11)`

- **Home consumption** → **Add home meter** (ES: «Añadir contador doméstico»).
- Recommendation: **do not add it** — the panel already computes home consumption as solar + grid (− export), and in the same sample `dailyConsumption` equals `importEnergy` + self-consumption, so nothing is gained.
- If a user wants the raw Salicru figure anyway: energy = **Daily consumption** (`daily_consumption`), power = **Plant demand** (`plant_demand`). Caveats: the sensor resets daily, and after sunset the cloud's `dailyConsumption` stops matching `importEnergy` + `selfConsumption` (observed: `selfConsumption` reports 0 and sub-identities break; the net identity `exportEnergy − importEnergy = dailyGeneration − dailyConsumption` still holds).

`### 4. Cost tracking (optional — no price data from the integration)`

- Grid consumption → cost tracking → **fixed price per kWh**: the user's own tariff (for a 3-period 2.0TD tariff, weighted average of the P1/P2/P3 energy prices, VAT included). Use a placeholder such as `0.XX €/kWh` — never real tariff data.
- Return to grid → **export compensation** → fixed price per kWh of the user's compensation, if any (placeholder only).
- No price sensor is exported: the Salicru API has `price` and `paidPrice` fields, but they are app defaults, not the contracted tariff.
- One fixed price per sensor is accepted; per-hour or P1/P2/P3 time-of-use pricing needs a separate price sensor (out of scope for this repo).

`### 5. After setup and troubleshooting`

- Statistics start when the sensors are added: the chart is empty before that moment and there is no backfill.
- The **Now** tab (ES: «Ahora») computes consumption = solar + grid (signed). Quick sanity check: `solar + grid = consumption` (for example, 310 W solar, −100 W grid → 210 W consumption).
- The official Salicru app shows an "Updated at" time and refreshes every few minutes; check that timestamp before suspecting the integration.
- At night `plant_status` may show `WARNING` while everything else keeps reporting normally; daily energy counters reset at midnight and Home Assistant handles the `total_increasing` reset by itself.

At the end of the section (before the entity IDs note or right after it), link the Home Assistant docs:
- Energy: https://www.home-assistant.io/docs/energy/
- Home consumption: https://www.home-assistant.io/docs/energy/home-consumption/

- [ ] **Step 3: Update the Spanish summary Energy panel bullet**

In `## 🇪🇸 Español`, update the **Panel de energía** bullet to include the power-sensor mapping while staying compact, e.g.: assign **Generación diaria** (`daily_generation`) to **Producción solar**, **Energía importada** (`import_energy`) to **Consumo de red**, and **Energía exportada** (`export_energy`) to **Retorno a red**; choose **Estándar** as **Tipo de medición de potencia** with **Potencia de red** (`grid_power`), assign **Potencia de la planta** (`plant_power`) to solar power, and **do not add** **Consumo diario** (`daily_consumption`) as a home meter because the panel already computes consumption. Keep the statement that the **Ahora** tab needs the power sensors.

- [ ] **Step 4: Verify README checks**

No new test: documentation only. Verification commands:
- `grep -n "no slot" README.md` → no output.
- `grep -n "docs/energy" README.md` → shows both `https://www.home-assistant.io/docs/energy/` and `https://www.home-assistant.io/docs/energy/home-consumption/`.
- `grep -n "solar + grid = consumption" README.md` → matches.
- `grep -nE "0\.[0-9]+ ?€/kWh" README.md` → no concrete tariff (placeholders only, e.g. `0.XX €/kWh`).
- `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` → `155 passed`.
- `openspec validate --all --strict --json` → all items valid.

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "docs(readme): expand Energy panel setup with power sensors"
```

---

### Task 2: Verify README links and acceptance checks

**Files:**
- Verify only: `README.md`

**Interfaces:**
- Produces verified external link targets and a clean validation state before verify/archive.

- [ ] **Step 1: Verify external targets and acceptance strings**

No new test: documentation only. Verification:
- Both HA docs return HTTP 200:
  `curl -s -o /dev/null -w "%{http_code}\n" https://www.home-assistant.io/docs/energy/`
  `curl -s -o /dev/null -w "%{http_code}\n" https://www.home-assistant.io/docs/energy/home-consumption/`
- README contains the required HA 2026.12 field names and checks: `Grid consumption`, `Return to grid`, `Power measurement type`, `Standard`, `Grid power`, `Solar production energy`, `Solar production power`, `Plant power`, `Solar production forecast`, `Home consumption`, `Add home meter`, `Daily consumption`, `Plant demand`, `fixed price per kWh`, `export compensation`, `Updated at`, `solar + grid = consumption`, `no backfill`, and the ES names `«Añadir contador doméstico»` / `«Ahora»`.
- `grep -n "no slot" README.md` → no output; `grep -n "have no slot" README.md` → no output.
- `grep -n "plant_power" README.md` / `grep -n "grid_power" README.md` → entity-table notes mark them as power-slot sensors.
- `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` → `155 passed`.
- `openspec validate --all --strict --json` → all items valid.

- [ ] **Step 2: Fix and commit if any check fails**

If verification finds a wording or link gap, fix `README.md` and commit:

```bash
git add README.md
git commit -m "docs(readme): fix Energy panel wording or link"
```

If all checks pass, make no changes.
