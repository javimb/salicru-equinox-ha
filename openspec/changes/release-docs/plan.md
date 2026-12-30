# Release Docs Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Complete the PRD §7 documentation (README with Energy panel setup, automation example, disclaimer, Spanish section, references; optional CHANGELOG) and tag the `1.0.0` release matching `manifest.json`.

**Architecture:** Documentation-only change on the `release-docs` branch stacked on `plant-connectivity`. No runtime files change: `README.md` is rewritten, `CHANGELOG.md` is added, `manifest.json` `version: "1.0.0"` is verified unchanged, and an annotated `1.0.0` tag is created on the release commit. Existing GitHub Actions workflows (hassfest, HACS) and the pytest suite verify the repository state.

**Tech Stack:** Markdown documentation, Git annotated tags, GitHub Actions (hassfest, HACS validation), pytest 142 tests, Home Assistant 2026.10.4 integration manifest.

**Spec:** `openspec/changes/release-docs/specs/release-docs/spec.md`
**Design:** `openspec/changes/release-docs/design.md`

## Global Constraints

- Never log the password, `raw-token`, or full API responses; README examples never include real credentials, plant IDs, emails, or serial numbers.
- Keep `manifest.json` `requirements` as `[]` and `version` as `"1.0.0"`.
- Read-only integration; do not document or imply control/write capabilities.
- Do not copy community add-on code or text; reference links only.
- English is the README source language with a short Spanish section (D9).
- Run tests from the worktree with `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest`.
- No tests that pin documentation text, version strings, or file presence.
- Comments explain why, never what.

## Review Focus

- **README completeness**: install via Marketplace URL, configuration with Plant ID discovery, monitoring-not-real-time-control + 5-min cadence + `sharedUser` hardening, entity/availability notes, D8 disclaimer, references (§9), short Spanish section. (Task 1)
- **Energy panel setup**: exact slot mapping (`daily_generation` → Solar production, `import_energy` → Grid consumption, `export_energy` → Grid return), why `daily_consumption` is not added (double counting), and that kW sensors have no slot. (Task 1)
- **Automation example**: `plant_power` near zero at midday with sun up, notification action, note to replace illustrative entity ID. (Task 1)
- **Changelog**: `[1.0.0] - 2026-12-30` entry. (Task 2)
- **Release gate**: `manifest.json` version equals tag `1.0.0`; full pytest green; hassfest + HACS workflows green; annotated tag created/pushed. (Task 3)

---

### Task 1: Complete README documentation

**Files:**
- Modify: `README.md`

**Interfaces:**
- Produces the complete user-facing documentation required by PRD §7 and §9 and the Change 7 roadmap checklist.

- [x] **Step 1: Rewrite `README.md`**

Replace the placeholder with sections, in order:

