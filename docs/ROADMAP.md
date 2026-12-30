# Roadmap — Salicru Equinox for Home Assistant

*Implements: [`docs/PRD.md`](PRD.md) · rev. 2026-12-28 · status: ready for implementation*

This document splits the PRD into a sequence of **OpenSpec changes**. Each section is one change.
Each change fits a single `openspec` change (proposal → specs → design → tasks → apply →
verify → archive). The changes are ordered by dependency. Implement them in order.

> **How to execute:** start each change with `/opsx:new` (or `openspec new change`). The
> `openspec-superpowers` schema is active in this repo. So each change flows
> brainstorm → design → proposal → specs → plan → apply → verify → retrospective → PR.
> Apply uses git worktrees + `subagent-driven-development` (TDD per task).

**Global constraints (apply to every change):**

- Domain `salicru_equinox`; package `custom_components/salicru_equinox/`; repo `salicru-equinox-ha`.
- Name "Salicru Equinox"; licence MIT; version `1.0.0`; `codeowners` = maintainer handle; no `author` key in the manifest.
- Read-only: no writes, no zero-injection control, no inverter settings (D3).
- No battery entities; ignore `dailyBattery*`, `stateOfCharge`, `powerBattery`, `powerBackup`, `dailyGenerationPV`, `powerDailyGenerationPV`, `dailyTake`, `dailyConsumptionGrid`, `gridEnergy`, `hasSomePRMeasure`, `plantPR`, `invertersPR`, `irr`.
- Expose API fields **as-is**; never derive one field from another (§8).
- No secrets in logs: never log the password, the `raw-token`, or full responses.
- English source language (`translations/en.json`) + Spanish (`translations/es.json`); README in English with a short Spanish section (D9).
- Never copy code from the community add-on (it has no licence).

---

## Change 1 — Project scaffolding & packaging

**PRD refs:** §2 (UI-only install, any HA install type), §5 (layout), §7 (repo/packaging),
D1, D8, D10, D11.

**Goal:** an installable custom-integration skeleton. Its CI gates pass. HACS can load it.

**Status:** Implemented — archived `2026-12-29-project-scaffolding`.

**Working items:**

- [x] Create `custom_components/salicru_equinox/` layout: `manifest.json`, `const.py`,
      `__init__.py`, `config_flow.py`, `coordinator.py`, `api.py`, `sensor.py`,
      `binary_sensor.py`, `brand/icon.png`, `translations/en.json`, `translations/es.json`.
- [x] `const.py`: `DOMAIN = "salicru_equinox"`, endpoints
      (`https://equinox.salicru.com`, `https://api.equinox.salicru.com`), defaults
      (`POLL_INTERVAL = 300`, `MIN_POLL_INTERVAL = 60`, `STALE_THRESHOLD` 2 h), static `User-Agent`.
- [x] `manifest.json` per §7: `domain`, `name: "Salicru Equinox"`, `version: "1.0.0"`,
      `documentation`, `issue_tracker`, `codeowners`, `requirements` (stdlib/none),
      `integration_type: "hub"`, `config_flow: true`, `iot_class: "cloud_polling"`,
      `categories: ["energy"]`, `connectivity: ["cloud"]`. No `author` key.
- [x] `hacs.json`: `{"name": "Salicru Equinox", "homeassistant": "2026.11.0"}` (no `content_in_root`, no `render_readme`).
- [x] `LICENSE` (MIT, human author) and `brand/icon.png` (simple sun — **not** the Salicru trademark logo, D8).
- [x] `.github/workflows/`: **hassfest** and **HACS/Marketplace validation** actions.
- [x] Skeleton `README.md` (title + one-line description) and `translations` stubs (empty `entity`/`config`/`options` keys).

**Acceptance:** the `hassfest` and HACS validation actions pass on CI; `manifest.json` + `hacs.json` accepted.
**Depends on:** — (first).

---

## Change 2 — Cloud API client (authentication + data fetch)

**PRD refs:** §4 (API reference), §5 (`api.py`), D2, D3.

