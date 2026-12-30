## Why

The current `README.md` is complete but reads as dense prose, repeats the read-only, cloud-cadence, and disclaimer statements, has no author link, and has no visual elements or one-click path into Home Assistant. Users skimming the repository or the Marketplace need a scannable, branded README with an immediate install button.

## What Changes

**README**

- From: plain title `# Salicru Equinox`, unlinked author, linear prose, no badges or visual hierarchy, repeated statements across sections.
- To: exact title **Salicru Equinox - Home Assistant integration**, author linked to `https://github.com/javimb`, centered header with badges (including the official Home Assistant Marketplace badge that opens the integration in HA), Mermaid flow diagram, emoji headings, dividers, tables, collapsible `<details>` blocks, and deduplicated prose while keeping every required README fact.
- Reason: user request for a visual, non-redundant README modeled on `homeassistant-ai/ha-mcp`.
- Impact: documentation only; non-breaking.

**Specs**

- From: `release-docs` spec with five README content requirements.
- To: same requirements plus added requirements for the title, author attribution, Home Assistant Marketplace badge, and visual/low-redundancy structure.
- Reason: keep spec-to-README traceability.
- Impact: spec documentation only.

## Capabilities

### New Capabilities

None. The change fits the existing `release-docs` capability.

### Modified Capabilities

- `release-docs`: adds requirements for the README title, linked author, Home Assistant Marketplace badge, and visual/reduced-redundancy layout; existing README requirements stay valid.

## Impact

- **Modified**: `README.md`, `openspec/specs/release-docs/spec.md` (via delta spec at archive).
- **New**: none.
- **Dependencies**: none new; uses GitHub-native Markdown/HTML, Mermaid, shields.io, and `my.home-assistant.io` badges.
- **Constraints**: documentation only; no runtime, manifest, or changelog changes; no tests that pin README text.
