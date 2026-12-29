# Salicru Equinox — Project Scaffolding & Packaging Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement this plan task-by-task.

> **No new test marker:** every task in this change adds files that change no runtime behavior (package layout, packaging metadata, config values, translations, docs). Each task's verification is therefore `No new test: <why>` and names the existing command that proves the deliverable. The CI gates (hassfest + HACS/Marketplace validation) are the passing command for the whole change.

**Goal:** Produce an installable, UI-only skeleton of the `salicru_equinox` Home Assistant custom integration whose hassfest and HACS/Marketplace validation CI gates pass and which HACS can load — with no runtime logic yet.

**Architecture:** This change only creates the packaging shell: the `custom_components/salicru_equinox/` module tree (stub modules + `const.py` + manifest + translations + brand icon), the repo-level distribution metadata (`hacs.json`, `LICENSE`, `CODEOWNERS`), the two GitHub Actions quality gates, and a skeleton README. Real logic (API client, flows, coordinator, entities) arrives in Changes 2–7 and is deliberately out of scope here.

**Tech Stack:** Home Assistant custom-integration packaging (manifest.json), HACS/Marketplace metadata (hacs.json), GitHub Actions (hassfest, HACS validation), Python stub modules, JSON translation files, PNG brand icon.

**Spec:** `openspec/changes/project-scaffolding/specs/integration-packaging/spec.md` (with `design.md` and `proposal.md` in the same change directory).

## Global Constraints

- Domain `salicru_equinox`; package `custom_components/salicru_equinox/`; repo `salicru-equinox-ha` (owner `javimb`).
- Name "Salicru Equinox"; version `1.0.0`; licence MIT; `codeowners` `@javimb`; **no** `author` key in the manifest (human author goes in README/LICENSE).
- Cloud endpoints: `https://equinox.salicru.com` and `https://api.equinox.salicru.com`.
- Polling defaults: `POLL_INTERVAL = 300`, `MIN_POLL_INTERVAL = 60`; 2 h staleness threshold.
- English (`translations/en.json`) + Spanish (`translations/es.json`); empty `config`/`options`/`entity` keys for now.
- Brand icon is an original simple sun — **not** the Salicru trademark logo.
- Never copy code from the community add-on (it has no licence).
- `hacs.json` `homeassistant` floor `2026.11.0`; no `content_in_root`, no `render_readme`.

## Review Focus

1. `manifest.json` must be strict JSON with every key correctly typed (`config_flow` boolean, `categories`/`connectivity` lists, `iot_class` a valid enum value) — otherwise hassfest fails. → pinned in Task 2.
2. `translations/en.json` and `es.json` must be valid JSON with no trailing commas and no `TBD` from a missing `## Purpose` — otherwise hassfest/archive fails. → pinned in Task 3.
3. `brand/icon.png` must be a real PNG (not a text placeholder) and must not reproduce the Salicru logo. → pinned in Task 4.
4. Both CI workflows must trigger on `push` and `pull_request` and both jobs must be required to pass, or a broken package can merge. → pinned in Task 5.
5. `hacs.json` must contain only valid keys (`name`, `homeassistant`) — a stray `content_in_root` or `render_readme` changes install semantics. → pinned in Task 2.

---

## Task 1: Package layout and constants

**Files:**
- Create: `custom_components/salicru_equinox/const.py`
- Create: `custom_components/salicru_equinox/__init__.py`
- Create: `custom_components/salicru_equinox/config_flow.py`
- Create: `custom_components/salicru_equinox/coordinator.py`
- Create: `custom_components/salicru_equinox/api.py`
- Create: `custom_components/salicru_equinox/sensor.py`
- Create: `custom_components/salicru_equinox/binary_sensor.py`

**Interfaces:**
- Consumes: nothing (first task).
- Produces: `const.DOMAIN`, `const.BASE_URL`, `const.API_URL`, `const.POLL_INTERVAL`, `const.MIN_POLL_INTERVAL`, `const.STALE_THRESHOLD`, `const.USER_AGENT` — used by Changes 2–6. Module files exist so later changes can fill them without touching layout.

- [x] **Step 1: Create `custom_components/salicru_equinox/const.py` with the frozen constants**

```python
"""Constants for the Salicru Equinox integration."""

from datetime import timedelta

DOMAIN = "salicru_equinox"

# EQUINOX cloud platform endpoints (PRD §4 / D2).
BASE_URL = "https://equinox.salicru.com"
API_URL = "https://api.equinox.salicru.com"

# Polling defaults, seconds (D12).
POLL_INTERVAL = 300
MIN_POLL_INTERVAL = 60

# A sample older than this is considered stale (D6).
STALE_THRESHOLD = timedelta(hours=2)

# Static User-Agent naming the integration (no secrets).
USER_AGENT = "SalicruEquinox/1.0.0"
```

