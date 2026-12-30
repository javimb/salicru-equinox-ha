# README Improvements Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** a task that changes no behavior (config or version values, generated code, docs) has no RED step. Mark its step `No new test: <why>` and name the existing command that verifies it. The exemption is granted at plan review, not by the implementer.

**Goal:** Rewrite `README.md` into a visual, scannable document with the exact title, linked author, Home Assistant Marketplace badge, and deduplicated prose while preserving every `release-docs` README requirement.

**Architecture:** Documentation-only change. `README.md` is replaced with a centered header (title, Marketplace badge, shields.io badge row, tagline, author link), a Mermaid flow diagram, emoji headings with horizontal rules, tables, and `<details>` blocks. The delta spec adds `release-docs` requirements for the title/author, badge, and visual/low-redundancy structure. No runtime files change.

**Tech Stack:** GitHub-flavored Markdown, HTML-in-Markdown blocks, Mermaid, shields.io, `my.home-assistant.io` badges, pytest 142 tests, OpenSpec validation.

**Spec:** `openspec/changes/readme-improvements/specs/release-docs/spec.md`
**Design:** `openspec/changes/readme-improvements/design.md`

## Global Constraints

- Documentation only; do not modify integration code, `manifest.json`, `CHANGELOG.md`, or the `1.0.0` tag.
- Keep all existing `release-docs` README facts: Marketplace URL install, UI configuration with email/password/Plant ID discovery, options polling interval (default 300 s, minimum 60 s), reauthentication, monitoring-not-real-time-control + ~5-minute cadence + `sharedUser` hardening, entity/availability/staleness/night notes, Energy panel setup with sensor-slot mapping and `daily_consumption` double-counting rationale, automation example with entity-ID replacement note, D8 disclaimer, references, short Spanish section.
- No secrets, real credentials, plant IDs, emails, or serial numbers in examples.
- No tests that pin README text.
- Comments explain why, never what.

## Review Focus

- **Header**: exact title `Salicru Equinox - Home Assistant integration`; author `Javi Imbernón` linked to `https://github.com/javimb`; MIT license; Marketplace badge linking to the `my.home-assistant.io` redirect and using the official badge SVG with alt text. (Task 1)
- **Visual structure**: centered header, shields.io badges, emoji headings, horizontal rules, Mermaid diagram, tables, `<details>` blocks. (Task 1)
- **Low redundancy**: read-only/cadence statement and disclaimer each stated once in the English body; Spanish section concise. (Task 1)
- **Spec preservation**: all existing `release-docs` README requirements still true. (Task 1, Task 2)
- **Links/badges**: Marketplace redirect URL returns HTTP 200 and badge SVG returns HTTP 200. (Task 2)

---

### Task 1: Rewrite README with visual layout and linked author

**Files:**
- Modify: `README.md`

**Interfaces:**
- Produces the user-facing README required by `openspec/specs/release-docs/spec.md` plus the new delta requirements.

- [x] **Step 1: Rewrite `README.md`**

Replace the file with this structure, in order:

1. Centered `<div align="center">` header:
   - `# Salicru Equinox - Home Assistant integration`
   - Marketplace badge `<a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=javimb&amp;repository=salicru-equinox-ha&amp;category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open Salicru Equinox in the Home Assistant Marketplace" height="40"></a>`
   - Shields.io badges: Home Assistant `2026.11+`, IoT class `cloud_polling`, `Read-only` mode, MIT license (linked to `LICENSE`)
   - Tagline: "Monitor your Salicru EQUINOX2 solar inverter in Home Assistant." plus one line about read-only cloud sensors
   - `Author: [Javi Imbernón](https://github.com/javimb) · License: MIT`