1. **Title and overview** — "Salicru Equinox" Home Assistant custom integration; read-only monitoring of Salicru EQUINOX2 plants through the Salicru EQUINOX cloud.
2. **Disclaimer (D8)** — unofficial project; not affiliated with, endorsed by, or supported by Salicru; uses Salicru's private EQUINOX web API which is not public and can change or break at any time; no warranty.
3. **Requirements** — Home Assistant 2026.11.0+; a Salicru EQUINOX cloud account with access to the plant; internet access (cloud polling).
4. **Installation (Marketplace / HACS URL)** — open the Marketplace (HACS) UI, add custom repository `https://github.com/javimb/salicru-equinox-ha` with category Integration, install "Salicru Equinox", restart Home Assistant if prompted.
5. **Configuration** — Settings → Devices & services → Add integration → Salicru Equinox; enter the EQUINOX email, password, and Plant ID; find the Plant ID as the number in `https://equinox.salicru.com/plant/<plant_id>/measures`; options flow sets the polling interval (default 300 s, minimum 60 s); reauthentication prompt when the stored session expires.
6. **Monitoring, not real-time control** — read-only cloud integration; ~5-minute cloud cadence (default poll 300 s); no writes, no inverter control; optional hardening: use a dedicated EQUINOX account invited by the installer as `sharedUser`.
7. **Entities and availability** — list the plant sensors (Plant power, Daily generation, Daily consumption, Import energy, Export energy, Self-consumption, Grid power, Plant demand, Alarm count, Alarms, Plant status, Last update), per-inverter power sensors, and Plant connected; explain the 2-hour staleness rule (measurement/energy sensors and Last update become unavailable; Plant connected reports off while staying available; diagnostics stay available while the API answers); night behaviour note (Plant status can show WARNING after sunset while devices stay connected; daily counters reset at midnight and Home Assistant handles the reset).
8. **Energy panel setup** — step by step: open sidebar → Energy (or Settings → Dashboards → Energy); add Solar production → Daily generation (`daily_generation`); Grid consumption → Import energy (`import_energy`); Grid return → Export energy (`export_energy`). Explain why Daily consumption (`daily_consumption`) is **not** added: the panel computes consumption as solar + import − export, so adding it would double count. Note that kW power sensors (Plant power, Grid power, Plant demand, Inverter power) have no Energy panel slot; they are for dashboard cards and automations. Note entity IDs include the plant device name, so pick sensors by name or check the entity ID in the integration's device page.
9. **Example automation** — an automation that alerts when `plant_power` is 0 at midday while the sun is up: time trigger at 12:30, conditions `sun.sun` elevation above 15° and the plant power sensor below `0.1`, action `persistent_notification.create`; include a note to replace the illustrative entity ID `sensor.home_plant_plant_power` with the user's plant power entity.
10. **References** — PRD §9 links: HA apps vs integrations, HACS integration requirements, Marketplace publishing guide, Salicru EQUINOX2 S/SX and EQUINOX2 T manuals, community add-on and Prometheus exporter (marked as reference only; no community code copied).
11. **Español** — short Spanish section summarizing: monitorización de solo lectura (no control en tiempo real, cadencia ~5 min), instalación desde Marketplace con la URL del repositorio, configuración con correo, contraseña e ID de planta (número en la URL `equinox.salicru.com/plant/<id>/measures`), asignación del panel de energía (Generación diaria → Producción solar, Energía importada → Consumo de red, Energía exportada → Retorno a red; no añadir Consumo diario), and the disclaimer (no oficial, API privada, sin afiliación con Salicru).

- [x] **Step 2: Verify**

No new test: documentation only. Verification:
- Review `README.md` against PRD §7, §9, and the Change 7 roadmap checklist (all required sections present, no secrets or real plant data, no copied community content).
- Run `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` and confirm the unchanged suite still passes.

- [x] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs(readme): document installation, energy dashboard, and usage"
```

---

### Task 2: Add changelog

**Files:**
- Create: `CHANGELOG.md`

**Interfaces:**
- Produces `CHANGELOG.md` with the `1.0.0` release entry.

- [x] **Step 1: Create `CHANGELOG.md`**

Keep a Changelog style, with heading `## [1.0.0] - 2026-12-30` and sections:
- **Added**: config, options, and reauth flows; cloud API client with session refresh; data coordinator with 2-hour staleness rule and night-safe snapshot; plant sensors (power, daily/history energy, diagnostics); per-inverter power sensors and devices; `plant_connected` binary sensor; English and Spanish entity names; README documentation.
- **Notes / Constraints**: read-only, one plant per config entry, no battery entities, `manifest.json` `requirements` stays empty, not affiliated with Salicru.

- [x] **Step 2: Verify**

No new test: documentation only. Verification:
- Review `CHANGELOG.md` entry for accuracy against archived specs (`openspec/specs/*/spec.md`).
- Run `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` and confirm the unchanged suite still passes.

- [x] **Step 3: Commit**

```bash
git add CHANGELOG.md
git commit -m "docs(changelog): add 1.0.0 release entry"
```

---

### Task 3: Verify release version and tag 1.0.0

**Files:**
- Verify: `custom_components/salicru_equinox/manifest.json` (must remain `"version": "1.0.0"`, `requirements: []`)

**Interfaces:**
- Produces annotated git tag `1.0.0` on the release commit, pushed to `origin`.

- [ ] **Step 1: Verify manifest version and release gates**

No new test: release metadata and tag only. Verification:
- Confirm `custom_components/salicru_equinox/manifest.json` `version` is `"1.0.0"`.
- Run `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` (expect 142 passed).
- Run `openspec validate --all --strict --json` (expect all valid).
- Confirm the repository workflows `.github/workflows/hassfest.yaml` and `.github/workflows/hacs.yaml` run on push and report success for the release commit (check the GitHub Actions results for the pushed branch/PR; if either fails, fix the cause before tagging).

- [ ] **Step 2: Create and push tag**

```bash
git tag -a 1.0.0 -m "Release 1.0.0"
git push origin 1.0.0
```

- [ ] **Step 3: Verify tag**

Run `git tag --list '1.0.0'` and `git ls-remote --tags origin 1.0.0` and confirm both show the tag pointing at the release commit.
