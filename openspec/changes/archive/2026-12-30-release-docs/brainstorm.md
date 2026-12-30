## Context Sources

- `docs/PRD.md` §7 (README, install, configuration, monitoring-not-control hardening, Energy panel setup, disclaimer), §8 (night behaviour, 5-min cadence), §9 (references), D5, D8, D9, D10, D11.
- `docs/ROADMAP.md` — Change 7 "Documentation & release" working items, acceptance criteria, dependency on Changes 1–6.
- `README.md` — current placeholder (two sentences).
- `custom_components/salicru_equinox/manifest.json` — `version: "1.0.0"`, `documentation`, `issue_tracker`, `codeowners`, `requirements: []`.
- `hacs.json` — `{"name": "Salicru Equinox", "homeassistant": "2026.11.0"}`.
- `custom_components/salicru_equinox/translations/{en,es}.json` — entity names and config/options strings.
- `.github/workflows/{hassfest,hacs}.yaml` — CI gates.
- `openspec/specs/*/spec.md` — entity catalog, unique ID/device rules, staleness and connectivity behaviour.

## Design Summary

Replace the placeholder `README.md` with the complete PRD §7 documentation: install via Marketplace URL, UI configuration (Plant ID from `equinox.salicru.com/plant/<id>/measures`), monitoring-not-real-time-control statement and 5-minute cloud cadence, optional dedicated-account hardening, step-by-step Energy panel setup with the exact sensor-to-slot mapping and why `daily_consumption` is not added, a midday zero-production automation example, the D8 disclaimer, entity reference and staleness notes, a references section (§9), and a short Spanish section (D9). Add an optional `CHANGELOG.md` with the `1.0.0` entry. Verify the manifest version remains `1.0.0` and tag the release `1.0.0` (annotated SemVer tag). Final gates are full pytest plus the hassfest and HACS GitHub Actions checks on the pushed branch.

## Alternatives Considered

### Option A: Single README task plus optional CHANGELOG and release/tag task (Agreed)

- **Approach**: Task 1 authors `README.md`; Task 2 adds `CHANGELOG.md`; Task 3 verifies manifest version, runs full pytest, and creates/pushes the annotated `1.0.0` tag, with CI gates checked on the PR.
- **Pros**: matches roadmap items, small reviewable diffs, no runtime code changes.
- **Cons**: none significant.
- **Why not chosen**: chosen.

### Option B: Fold everything (README + CHANGELOG + tag) into one commit

- **Approach**: one documentation commit and one tag.
- **Pros**: single review.
- **Cons**: mixes independent deliverables; SDD task granularity suffers and a bad README wording forces re-tagging.
- **Why not chosen**: rejected — keep docs and release gate separate.

### Option C: Automated README tests pinning section text

- **Approach**: pytest tests that grep README headings/strings.
- **Pros**: protects against accidental deletion.
- **Cons**: violates the plan rule against tests that only pin non-behavior; docs content is verified by review.
- **Why not chosen**: rejected — docs tasks use the `No new test` exemption.

## Agreed Approach

Option A. Three tasks: (1) complete `README.md`; (2) add `CHANGELOG.md` for 1.0.0; (3) release gate: confirm `manifest.json` `version == "1.0.0"`, full pytest green, hassfest and HACS workflows green, create and push annotated tag `1.0.0` on the release commit. No runtime code, no new dependencies, no secret logging.

## Key Decisions

- Entity IDs in examples are illustrative: because entities use `has_entity_name` with the config-entry title as device name, real entity IDs include the plant name (for example `sensor.home_plant_plant_power`); README tells users to pick the sensor by name in the UI or replace the example entity ID.
- Energy panel mapping uses display names and translation keys: Daily generation (`daily_generation`) → Solar production, Import energy (`import_energy`) → Grid consumption, Export energy (`export_energy`) → Grid return; Daily consumption (`daily_consumption`) is not added because the panel computes consumption as solar + import − export.
- Automation example triggers at 12:30, requires sun elevation above 15° and `plant_power` below 0.1 kW, and creates a persistent notification; notes modern HA automation syntax and how to adjust the entity ID.
- CHANGELOG.md is included (optional in PRD/roadmap) with a `1.0.0` entry covering initial features and constraints.
- Release tag `1.0.0` is an annotated tag pushed with the branch (GitHub release not created by this change; PRs are not merged).
- Spanish section is a short summary (instalación, configuración, panel de energía, advertencia), not a full translation; English is the source language.

## Open Questions

None blocking. Creating a GitHub Release entry is out of scope; only the git tag is required by the roadmap.
