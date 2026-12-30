# PRD — Salicru Equinox for Home Assistant

*Status: ready for implementation · rev. 2026-12-28*

*Delivery method: custom integration (decided; see §3, D1).*

Read-only Home Assistant custom integration. It reads the data of a Salicru **EQUINOX2** solar
inverter from the EQUINOX cloud platform. It shows the data as native HA entities. These entities
work in the Energy dashboard. The integration uses **no MQTT** and **no add-on**.

---

## 1. Context

- **Hardware**: Salicru **EQX2 6002-T** (EQUINOX2 T series, three-phase, 6 kW), `phase: TRI`,
  `connectivity: ON_GRID`. The reference install has the 24 h monitoring kit (485/WIFI 24H module +
  energy meter). So the cloud account shows generation, consumption, import and export.
- **Plant**: a numeric Plant ID identifies it. You see the ID in the web URL, for example
  `https://equinox.salicru.com/plant/<plant_id>/measures`. `plantType: GRID`, residential.
  **Ownership**: the installer may own the plant. The user's account is in `sharedUsers`. Reading
  with a shared account works the same way.
- **Home Assistant**: the reference setup is HA OS on a Raspberry Pi, core `2026.12.2`. Marketplace
  (HACS) is built in since 2026.11. No MQTT broker is used or needed.
- **Model coverage**: only the EQX2 6002-T (T series) is tested. Other EQUINOX2 models (S/SX,
  HSX/HT) likely work if they expose the same cloud API. They are untested (best-effort).
- There is **no official or community integration** for Salicru inverters (only UPS integrations).
  A community *add-on* (`aeespigares/salicru-equinox-ha`, v1.1.12) exists. But it needs Mosquitto
  and publishes kWh sensors without `state_class`. So you cannot use them in the Energy dashboard.

## 2. Goals and non-goals

**v1 goals**

- One config entry per plant (Plant ID typed by the user). N inverters per plant are supported.
- Native sensors with correct `device_class` / `state_class`. They work in the Energy dashboard
  out of the box (no `utility_meter` / template helpers).
- Works on any HA install type (custom integration, not an add-on).
- Installable **from the UI only** (Marketplace / HACS custom repository). No file copying.

**Non-goals (v1)**

- No writes: no zero-injection control, no inverter settings.
- No battery entities (the inverter has none; the fields are all 0).
- No per-hour history of its own (the HA recorder provides it).
- No multi-plant UI (multiple config entries cover it).
- No alerts inside the integration (ship one example automation in the README instead).

## 3. Decisions (ADR-style)