**Goal:** a thin async HTTP client. It authenticates with NextAuth and fetches `realTime` and `plant`.

**Status:** Implemented — archived `2026-12-30-cloud-api-client`.

**Working items:**

- [x] `api.py`: CSRF fetch (`GET /api/auth/csrf`, keep the cookie jar), credentials callback
      (`POST /api/auth/callback/credentials`, form-encoded, `Origin`/`Referer` headers),
      capture the `raw-token` cookie (JWT).
- [x] Authenticated GETs: `Authorization: Bearer <raw-token>` **and** `Platform-Referer: EquinoxWeb`.
- [x] Methods: `get_real_time(plant_id)` → `/plants/{id}/realTime`, `get_plant(plant_id)` → `/plants/{id}`.
- [x] Session reuse: keep `raw-token` (JWT with `exp`); re-login when it expires.
- [x] Login success = `raw-token` cookie present **and** the first API call returns 200 (HTTP 200 alone is not enough).
- [x] No secret logging; static `User-Agent`; do **not** call `POST /plants` or plant-list endpoints.
- [x] `tests/` fixtures: sanitised JSON for `/plants/{id}/realTime` and `/plants/{id}`
      (no real addresses/coordinates/emails/plant IDs/serial numbers). Mock the HTTP client.
- [x] Tests: CSRF → login → GET flow, `raw-token` extraction, re-login on expiry, error surfacing (network/5xx/401).

**Acceptance:** the client authenticates and returns parsed JSON for both endpoints; tests pass; secrets are never logged.
**Depends on:** Change 1 (package + `const.py`).

---

## Change 3 — Config, reauth & options flows

**PRD refs:** §2 (one entry per plant), §5 (config flow), D3, D12.

**Goal:** a single-step UI config flow with a connection test, plus reauth and options flows.

**Status:** Implemented — archived `2026-12-30-config-flows`.

**Working items:**

- [x] `config_flow.py`: single step `email`, `password`, `plant_id` (positive integer, spaces stripped).
- [x] Connection test before save, mapping errors: `invalid_auth` (login fails),
      `invalid_plant` (plant 401/404 for the account), `cannot_connect` (network/5xx).
- [x] `unique_id = str(plant_id)`.
- [x] Reauth flow: `email` (prefilled) + `password`.
- [x] Options flow: `poll_interval` (int seconds, min 60, default 300).
- [x] Config-entry title + plant device name: `plant.name` (fallback `Salicru Equinox {plant_id}`).
- [x] `translations/en.json` + `es.json`: config/options/reauth step labels and error strings.
- [x] Tests: each error path, `unique_id`, reauth prefilled email, options validation (min 60).

**Acceptance:** the flow validates and stores an entry; all error paths map correctly; tests pass.
**Depends on:** Change 2 (the connection test uses the API client).

---

## Change 4 — Data coordinator (refresh, staleness, session handling)

**PRD refs:** §5 (coordinator), §6 (availability truth table, D6), §8 (night behaviour), D6, D12.

**Goal:** a `DataUpdateCoordinator` with an all-or-nothing refresh, the 2 h staleness rule, and auth escalation.

**Status:** Implemented — archived `2026-12-30-data-coordinator`.

**Working items:**

- [x] `coordinator.py`: `DataUpdateCoordinator[SalicruEquinoxData]`; each refresh does
      `realTime` + `plant` (two GETs, same session), **all-or-nothing** — any failure raises
      `UpdateFailed` and keeps the previous snapshot.
- [x] Data model + **defensive parsing** for every field: `timestamp`, `daily*`, `power*`,
      `inverterAlarms`, `errorMessages` (JSON-encoded string), `plant.devices`, `plant.status`
      → never an exception (missing/null → treat as stale/empty).
- [x] Staleness helper: the sample is stale when `timestamp` is missing/null or older than **2 h**.
- [x] Auth escalation: on an API **401 → re-login once**; `ConfigEntryAuthFailed` only when re-login
      cannot produce a `raw-token` (bad credentials). Network/5xx and plant-endpoint 401/403/404
      stay `UpdateFailed` (no reauth).
