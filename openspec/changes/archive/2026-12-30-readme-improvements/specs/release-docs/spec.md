## ADDED Requirements

### Requirement: README title and author attribution

`README.md` SHALL use the title **Salicru Equinox - Home Assistant integration** and SHALL present the author as a link to the GitHub profile `https://github.com/javimb`.

#### Scenario: Title and linked author are present

- **WHEN** a user opens `README.md`
- **THEN** the title reads `Salicru Equinox - Home Assistant integration` and the author name links to `https://github.com/javimb`

### Requirement: README Home Assistant Marketplace badge

`README.md` SHALL include a badge that opens the integration in Home Assistant, using the official `https://my.home-assistant.io/badges/marketplace_repository.svg` image linked to the Marketplace repository redirect for owner `javimb`, repository `salicru-equinox-ha`, category `integration`.

#### Scenario: One-click badge opens the integration in Home Assistant

- **WHEN** a user clicks the Home Assistant Marketplace badge in `README.md`
- **THEN** it targets `https://my.home-assistant.io/redirect/marketplace_repository/?owner=javimb&repository=salicru-equinox-ha&category=integration` and shows the official Marketplace badge image with alt text

### Requirement: README visual structure and low redundancy

`README.md` SHALL use a visual, scannable layout (centered header, badges, emoji section headings, horizontal rules, Mermaid flow diagram, tables, and collapsible `<details>` blocks for long detail) and SHALL state the read-only/5-minute-cadence scope and the disclaimer once in the main English body instead of repeating them across sections.

#### Scenario: Visual layout and deduplicated prose

- **WHEN** a user skims `README.md`
- **THEN** sections are separated by visual elements (badges, headings, rules, diagram, tables or `<details>`) and the read-only/cadence/disclaimer statements are not duplicated as full paragraphs in multiple English sections