| #   | Decision                                                                                                                                                                                                                                                              | Why                                                                                                                                                                                                                               |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| D1  | **Custom integration** (`custom_components/salicru_equinox`), not an add-on                                                                                                                                                                                           | An add-on cannot create native entities. It can only push states over the REST API (no `device_class`/`state_class` semantics) or use MQTT Discovery. MQTT is out of scope.                                                      |
| D2  | **Data source: Salicru cloud API** (`equinox.salicru.com` + `api.equinox.salicru.com`)                                                                                                                                                                                | Local Modbus RS485 will not work: the register map is not public and the 24 h kit is already the bus master. The cloud API gives everything the official app shows.                                                               |
| D3  | **Read-only**, one plant per entry                                                                                                                                                                                                                                    | Smallest useful scope. The API is private. Read endpoints are confirmed working (see §4).                                                                                                                                         |
| D4  | Daily kWh sensors as `device_class: energy`, `state_class: total_increasing`                                                                                                                                                                                          | `dailyGeneration` is a per-day counter (confirmed within the day: 6.4 at 13:53 → 6.7 at 14:01). The midnight reset is **measured** (§8: at 00:30 the daily fields are 0). HA handles resets of `total_increasing` sensors. No extra helpers needed. |
| D5  | Energy dashboard: `dailyGeneration` → Solar production; `importEnergy` / `exportEnergy` → Grid (import/export). **Do not add `dailyConsumption`** to the dashboard. HA computes consumption as solar + import − export. Adding it would double count.                 | Avoid double counting.                                                                                                                                                                                                            |
| D6  | **Stale sample rule**: if `timestamp` (sample epoch) is older than **2 h**, the measurement/energy sensors and `last_update` become `unavailable`. `plant_connected` reports `off` instead of becoming unavailable; diagnostics stay available while the API answers (§6). | The night behaviour is measured (§8): `timestamp` keeps advancing overnight, so the rule does not fire at night.                                                                                                                 |
| D7  | Diagnostics limited to: **Alarm count**, **Alarms** (text), **Plant status**, **Last update** (timestamp), **Plant connected** (binary). No «inverter count» entity, no «API communication» entity.                                                                    | Availability already encodes connectivity.                                                                                                                                                                                        |
| D8  | Own icon (`brand/icon.png`, simple sun, **not** the Salicru trademark logo) and a README disclaimer: unofficial, uses Salicru's private web API, can break at any time, no affiliation.                                                                               | Legal hygiene.                                                                                                                                                                                                                    |
| D9  | English is the source language (`translations/en.json`) plus `translations/es.json`; README in English with a short Spanish section.                                                                                                                                  | Marketplace audience; HA convention.                                                                                                                                                                                              |
| D10 | Repo `salicru-equinox-ha`, domain `salicru_equinox`, name «Salicru Equinox», licence **MIT**, version `1.0.0`; `codeowners` = the maintainer's GitHub handle (the manifest has no `author` key: the human author goes in README/LICENSE). Code written from scratch — the community add-on has **no licence**, do not copy its code. | Ownership + clean licence.                                                                                                                                                                                                        |
| D11 | Distribution: GitHub repo added from the Marketplace with its URL; request default-catalogue inclusion once stable.                                                                                                                                                   | UI-only install from day one.                                                                                                                                                                                                     |
| D12 | `poll_interval` option: default **300 s**, minimum **60 s**                                                                                                                                                                                                           | Cloud resolution is ~5 min (the app refreshes at that cadence).                                                                                                                                                                   |

## 4. API reference (verified with real calls, HTTP 200)

### Authentication — NextAuth on `https://equinox.salicru.com`

1. `GET https://equinox.salicru.com/api/auth/csrf` → `{"csrfToken": "..."}` (keep the cookie jar!).
2. `POST https://equinox.salicru.com/api/auth/callback/credentials`
   - `Content-Type: application/x-www-form-urlencoded`
   - body: `email`, `password`, `redirect=false`, `csrfToken`, `callbackUrl=https://equinox.salicru.com/`, `json=true`
   - headers: `Origin: https://equinox.salicru.com`, `Referer: https://equinox.salicru.com/login`
   - the response body does not matter; the session is the **`raw-token` cookie** (JWT, RS256, ~2 KB).
3. Every API call: `Authorization: Bearer <raw-token>` **and** `Platform-Referer: EquinoxWeb`.

Notes: no endpoint lists the user's plants (`GET /plants` → 405; `/plants/me`, `/users/me/plants`,
`/plants/list`, `/plants?userId=…` → 404/403). The user must type the **Plant ID**. It is the number
in the web URL: `https://equinox.salicru.com/plant/<plant_id>/measures`.
`/users/me` exists (200) but is not needed. **Do not call `POST /plants`** (probe → 500, creates nothing).

### `GET https://api.equinox.salicru.com/plants/{plant_id}/realTime`

Relevant fields (example values from a real call; units confirmed):

