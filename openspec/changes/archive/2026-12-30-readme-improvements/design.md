## Context

The `release-docs` change produced a complete but prose-heavy `README.md`: long paragraphs, repeated read-only/5-minute/disclaimer statements, no author link, and no visual elements. The integration is at `1.0.0` with a Marketplace custom-repository install flow. The user wants a README that reads like `homeassistant-ai/ha-mcp`: branded header, badges including a one-click "open in Home Assistant" badge, visual structure, and less redundant text. The project uses the `openspec-superpowers` schema; docs-only changes carry the `No new test` exemption.

## Goals / Non-Goals

**Goals:**

- Title exactly `Salicru Equinox - Home Assistant integration`.
- Author shown as a link to `https://github.com/javimb`.
- Badge that opens the integration in Home Assistant (`my.home-assistant.io` Marketplace repository redirect).
- More visual, scannable layout: centered header, shields.io badges, emoji headings, dividers, Mermaid flow diagram, tables, collapsible `<details>` blocks.
- Remove duplicated prose while keeping every requirement from `openspec/specs/release-docs/spec.md`.

**Non-Goals:**

- Runtime code, entity, coordinator, translation, or manifest changes.
- New binary image assets, screenshots, or GIFs.
- Changes to `CHANGELOG.md` or the `1.0.0` tag.
- Documentation tests that pin README text.
- Full Spanish translation rewrite (short Spanish section stays short).

## Decisions

### D1 — Header, title, author, badges

`README.md` starts with a centered `<div align="center">` block containing:

1. `# Salicru Equinox - Home Assistant integration`
2. Marketplace badge: `<a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=javimb&amp;repository=salicru-equinox-ha&amp;category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open Salicru Equinox in the Home Assistant Marketplace" height="40"></a>`.
3. Badge row: shields.io static badges for Home Assistant `2026.11+`, IoT class `cloud_polling`, read-only mode, and MIT license.
4. Tagline and `Author: Javi Imbernón` linked to `https://github.com/javimb` plus `License: MIT`.

Alternatives rejected: dynamic GitHub release/CI badges (not guaranteed reachable/public and add noise); a text-only "Install" link (user explicitly asked for a badge).

### D2 — Visual layout and section order

- Separator `---` between main sections; emoji headings: How it works, Disclaimer, Installation, Configuration, Monitoring not real-time control, Entities and availability, Energy panel setup, Example automation, References, Español.
- Mermaid `flowchart LR`: inverter → EQUINOX cloud → integration → Home Assistant.
- `<details>` blocks for the entity catalogue / availability rules, options + reauthentication, and the automation YAML; tables for the entity catalogue.
- Requirements folded into Installation; options/reauth folded into Configuration to remove stand-alone repetition.

### D3 — Redundancy reduction rules

- The read-only + ~5-minute cadence statement appears once in "Monitoring, not real-time control"; the intro tagline states "read-only" once as a descriptor.
- The disclaimer appears once in English near the top; the Spanish section ends with one short legal line instead of a second full disclaimer paragraph.
- The Spanish section keeps the Install/Configuration/Energy-panel mapping in compact bullets.
- The Marketplace badge appears in the header and in Installation (same CTA pattern as ha-mcp), but installation prose refers to it instead of duplicating the URL/instructions twice.

### D4 — Content preservation

All existing `release-docs` requirements remain satisfied: Marketplace URL install, UI configuration with email/password/Plant ID discovery, options interval (default 300 s, min 60 s), reauth, monitoring scope + `sharedUser` harden­ing, Energy panel sensor mapping and `daily_consumption` double-counting reason, power sensors note, automation example with replacement note, disclaimer, references, Spanish section, entity/availability/staleness/night notes.

### D5 — Verification

`No new test: documentation only`. Verify by reviewing the rendered Markdown structure against the spec, checking the Marketplace redirect URL with `curl -s -o /dev/null -w "%{http_code}"` (expect 200) and the badge SVG with `curl -sI` (expect 200), and running the unchanged pytest suite (142 tests) plus `openspec validate --all --strict`.

## Risks / Trade-offs

- [my.home-assistant.io redirect only works for repositories visible to the Marketplace] → URL was verified HTTP 200; keep the manual custom-repository steps as fallback.
- [HTML/Mermaid may not render in every Markdown viewer] → use GitHub-supported constructs; core instructions remain plain Markdown text.
- [Removing duplicated sentences could drop a required fact] → verify against `openspec/specs/release-docs/spec.md` requirements in review and in `verify.md`.
- [Badge URLs can drift] → use the official `my.home-assistant.io` badge and static shields.io badges.

## Migration Plan

Documentation-only change: replace `README.md` and add the delta spec; rollback restores the previous `README.md`.

## Open Questions

None blocking.