- [x] Options update listener: on `poll_interval` change, set `coordinator.update_interval` and request a refresh.
- [x] `async_unload_entry` in `__init__.py`: unload platforms, cancel the coordinator timer.
- [x] Polite client: one cycle per interval, never below 60 s.
- [x] Tests: all-or-nothing (one endpoint fails → no partial update), the 2 h staleness rule
      (including "the timestamp keeps advancing overnight → the rule does not fire", §8), 401 → re-login
      once → `ConfigEntryAuthFailed`, network error → `UpdateFailed`, defensive parsing of null/missing fields.

**Acceptance:** the coordinator refreshes correctly; staleness + auth escalation covered by tests.
**Depends on:** Change 3 (entry data) + Change 2 (client).

---

## Change 5 — Sensor platform (plant sensors + inverter power)

**PRD refs:** §5 (devices, unique_id), §6 (entities), §8 (night behaviour), D4, D5, D7.

**Goal:** all plant-level sensors with correct `device_class`/`state_class`/units/precision/availability.

**Status:** Implemented — archived `2026-12-30-sensor-platform`.

**Working items:**

- [x] `sensor.py` — 12 fixed sensors + N `inverter_power` sensors, per §6:
      `plant_power`, `inverter_power`, `daily_generation`, `daily_consumption`, `import_energy`,
      `export_energy`, `self_consumption`, `grid_power`, `plant_demand`, `alarm_count`, `alarms`,
      `plant_status`, `last_update`.
- [x] Energy sensors `daily_generation`/`daily_consumption`/`import_energy`/`export_energy`/
      `self_consumption`: `device_class: energy`, `state_class: total_increasing`, unit kWh (D4).
- [x] Power sensors: `device_class: power`, `state_class: measurement`, unit kW; display precision 3 (kW) / 2 (kWh).
- [x] Explicit `native_unit_of_measurement` on every sensor (device_class alone sets no unit).
- [x] Availability truth table: `CoordinatorEntity` + staleness rule for measurement/energy +
      `last_update`; diagnostics (`alarm_count`, `alarms`, `plant_status`) available while the refresh succeeds.
- [x] `alarms`: JSON-encoded list; `unknown` when empty. `plant_status`: pass through
      `NORMAL`/`WARNING`/`OFFLINE` (do not map, do not treat WARNING as an alarm — §8).
- [x] `last_update`: `timestamp` epoch ms → timezone-aware **UTC** datetime, `device_class: timestamp`.
- [x] Device model + **unique_id scheme**: plant device (identifiers `(DOMAIN, str(plant_id))`,
      manufacturer `Salicru`, model `devices[0].inverters[0].model`, `sw_version` `devices[0].firmware`,
      serial `devices[0].iotId` → fallback `inverters[0].sn`); inverter sub-device (`via_device` plant,
      identifiers `(DOMAIN, f"{plant_id}_{sn}")`, serial `inverters[].sn`), matched to
      `invertersProps[]` by `serialNumber` (fallback: index; no match → no sub-device/sensor).
      `unique_id`: `f"{plant_id}_{key}"` / `f"{plant_id}_{inverter_sn}_inverter_power` (never name-derived).
- [x] `entity_category: diagnostic` for diagnostics; `entity_registry_enabled_by_default` normal.
- [x] `translations` entity names (en/es).
- [x] Sanitised alarm-list samples in `tests/`.
- [x] Tests: states, units, `device_class`, `state_class`, `unique_id`s, device info, staleness
      availability, defensive parsing, as-is values (§8), `isUpdated:false` still shows data.

**Acceptance:** all sensors are exposed with correct semantics; Energy-dashboard sensors work out of the box; tests pass.
**Depends on:** Change 4 (data model + coordinator).

---

## Change 6 — Binary sensor (plant connected)

**PRD refs:** §5 (`binary_sensor.py`), §6 (`plant_connected`), §8 (night behaviour), D6, D7.

