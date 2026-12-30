## Why

The integration is feature-complete through Change 6, but the repository still has a two-sentence placeholder README and no release tag. Users need installation, configuration, Energy panel, automation, and disclaimer guidance, plus a short Spanish section; the repository needs a `1.0.0` release tag matching `manifest.json`.

## What Changes

**README**

- From: placeholder two-sentence `README.md`.
- To: complete PRD §7/§9 documentation — Marketplace install via URL, UI configuration with Plant ID discovery, monitoring-not-real-time-control statement and 5-minute cloud cadence, optional dedicated-account hardening, entity/availability notes, step-by-step Energy panel setup with the exact sensor-to-slot mapping and why `daily_consumption` is excluded, midday zero-production automation example, D8 disclaimer, references, and a short Spanish section.
- Reason: PRD §7, roadmap Change 7, D5, D8, D9, D11.
- Impact: documentation only.

**Changelog**

- From: no `CHANGELOG.md`.
- To: `CHANGELOG.md` with a `1.0.0` entry.
- Reason: optional roadmap item; records the first release.
- Impact: documentation only.

**Release tag**

- From: no tags.
- To: annotated SemVer tag `1.0.0` matching `manifest.json` `version`, with hassfest/HACS CI and full pytest green.
- Reason: PRD §7 release rule, roadmap acceptance.
- Impact: release metadata only; no runtime change.

## Capabilities

### New Capabilities

- `release-docs`: README documentation requirements (install, configuration, monitoring scope, Energy panel setup, automation example, disclaimer, bilingual section, references), changelog, and release version/tag consistency.

### Modified Capabilities

None. No runtime integration behavior changes.

## Impact

- **Modified**: `README.md`.
- **New**: `CHANGELOG.md`, annotated git tag `1.0.0`.
- **Dependencies**: none new; `manifest.json` stays `version: "1.0.0"` and `requirements: []`.
- **Constraints**: read-only integration docs; no secrets in examples; no community add-on code copied; English source plus short Spanish section.
