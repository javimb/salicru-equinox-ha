## Context

Change 7 of 7 in `docs/ROADMAP.md`. Changes 1–6 delivered the integration package, API client, config/options/reauth flows, data coordinator, sensor platform, `plant_connected` binary sensor, and en/es translations. The repo has a two-sentence placeholder `README.md`, no `CHANGELOG.md`, `manifest.json` `version: "1.0.0"`, and GitHub Actions for hassfest and HACS validation.

## Goals / Non-Goals

**Goals:**

- Complete `README.md` per PRD §7 and §9: install, configuration, monitoring-not-control, optional hardening, Energy panel setup, example automation, D8 disclaimer, entity notes, references, short Spanish section.
- Add `CHANGELOG.md` with the `1.0.0` entry.
- Verify `manifest.json` version matches the release tag and tag `1.0.0`.
- Keep full pytest and the hassfest/HACS CI gates green.

**Non-Goals:**

- Runtime code, entity, coordinator, or translation changes.
- GitHub Release publishing (out of scope; only the git tag).
- Full Spanish README translation (short section only, D9).
- New automated tests that pin documentation text.

## Decisions

### D1 — README structure and content

`README.md` contains, in order:

1. Title and one-paragraph description (read-only cloud integration for EQUINOX2 plants, monitoring not real-time control, 5-minute cloud cadence).
2. **Disclaimer (D8)** near the top: unofficial project, not affiliated with or endorsed by Salicru, uses Salicru's private EQUINOX web API which can change or break at any time, no warranty.
3. **Requirements**: Home Assistant 2026.11.0 or newer, a Salicru EQUINOX cloud account with access to the plant, internet access.
4. **Installation** via Marketplace (HACS) URL: add `https://github.com/javimb/salicru-equinox-ha` as a custom repository (category Integration) in the Marketplace UI, install "Salicru Equinox", restart Home Assistant if prompted; UI-only install from day one (D11).
5. **Configuration**: Settings → Devices & services → Add integration → Salicru Equinox; enter EQUINOX email, password, and Plant ID; explain how to find the Plant ID in the URL `https://equinox.salicru.com/plant/<plant_id>/measures`; notes on the options flow (polling interval default 300 s, minimum 60 s) and reauth.
6. **Monitoring, not real-time control**: read-only; cloud cadence ~5 min (poll default 300 s); no writes or control of the inverter; optional hardening — a dedicated EQUINOX account invited as `sharedUser` by the installer.
7. **Entities and availability**: table/list of the 12 fixed plant sensors, per-inverter power sensors, and `plant_connected`; 2 h staleness rule (measurement/energy sensors and `last_update` become unavailable; `plant_connected` reports `off` while available; diagnostics stay available); night behaviour note (`plant.status` may show `WARNING` after sunset while devices remain `CONNECTED`; midnight reset of daily counters handled by HA).
8. **Energy panel setup** (required section): step by step where to open it (sidebar → Energy, or Settings → Dashboards → Energy); slot mapping: Daily generation (`daily_generation`) → Solar production, Import energy (`import_energy`) → Grid consumption, Export energy (`export_energy`) → Grid return. Explain why Daily consumption (`daily_consumption`) is **not** added: the panel computes consumption as solar + import − export; adding it would double count. Note kW power sensors have no slot in the Energy panel and are intended for cards and automations. Note entity IDs depend on the plant/device name, so pick sensors by display name.
9. **Example automation**: alert when `plant_power` is 0 at midday while the sun is up. Use a time trigger at 12:30, conditions `sun.sun` elevation above 15° and the plant power sensor `below: 0.1`, action `persistent_notification.create`. Tell users to replace the illustrative entity ID (`sensor.home_plant_plant_power`) with their plant power entity.
10. **References** (§9): HA apps vs integrations docs, HACS integration requirements, Marketplace publishing guide, Salicru EQUINOX2 S/SX and EQUINOX2 T manuals, community add-on and Prometheus exporter marked as reference only (no code copied).
11. **Español**: short Spanish section covering what it is (monitorización de solo lectura, no control en tiempo real), install/configuration summary, Energy panel sensor mapping, and disclaimer.

### D2 — CHANGELOG

`CHANGELOG.md` uses Keep a Changelog style with an `## [1.0.0] - 2026-12-30` section listing added features (config/options/reauth flows, coordinator with 2 h staleness, plant sensors, inverter power sensors, `plant_connected`, en/es names, README) and constraints (read-only, no battery entities, `manifest.json` requirements `[]`). Unreleased section left empty or omitted.

### D3 — Release version and tag

`manifest.json` `version` is already `"1.0.0"` and must remain equal to the release tag. After Tasks 1–2 are committed, confirm `version == "1.0.0"` and create an annotated tag `1.0.0` on the release commit, pushed to origin. SemVer tag equals manifest version per PRD §7. Because PRs are stacked and not merged, the tag is created on the `release-docs` branch tip commit at Task 3 time.

### D4 — Verification of docs/release tasks

Docs and release-metadata tasks change no behavior, so they carry `No new test: <why>` and are verified by review and existing commands:

- Task 1: `No new test: documentation only` — verified by review against PRD §7/§9 and the roadmap checklist, plus full pytest unaffected.
- Task 2: `No new test: documentation only` — verified by review and full pytest.
- Task 3: `No new test: release metadata and tag only` — verified by `python3` check of `manifest.json` version, full pytest suite, and the hassfest/HACS GitHub Actions workflows triggered on push.

No tests that grep README text or pin version strings (forbidden by the plan rules; hassfest enforces manifest correctness).

## Risks / Trade-offs

- [Example entity ID differs per plant] → README explicitly says entity IDs include the plant device name and shows how to pick the right sensor; examples are illustrative placeholders.
- [Private API changes break the integration] → covered by the D8 disclaimer and README note.
- [Tag on unmerged stacked branch] → tag points to the release commit on `release-docs`, which becomes reachable when the stacked PRs merge; PRs are not merged by this workflow.
- [CI validation cannot run locally] → rely on the repo's GitHub Actions (hassfest, HACS) triggered on push and check their results on the PR.

## Migration Plan

Documentation-only change: overwrites placeholder `README.md`, adds `CHANGELOG.md`, creates tag `1.0.0`. Rollback reverts the docs and deletes the tag.

## Open Questions

None blocking.