- [x] **Step 2: Create the six stub modules (docstring only, valid Python)**

Create `__init__.py`, `config_flow.py`, `coordinator.py`, `api.py`, `sensor.py`, and `binary_sensor.py`, each containing only a one-line module docstring naming its future responsibility, e.g. `"""Salicru Equinox integration."""` for `__init__.py`, `"""Placeholder for Change 2: the cloud API client."""` for `api.py`, and analogous docstrings for `config_flow.py` (Change 3), `coordinator.py` (Change 4), `sensor.py` (Change 5), `binary_sensor.py` (Change 6).

- [x] **Step 3: Verify the package imports**

Run: `python3 -c "import sys; sys.path.insert(0, 'custom_components'); import salicru_equinox.const as c; assert c.DOMAIN == 'salicru_equinox' and c.POLL_INTERVAL == 300 and c.MIN_POLL_INTERVAL == 60"`
Expected: exit code 0, no output.

  No new test: stub modules define no behavior; the import + constant assertions above are the only check available and are the exact values later changes consume.

- [x] **Step 4: Commit**

```bash
git add custom_components/salicru_equinox/
git commit -m "feat: add salicru_equinox package skeleton and constants"
```

---

## Task 2: Manifest and HACS metadata

**Files:**
- Create: `custom_components/salicru_equinox/manifest.json`
- Create: `hacs.json`

**Interfaces:**
- Consumes: none (self-contained metadata).
- Produces: a loadable domain `salicru_equinox` that hassfest and HACS validation accept.

- [x] **Step 1: Create `custom_components/salicru_equinox/manifest.json` with the exact §7 key set**

```json
{
  "domain": "salicru_equinox",
  "name": "Salicru Equinox",
  "categories": ["energy"],
  "codeowners": ["@javimb"],
  "config_flow": true,
  "connectivity": ["cloud"],
  "documentation": "https://github.com/javimb/salicru-equinox-ha",
  "integration_type": "hub",
  "iot_class": "cloud_polling",
  "issue_tracker": "https://github.com/javimb/salicru-equinox-ha/issues",
  "requirements": [],
  "version": "1.0.0"
}
```

No `author` key. `requirements` is an empty list (HA ships everything this skeleton needs).

- [x] **Step 2: Create root `hacs.json` with only the valid keys**

```json
{
  "name": "Salicru Equinox",
  "homeassistant": "2026.11.0"
}
```

No `content_in_root`, no `filename`, no `render_readme`.

- [x] **Step 3: Verify both files parse and conform**

Run: `python3 -c "import json; m=json.load(open('custom_components/salicru_equinox/manifest.json')); assert m['domain']=='salicru_equinox' and m['config_flow'] is True and m['iot_class']=='cloud_polling' and 'author' not in m; h=json.load(open('hacs.json')); assert set(h)=={'name','homeassistant'} and h['homeassistant']=='2026.11.0'"`
Expected: exit code 0.

  No new test: metadata files have no behavior; this command asserts the exact keys/values hassfest + HACS validation require (Review Focus 1 and 5). The full gate is the actions in Task 5.

- [x] **Step 4: Commit**

```bash
git add custom_components/salicru_equinox/manifest.json hacs.json
git commit -m "feat: add manifest and hacs metadata"
```

---

## Task 3: Translation stubs

**Files:**
- Create: `custom_components/salicru_equinox/translations/en.json`
- Create: `custom_components/salicru_equinox/translations/es.json`

**Interfaces:**
- Consumes: none.
- Produces: `translations/` directory that hassfest validates; Changes 3/5/6 fill in real keys.

- [x] **Step 1: Create `translations/en.json` with minimal config-flow step content**

```json
{
  "config": {
    "step": {
      "user": {
        "title": "Connect to Salicru Equinox"
      }
    }
  },
  "options": {
    "step": {
      "init": {
        "title": "Salicru Equinox options"
      }
    }
  },
  "entity": {}
}
```

- [x] **Step 2: Create `translations/es.json` with the same minimal config-flow step content**

Identical content to `en.json` (the Spanish text arrives in Change 3/5/6).

- [x] **Step 3: Verify both parse as strict JSON with the three section keys**

Run: `python3 -c "import json; assert all(list(json.load(open(p)))==['config','options','entity'] for p in ('custom_components/salicru_equinox/translations/en.json','custom_components/salicru_equinox/translations/es.json'))"`
Expected: exit code 0.

  No new test: translation stubs are data, not behavior. This asserts valid JSON with the three top-level `config`/`options`/`entity` keys; hassfest additionally requires `config.step` and `options.step` content (Review Focus 2), which the CI gate in Task 5 verifies.