| Field | Example | Meaning / unit |
|---|---|---|
| `dailyGeneration` | 6.4 | energy generated today, kWh |
| `dailyConsumption` | 4.8 | energy consumed today, kWh |
| `selfConsumption` | 0.4 | solar energy consumed on site today, kWh |
| `importEnergy` | 4.4 | energy imported from the grid today, kWh |
| `exportEnergy` | 6.0 | energy exported to the grid today, kWh |
| `powerDailyGeneration` | 1.73 | instantaneous plant production, kW |
| `powerDailyConsumption` | 0.58 | instantaneous plant demand, kW |
| `powerSelfConsumption` | 0.58 | instantaneous self-consumption, kW |
| `gridPower` | −1.15 | instantaneous grid exchange, kW; **negative = exporting**, positive = importing |
| `inverterAlarms` | `[]` | list of alarms |
| `errorMessages` | `"[]"` | **JSON-encoded string**, not a list — parse defensively |
| `isUpdated` | `true` | whether the platform considers the data current |
| `timestamp` | `1798375990724` | epoch ms of the sample (use this one) |
| `lastUpdate` | `0` | **not usable** (always 0 in realTime) |
| `invertersProps[]` | `[{"serialNumber":"SN0000000000","outputPower":1.73,"isHybrid":false}]` | per inverter: serial and instantaneous power (kW) |
| `moneySavingByGeneration`, `moneySavingCompensation`, `co2`, `unburnedCoal`, `plantedTrees`, `icebergMeltingAvoided` | e.g. 1038.4 / 601.4 / 6814.95 | lifetime totals (not exposed in v1) |
| `dailyBatteryCharge`, `dailyBatteryDischarge`, `stateOfCharge`, `powerBattery`, `powerBackup`, `dailyGenerationPV`, `powerDailyGenerationPV`, `dailyTake`, `dailyConsumptionGrid`, `gridEnergy` | 0 | no battery / no separate PV meter; ignore |
| `hasSomePRMeasure`, `plantPR`, `invertersPR`, `irr` | false / null / null / 0 | not measured; ignore |

Consistency check (same sample): `6.4 = 0.4 + 6.0` (generation = self-consumption + export) and
`4.8 = 4.4 + 0.4` (consumption = import + self-consumption). See §8 for the night-time caveat.

Other fields present: `name`, `ownerId`, `address`, `latitude`, `longitude`, `type`, `currency`,
tariff fields (`price`, `paidPrice`), `isZeroInjectionEnabled`/`isZeroInjectionApplied`,
`connectStatus`, `sharedUsers`, `plantSnapshotType` (`MANAGER`), `createdAt`.

### `GET https://api.equinox.salicru.com/plants/{plant_id}`

- `status`: `NORMAL` (also seen: WARNING / OFFLINE per the platform vocabulary).
- `devices[0]`: `{id: 12345, iotId: "AP_0000000000-000", status: "CONNECTED", type: "MANAGER",
  firmware: "x.y.z", isOutdated: false, hasHeartbeat: true, lastUpdated: <epoch ms>}`.
- `devices[0].inverters[0]`: `{sn: "SN0000000000", snSw: "0000000000000000", model: "EQX2 6002-T",
  connectivity: "ON_GRID", phase: "TRI", alias: null, powerDailyGeneration: 1.73}`.
- Also: `plantType` `GRID`, `timezone` (IANA name), `timezoneOffset`, `createdAt`, `owner`
  (`userId`, `email`, `id`), `sharedUsers`, `isUpdated`, `subscribedToAlarms`, `moneySaving`,
  `co2Saving`, `invertersPeakPower` `[]`, `installedBy` `[]`.

## 5. Integration design

```
custom_components/salicru_equinox/
  __init__.py          # entry setup: coordinator, forward to sensor/binary_sensor
  config_flow.py       # config + options (and reauth) flows
  coordinator.py       # NextAuth login + session, fetches realTime & plant
  api.py               # thin async HTTP client (CSRF, login, GET) — no secret logging
  sensor.py            # sensors (see §6)
  binary_sensor.py     # plant connected (connectivity)
  const.py             # DOMAIN = "salicru_equinox", endpoints, defaults
  manifest.json
  brand/icon.png
  translations/en.json
  translations/es.json
```