2. `## ⚡ How it works` — Mermaid `flowchart LR` diagram (inverter → EQUINOX cloud → integration → Home Assistant) and one short paragraph (cloud polling ~5 minutes, no MQTT/add-on/local Modbus).
3. `## ⚠️ Disclaimer` — one concise paragraph: unofficial; not affiliated/endorsed/supported by Salicru; private EQUINOX web API can change/break at any time; no warranty (link `LICENSE`).
4. `## 🚀 Installation` — Marketplace badge CTA, requirements (HA 2026.11.0+, EQUINOX cloud account with plant access, internet, no extra Python requirements), steps: click badge → Install → restart if prompted; manual custom-repository fallback `https://github.com/javimb/salicru-equinox-ha` category **Integration**; UI-only install.
5. `## 🧩 Configuration` — Settings → Devices & services → Add integration → Salicru Equinox; email/password/Plant ID; connection test errors; Plant ID is the number in `https://equinox.salicru.com/plant/<plant_id>/measures`; a `<details>` block for options and reauthentication (polling interval default 300 s minimum 60 s, one entry per plant, reauth prompt).
6. `## 🔒 Monitoring, not real-time control` — read-only (no writes, no inverter control, no zero-injection/settings); cloud snapshots ~5 minutes (default poll 300 s); optional hardening with a dedicated EQUINOX account invited as `sharedUser`.
7. `## 📡 Entities and availability` — one short summary line (12 plant sensors, one power sensor per inverter sub-device, `plant_connected` binary sensor) and a `<details>` block with the three entity tables, the 2-hour staleness rule (measurement/energy/`last_update` unavailable; `plant_connected` off while available; diagnostics stay available while API answers; failed refresh makes all entities unavailable), and the night behaviour note (`plant_status` may show `WARNING` after sunset while devices stay `CONNECTED`; daily counters reset at midnight and HA handles `total_increasing` resets).
8. `## 📊 Energy panel setup` — where to open (sidebar **Energy** or Settings → Dashboards → Energy); mapping Daily generation (`daily_generation`) → Solar production, Import energy (`import_energy`) → Grid consumption, Export energy (`export_energy`) → Grid return; callout that Daily consumption (`daily_consumption`) is not added because consumption is computed as solar + import − export; note that kW power sensors (Plant power, Grid power, Plant demand, Inverter power) have no Energy slot; note entity IDs include the plant device name so pick sensors by display name.
9. `## 🤖 Example automation` — short intro and `<details>` with the existing YAML (time trigger 12:30, sun elevation above 15°, plant power below 0.1 kW, persistent notification) and the instruction to replace illustrative entity ID `sensor.home_plant_plant_power`.
10. `## 📚 References` — grouped links: Home Assistant/Marketplace docs; Salicru EQUINOX2 S/SX and T manuals; community add-on and Prometheus exporter marked **reference only** (no community code or text copied).
11. `## 🇪🇸 Español` — compact Spanish summary bullets: read-only monitoring, ~5-minute cadence; Marketplace installation and configuration with Plant ID; Energy panel mapping and not adding Consumo diario; one-line unofficial/private-API warning.

Separate main sections with `---`.

- [x] **Step 2: Verify**

No new test: documentation only. Verification:
- Review `README.md` against `openspec/specs/release-docs/spec.md` and the delta spec: every existing README requirement plus title/author/badge/visual-low-redundancy requirement is satisfied.
- Run `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` and confirm the unchanged suite still passes (142 tests).

- [x] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs(readme): make README visual with HA badge and linked author"
```

---

### Task 2: Verify README links and repository checks

**Files:**
- Verify only: `README.md`

**Interfaces:**
- Produces verified external link/badge targets and a clean validation state before archive.

- [x] **Step 1: Verify external targets and project checks**

No new test: documentation only. Verification:
- Check the Marketplace redirect URL returns HTTP 200:
  `curl -s -o /dev/null -w "%{http_code}\n" "https://my.home-assistant.io/redirect/marketplace_repository/?owner=javimb&repository=salicru-equinox-ha&category=integration"`
- Check the Marketplace badge SVG returns HTTP 200:
  `curl -s -o /dev/null -w "%{http_code}\n" "https://my.home-assistant.io/badges/marketplace_repository.svg"`
- Confirm the README contains the exact title, the GitHub profile link, the badge redirect target, and no repeated full disclaimer/read-only paragraphs.
- Run `/Users/javimb/projects/salicru-equinox-ha/.venv/bin/pytest -q` and confirm the unchanged suite passes.
- Run `openspec validate --all --strict --json` and confirm all items are valid.

- [x] **Step 2: Commit (if any fix was needed)**

No file changes expected; if a verification step required a README fix, commit it:

```bash
git add README.md
git commit -m "docs(readme): fix README link or wording"
```