- [x] **Step 4: Commit**

```bash
git add custom_components/salicru_equinox/translations/
git commit -m "feat: add translation stubs (en/es)"
```

---

## Task 4: Brand icon, licence, and code ownership

**Files:**
- Create: `custom_components/salicru_equinox/brand/icon.png`
- Create: `LICENSE`
- Create: `CODEOWNERS`

**Interfaces:**
- Consumes: none.
- Produces: a non-trademark brand icon (D8), the MIT `LICENSE` (D10), and the `CODEOWNERS` handle.

- [x] **Step 1: Create the brand icon `brand/icon.png` as a real PNG**

Generate a small (e.g. 256×256) original simple-sun PNG. It must be an actual PNG image file — not a text placeholder — and must be an original sun graphic, never the Salicru trademark logo (D8).

- [x] **Step 2: Create the MIT `LICENSE` with the human author**

Standard MIT licence text with `Copyright (c) 2026 Javi Imbernón`.

- [x] **Step 3: Create `CODEOWNERS` with the maintainer handle**

```
* @javimb
```

- [x] **Step 4: Verify the icon is a genuine PNG**

Run: `file custom_components/salicru_equinox/brand/icon.png`
Expected: output reports `PNG image data`, not `ASCII text` or `empty`.

  No new test: the licence and CODEOWNERS are fixed legal text, and the icon is a binary asset with no behavior — `file` confirms the lone checkable property (Review Focus 3).

- [x] **Step 5: Commit**

```bash
git add custom_components/salicru_equinox/brand/icon.png LICENSE CODEOWNERS
git commit -m "feat: add MIT licence, brand icon, and codeowners"
```

---

## Task 5: CI validation gates

**Files:**
- Create: `.github/workflows/hassfest.yaml`
- Create: `.github/workflows/hacs.yaml`

**Interfaces:**
- Consumes: the package from Tasks 1–4.
- Produces: the two required-passing CI gates (hassfest + HACS/Marketplace validation).

- [x] **Step 1: Create `.github/workflows/hassfest.yaml`**

```yaml
name: Validate with hassfest

on:
  push:
  pull_request:

jobs:
  validate:
    runs-on: ubuntu-latest
    name: Hassfest validation
    steps:
      - name: Check out the repository
        uses: actions/checkout@v4
      - name: Run hassfest
        uses: home-assistant/actions/hassfest@master
```

- [x] **Step 2: Create `.github/workflows/hacs.yaml`**

```yaml
name: Validate with HACS

on:
  push:
  pull_request:

jobs:
  validate:
    runs-on: ubuntu-latest
    name: HACS validation
    steps:
      - name: Check out the repository
        uses: actions/checkout@v4
      - name: Run HACS validation
        uses: hacs/action@main
        with:
          category: integration
```

- [x] **Step 3: Verify the workflows are structurally valid YAML**

Run: `python3 -c "import yaml,sys; [yaml.safe_load(open(p)) for p in ('.github/workflows/hassfest.yaml','.github/workflows/hacs.yaml')]"`
Expected: exit code 0 (files parse as valid YAML). If `pyyaml` is unavailable, a visual check that both trigger on `push` and `pull_request` and reference `home-assistant/actions/hassfest@master` / `hacs/action@main` with `category: integration`.

  No new test: these are declarative CI configs. YAML validity plus the `push`/`pull_request` triggers are the only locally checkable properties (Review Focus 4). The actual pass/fail runs on GitHub when pushed.

- [x] **Step 4: Commit**

```bash
git add .github/workflows/
git commit -m "ci: add hassfest and HACS validation workflows"
```

---

## Task 6: Skeleton README

**Files:**
- Create: `README.md`

**Interfaces:**
- Consumes: none.
- Produces: a placeholder README (full documentation is Change 7).

- [x] **Step 1: Create `README.md` with title + one-line description**

A level-1 heading `# Salicru Equinox` followed by a single sentence: a read-only Home Assistant custom integration that reads an EQUINOX2 solar inverter from the Salicru EQUINOX cloud and exposes it as native energy entities. Full install/config/energy-setup docs arrive in Change 7.

- [x] **Step 2: Verify the file is non-empty**

Run: `test -s README.md`
Expected: exit code 0.

  No new test: the skeleton README is documentation with no behavior; `test -s` confirms it is not left empty.

- [x] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: add skeleton README"
```

---

## Final verification (after all tasks)

- [ ] Run both CI workflows by pushing the branch (or a PR) and confirm `hassfest` and `HACS validation` both report green.
- [x] Confirm `openspec validate project-scaffolding --type change` reports the specs/plan artifacts valid.