**Config flow** (single step): `email`, `password`, `plant_id` (validated as a positive integer,
spaces stripped), with a connection test before saving. Errors: `invalid_auth` (login fails),
`invalid_plant` (plant 401/404 for that account), `cannot_connect` (network/5xx).
`unique_id = str(plant_id)`. The reauth flow asks for `email` (prefilled) + `password`.
Options flow: `poll_interval` (int seconds, min 60, default 300).
Config entry title and plant device name: `plant.name` (fallback `Salicru Equinox {plant_id}`).
Sub-device name `Inverter {sn}` (fallback `Inverter {index}`), model from `inverters[].model`.

**Coordinator**: `DataUpdateCoordinator[SalicruEquinoxData]`. Each refresh does `realTime` +
`plant` (two GETs, same session). It is **all-or-nothing**: if either fails, raise `UpdateFailed`
and keep the previous snapshot (no partial updates). Entities inherit `CoordinatorEntity`. Its
`available` already follows `coordinator.last_update_success` → they become `unavailable` on a
failed refresh with no extra code, **plus** the staleness rule of D6 (§6). On an API **401 →
re-login once**; `ConfigEntryAuthFailed` only when the re-login itself cannot produce a
`raw-token` (bad credentials). Network/5xx errors and plant-endpoint 401/403/404 stay
`UpdateFailed` — they do not escalate to reauth. A login counts as successful only when the
`raw-token` cookie is present **and** the first API call returns 200. The NextAuth credentials
callback may answer 200 with an error/redirect, so the HTTP status alone is not enough. Reuse the
session token between refreshes (it is a JWT with an `exp`) and re-login when it expires. **Options
update listener**: on `poll_interval` change, set `coordinator.update_interval` and request a
refresh. Implement `async_unload_entry` (unload platforms, cancel the coordinator timer).
Be a polite client: one cycle per interval, never below 60 s, static `User-Agent` naming the
integration.

**Devices**: one device per plant (identifiers `(DOMAIN, str(plant_id))`; manufacturer `Salicru`;
model from `devices[0].inverters[0].model`, e.g. `EQX2 6002-T`; `sw_version` from
`devices[0].firmware`; serial `devices[0].iotId`, fallback `devices[0].inverters[0].sn`, skip if
both are missing). Sub-device per inverter (`via_device` = the plant): identifiers
`(DOMAIN, f"{plant_id}_{sn}")`, serial `inverters[].sn`, matched to `realTime.invertersProps[]` by
`serialNumber` (fallback: same index; if neither matches, create no sub-device and no inverter
sensor). **unique_id scheme**: `f"{plant_id}_{key}"` for plant sensors and
`f"{plant_id}_{inverter_sn}_inverter_power"` for per-inverter sensors — never derived from names.

**No secrets in logs**: never log the password, the `raw-token`, or the full response.
`entity_category: diagnostic` for diagnostic sensors; `entity_registry_enabled_by_default` normal.

## 6. Entities (v1)

Count: **13 + N** with N inverters (14 for a single-inverter plant).

| Key | Name (en) | Source | Unit | `device_class` | `state_class` | Notes |
|---|---|---|---|---|---|---|
| `plant_power` | Plant power | `realTime.powerDailyGeneration` (fallback: sum of `invertersProps[].outputPower`) | kW | `power` | `measurement` | display precision 3 |
| `inverter_power` | Inverter power | `realTime.invertersProps[].outputPower` | kW | `power` | `measurement` | one sensor per inverter (attribute `serialNumber`) |
| `daily_generation` | Daily generation | `realTime.dailyGeneration` | kWh | `energy` | `total_increasing` | **Energy dashboard: solar production** |
| `daily_consumption` | Daily consumption | `realTime.dailyConsumption` | kWh | `energy` | `total_increasing` | not added to the dashboard (D5) |
| `import_energy` | Import energy | `realTime.importEnergy` | kWh | `energy` | `total_increasing` | **Energy dashboard: grid import** |
| `export_energy` | Export energy | `realTime.exportEnergy` | kWh | `energy` | `total_increasing` | **Energy dashboard: grid export** |
| `self_consumption` | Self-consumption | `realTime.selfConsumption` | kWh | `energy` | `total_increasing` | |
| `grid_power` | Grid power | `realTime.gridPower` | kW | `power` | `measurement` | + importing, − exporting |
| `plant_demand` | Plant demand | `realTime.powerDailyConsumption` | kW | `power` | `measurement` | instantaneous |
| `alarm_count` | Alarm count | `len(realTime.inverterAlarms)` | — | — | — | diagnostic |
| `alarms` | Alarms | `realTime.inverterAlarms` | — | — | — | diagnostic; state = JSON-encoded list of the alarm entries; `unknown` when the list is empty |
| `plant_status` | Plant status | `plant.status` | — | — | — | diagnostic text: `NORMAL` / `WARNING` / `OFFLINE` (pass through, do not map) |
| `plant_connected` | Plant connected | binary: all `plant.devices[].status == "CONNECTED"` | — | `connectivity` | — | binary_sensor |
| `last_update` | Last update | `realTime.timestamp` (epoch ms → timezone-aware **UTC** datetime; HA renders local time) | — | `timestamp` | — | diagnostic |