**Goal:** a `plant_connected` binary sensor that encodes connectivity.

**Status:** Implemented — archived `2026-12-30-plant-connectivity`.

**Working items:**

- [x] `binary_sensor.py`: `plant_connected`, `device_class: connectivity`.
- [x] State: `on` only when `timestamp` is fresh **and** `plant.devices` is non-empty **and** every
      device `status == "CONNECTED"`; otherwise `off`. Missing/null/empty `plant.devices` → `off`.
- [x] Availability: stays available even with a stale sample (reports `off` instead of `unavailable`).
- [x] Reuse the plant device info from Change 5.
- [x] `translations` entity name (en/es).
- [x] Tests: on/off logic, stale-but-available, empty-devices → off, §8 (devices stay CONNECTED /
      `hasHeartbeat` true / `inverterAlarms` empty after sunset).

**Acceptance:** the binary sensor follows the truth table; tests pass.
**Depends on:** Change 5 (device info).

---

## Change 7 — Documentation & release

**PRD refs:** §7 (README, energy setup, automation, disclaimer), §9 (references), D5, D8, D9, D10, D11.

**Goal:** complete documentation and a tagged `1.0.0` release.

**Status:** Implemented — archived `2026-12-30-release-docs`; tag `1.0.0`.

**Working items:**

- [x] `README.md` — install steps via Marketplace URL; configuration (Plant ID from
      `equinox.salicru.com/plant/<id>/measures`); note it is **monitoring, not real-time control**
      (5-min cadence); optional hardening (a dedicated EQUINOX account as `sharedUser`).
- [x] README **Energy panel setup** (step by step): sidebar → Energy / Settings → Dashboards →
      Energy; `daily_generation` → Solar production, `import_energy` → Grid consumption,
      `export_energy` → Grid return; explain why `daily_consumption` is **not** added
      (consumption = solar + import − export; adding it double counts). kW sensors have no slot.
      **Superseded by HA 2026.12:** power sensors now have Energy panel slots — see the README
      **Energy panel setup** section (`grid_power` in **Power measurement**, positive = importing,
      negative = exporting; `plant_power` in **Solar production power**). Refs #14, PR #16.
- [x] Example automation: alert when `plant_power` is 0 at midday while the sun is up.
- [x] D8 disclaimer: unofficial, uses Salicru's private web API, can break at any time, no affiliation.
- [x] Short Spanish section in the README (D9).
- [x] `CHANGELOG.md` (optional) and a references section (§9).
- [x] Verify the `manifest.json` `version` matches the release tag; tag `1.0.0` (SemVer).
- [x] Final gates: hassfest + HACS validation + full pytest suite green.

**Acceptance:** README complete per §7; release `1.0.0` tagged; all CI gates green.
**Depends on:** Changes 1–6.

---

## Traceability

| PRD section / decision | Change(s) |
|---|---|
| §2 Goals & non-goals | 1, 3, 5, 7 (non-goals → global constraints) |
| §3 D1 (custom integration) | 1 |
| §3 D2 (cloud API), D3 (read-only) | 2 |
| §3 D4 (energy/`total_increasing`) | 5 |
| §3 D5 (Energy dashboard, no double count) | 5, 7 |
| §3 D6 (2 h staleness rule) | 4, 5, 6 |
| §3 D7 (diagnostics only) | 5, 6 |
| §3 D8 (icon + disclaimer) | 1, 7 |
| §3 D9 (en + es translations) | 1, 3, 5, 6, 7 |
| §3 D10 (repo/domain/licence/codeowners) | 1 |
| §3 D11 (Marketplace distribution) | 1, 7 |
| §3 D12 (`poll_interval` 300/60) | 3, 4 |
| §4 API reference (auth + endpoints) | 2 |
| §5 Integration design | 2, 3, 4, 5, 6 |
| §6 Entities + availability truth table | 5, 6 |
| §7 Repo, packaging, quality gates | 1, 5 (tests), 7 |
| §8 Night behaviour | 4, 5, 6 |
| §9 References | 7 |
