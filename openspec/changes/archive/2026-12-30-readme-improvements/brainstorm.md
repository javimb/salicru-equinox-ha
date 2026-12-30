## Context Sources

- User request for README improvements: exact title "Salicru Equinox - Home Assistant integration", author linked to the GitHub profile, less redundant prose, a badge to open the integration in Home Assistant, and a more visual layout modeled on `homeassistant-ai/ha-mcp`.
- `README.md` — current release README (completed by the archived `release-docs` change): dense prose, repeated read-only/cadence/disclaimer statements, no author link, no badges or visual structure.
- `openspec/specs/release-docs/spec.md` — existing README requirements that must remain satisfied.
- `homeassistant-ai/ha-mcp` README — style reference: centered header, shields.io badges, Marketplace redirect badge (`https://my.home-assistant.io/badges/marketplace_repository.svg` with `?owner=...&repository=...&category=integration`), emoji section headings, horizontal rules, tables, and `<details>` blocks for long content.
- `custom_components/salicru_equinox/manifest.json` — `documentation` URL, `version: "1.0.0"`, `iot_class: "cloud_polling"`.
- `hacs.json` — `homeassistant: "2026.11.0"`.
- `LICENSE` — MIT.

## Design Summary

Restructure `README.md` into a visual, lower-redundancy document without dropping required content:

- Centered header with the exact title **Salicru Equinox - Home Assistant integration**, the Home Assistant Marketplace badge (`my.home-assistant.io/redirect/marketplace_repository`), shields.io badges (Home Assistant version, IoT class, read-only, license), a short tagline, and `Author: [Javi Imbernón](https://github.com/javimb) · License: MIT`.
- A small Mermaid "How it works" flow diagram; emoji section headings separated by horizontal rules.
- Each concept stated once in the English body: read-only, ~5-minute cloud cadence, private-API disclaimer; the Spanish section stays a short summary.
- Long reference detail (entity tables, availability rules, automation YAML, options/reauth) moved into collapsible `<details>` blocks and tables; keep the required content (installation, configuration + Plant ID, monitoring scope + `sharedUser`, Energy panel mapping + double-counting explanation, automation example, disclaimer, references, Spanish section, entity/availability rules).

## Alternatives Considered

### Option A: Visual restructure with badges, collapsible details, and deduplicated prose (Agreed)

- **Approach**: Rewrite `README.md` in the ha-mcp style (centered header, badge row, emoji headings, dividers, Mermaid flow, `<details>` for long details) while keeping every requirement from `openspec/specs/release-docs/spec.md` intact. Link the author to `https://github.com/javimb`.
- **Pros**: Matches the requested reference style; scannable; reduces repeated statements; no new files or assets; GitHub-native Markdown/HTML.
- **Cons**: HTML inside Markdown is slightly less portable outside GitHub/HACS; must verify the Marketplace badge URL shape.
- **Why not chosen**: chosen.

### Option B: Minimal text edits only (add title/author/badge, trim duplication)

- **Approach**: Keep the existing linear prose layout and make only the four requested edits.
- **Pros**: Smallest diff.
- **Cons**: Does not address "make it more visual"; dense walls of prose remain.
- **Why not chosen**: rejected — misses the visual requirement.

### Option C: Move details into a separate `docs/` site or README subpages

- **Approach**: Split the README into a landing page plus `docs/` pages with screenshots/diagrams.
- **Pros**: Very visual landing page.
- **Cons**: Overkill for one integration; extra maintenance; the Marketplace/HACS README is the primary documentation.
- **Why not chosen**: rejected — scope creep; the README must remain self-contained.

## Agreed Approach

Option A. Rewrite `README.md` only, using GitHub-native visual elements (badges, centered header, emoji headings, dividers, Mermaid diagram, tables, `<details>` blocks) and deduplicated prose, while retaining all content required by the `release-docs` spec. Add delta requirements to `release-docs` for the title, author link, Marketplace badge, and visual/low-redundancy structure.

## Key Decisions

- **Title**: `# Salicru Equinox - Home Assistant integration` (exact user wording) in a centered header block.
- **Author**: `[Javi Imbernón](https://github.com/javimb)`, shown in the header; license MIT.
- **Badge**: official Home Assistant Marketplace badge `https://my.home-assistant.io/badges/marketplace_repository.svg` linking to `https://my.home-assistant.io/redirect/marketplace_repository/?owner=javimb&repository=salicru-equinox-ha&category=integration` (same pattern as ha-mcp; URL returns HTTP 200).
- **Visual elements**: shields.io static badges, emoji `##` headings, horizontal rules between sections, Mermaid `flowchart LR` diagram, tables, `<details>` blocks for long details (entity catalogue/availability, automation YAML). No binary image assets added.
- **Redundancy reduction**: read-only/cadence statement in one section; disclaimer once in English near the top; Spanish section stays a short summary and does not repeat the full disclaimer prose beyond a one-line warning.
- **Content preservation**: all five existing README requirements in `release-docs` remain true; new capabilities are added as delta `ADDED` requirements in the existing `release-docs` capability.
- **No runtime changes**: documentation only; no pytest changes (docs task uses `No new test`).

## Open Questions

None blocking. Screenshots/demo GIF would require Home Assistant runtime assets and are out of scope; the Mermaid diagram plus badges provide the visual upgrade without binary assets.