Rules — availability (one truth table):

- Every entity is a `CoordinatorEntity`. A failed refresh (network/5xx; refresh is all-or-nothing)
  makes **all** of them `unavailable` through `available = coordinator.last_update_success`.
- On a successful refresh, the measurement/energy sensors (`plant_power`, `inverter_power`,
  `daily_generation`, `daily_consumption`, `import_energy`, `export_energy`, `self_consumption`,
  `grid_power`, `plant_demand`) and `last_update` are available only while `timestamp` exists and
  is < 2 h old. A missing/null `timestamp` counts as stale → those entities are `unavailable`.
- `alarm_count`, `alarms` and `plant_status` stay available while the refresh succeeds (the
  staleness rule does not apply to them).
- `plant_connected` stays available even with a stale sample. Its state is `on` only when
  `timestamp` is fresh **and** `plant.devices` is non-empty **and** every device
  `status == "CONNECTED"`; otherwise `off`. Missing/null/empty `plant.devices` → `off`.
- Every sensor sets `native_unit_of_measurement` explicitly (kW / kWh): `device_class` alone sets
  no unit. `suggested_display_precision`: 3 for kW, 2 for kWh.
- Defensive parsing for every field: missing/null `timestamp`, `daily*`, `power*`,
  `inverterAlarms`, `plant.devices`, `plant.status` → never an exception (see availability above).
- `isUpdated` false: keep showing the data (do not mark unavailable on its own); the staleness
  rule applies.
- `errorMessages` is **ignored in v1** (no entity, not logged); parse it defensively only if it is
  ever used.
- Alarms list samples must be in `tests/` (sanitised).

## 7. Repo, packaging and quality gates

- Layout: `custom_components/salicru_equinox/**`, plus root `hacs.json`, `README.md`, `LICENSE`
  (MIT), `CHANGELOG.md` (optional), `.github/workflows/` with **hassfest** and the **HACS/Marketplace
  validation action** (both must pass), and `tests/` (pytest + pytest-homeassistant-custom-component).
- `manifest.json` keys: `domain: "salicru_equinox"`, `name: "Salicru Equinox"`, `version: "1.0.0"`
  (must match the release tag), `documentation`, `issue_tracker`, `codeowners`, `requirements`
  (only what HA does not ship; prefer stdlib/none), `integration_type: "hub"` (the default),
  `config_flow: true` (required so the UI flow works), `iot_class: "cloud_polling"`,
  `categories: ["energy"]`, `connectivity: ["cloud"]` — both `categories` and `connectivity` are
  valid optional manifest keys for custom integrations (hassfest `script/hassfest/manifest.py`
  accepts them; the Marketplace catalog publishes them). There is **no `author` key** in a
  manifest: the human author goes in README/LICENSE, the handle in `codeowners`.
- `hacs.json`: `{"name": "Salicru Equinox", "homeassistant": "2026.11.0"}` — current keys are
  `name`, `content_in_root`, `filename`, `zip_release`, `persistent_directory`, `homeassistant`,
  `hide_default_branch`, `hacs`, `country`; `render_readme` no longer exists (unknown keys are
  ignored). No `content_in_root`.
- Releases: git tags equal to `version` (SemVer). Start at `1.0.0`.
- Tests: fixtures with sanitised JSON responses of `/plants/{id}/realTime` and `/plants/{id}`
  (no real addresses, coordinates, emails, plant IDs or serial numbers); assert entity states,
  units, `device_class`, `state_class`, unique ids, device info, the 2 h staleness rule, 401 →
  reauth, and the config flow error paths. Mock the HTTP client.
- README: install steps via Marketplace URL, configuration (Plant ID found in the URL
  `equinox.salicru.com/plant/<id>/measures`), screenshots optional, example automation (alert
  when `plant_power` is 0 at midday while the sun is up), and the D8 disclaimer. It also states
  that the integration is for **monitoring, not real-time control** (5-minute cloud cadence), and
  notes the optional hardening: a dedicated EQUINOX account invited as `sharedUser` by the
  installer.
- README **Energy panel setup** section (required, step by step): where to open the Energy panel
  (sidebar → Energy / Settings → Dashboards → Energy), which sensor goes in each slot —
  `daily_generation` → Solar production, `import_energy` → Grid consumption, `export_energy` →
  Grid return — and why `daily_consumption` is not added (the panel computes consumption as
  solar + import − export). kW sensors have no slot there; they are for cards and automations.

> **Superseded by HA 2026.12:** power sensors now have Energy panel slots — see the README
> **Energy panel setup** section. `grid_power` goes in **Grid connection → Type of power
> measurement → Standard → Power measurement** (positive = importing, negative = exporting) and
> `plant_power` in **Solar production power**. Refs #14, PR #16.

## 8. Night behaviour (measured 2026-12-27/28 on a single-inverter residential plant)

Probes at 14:01, 21:34, 23:30, 00:30 and 09:30 local. What the implementation must know:

- **The midnight reset is real**: at 00:30 all `daily*` fields are 0 (with the new day's first
  tenths of kWh). `device_class: energy` + `state_class: total_increasing` handles it.
- **Overnight the daily kWh hold** their end-of-day value until midnight (`dailyGeneration` 8.6 at
  23:30) and `powerDailyGeneration` is 0.0; `timestamp` and `devices[0].lastUpdated` keep advancing,
  so the D6 2 h staleness rule does not fire at night.
- **`plant.status` becomes `WARNING` after sunset** and returns to `NORMAL` once the inverter
  produces again (09:30), while `devices[0].status` stays `CONNECTED`, `hasHeartbeat` stays true and
  `inverterAlarms` stays empty. Pass the text through (as planned); do not treat it as an alarm.
- **Arithmetic**: only the net identity holds — `exportEnergy − importEnergy = dailyGeneration −
  dailyConsumption` in all five samples. `selfConsumption` behaves as `max(0, dailyGeneration −
  exportEnergy)` (0 whenever export exceeds generation, e.g. 09:30: 0.5 − 2.4 → 0). Overnight
  `exportEnergy` rises with no generation (9.3 → 9.7 at 23:30), so the export figure looks derived
  by the cloud rather than metered. **Expose the API fields as-is; do not derive one from others.**

## 9. References

- HA docs — apps vs integrations: https://www.home-assistant.io/docs/apps-and-integrations/
- Marketplace (HACS) integration requirements: https://www.hacs.xyz/docs/publish/integration/
- Publishing a custom integration: https://contributors.home-assistant.io/marketplace/guides/integrations/
- Salicru EQUINOX2 S/SX manual (EQX2 family, RS485 port, «Dir. Modbus»):
  https://www.dmi.es/pdf/8862/98927/22923400/manual-pdf.pdf
- EQUINOX2 T manual: https://www.dmi.es/pdf/8862/98935/22924776/manual-pdf.pdf
- Community add-on (reference only — **no licence, do not copy**):
  https://github.com/aeespigares/salicru-equinox-ha
- Community Prometheus exporter (same auth flow): https://github.com/alejandroscf/prometheus_salicru_exporter
