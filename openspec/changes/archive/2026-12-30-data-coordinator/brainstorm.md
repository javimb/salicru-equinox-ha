## Context Sources

- `docs/PRD.md` §5 (coordinator: `DataUpdateCoordinator[SalicruEquinoxData]`, two GETs same session, all-or-nothing, auth escalation, options listener, unload), §6 (availability truth table and defensive parsing), §8 (night behaviour: timestamp keeps advancing overnight), D6, D12.
- `docs/ROADMAP.md` — Change 4 "Data coordinator (refresh, staleness, session handling)" working items, acceptance criteria, and dependencies.
- `openspec/specs/cloud-api-client/spec.md` — typed error contract (`SalicruAuthError`, `SalicruConnectionError`, `SalicruPlantError`), session reuse and re-login on expiry.
- `openspec/specs/config-flows/spec.md` — config entry data (`email`, `password`, `plant_id`) and `poll_interval` options contract.
- `custom_components/salicru_equinox/api.py` — existing `SalicruEquinoxApiClient` with private `_login`, `_request`, and `close`.
- `custom_components/salicru_equinox/__init__.py`, `coordinator.py` — current placeholders.

## Design Summary

Add the runtime data layer between the API client (Change 2) and the entity platforms (Changes 5–6). `SalicruEquinoxData` is an immutable snapshot dataclass built by a defensive `from_payloads(plant_id, real_time, plant)` parser that never raises on missing, null, or malformed fields. It exposes typed fields for every v1 sensor source, parsed plant devices/inverters, inverter props, and a `is_stale(now)` helper implementing the 2 h rule. `SalicruEquinoxCoordinator` extends `DataUpdateCoordinator[SalicruEquinoxData]`; each refresh fetches `realTime` then `plant` with the same client, returns data only when both succeed, and maps failures to `UpdateFailed` or `ConfigEntryAuthFailed`. On a 401 from the API it calls a new public `client.reauthenticate()` once, retries both GETs once, and escalates to `ConfigEntryAuthFailed` only when re-login itself fails with an authentication error. Entry setup creates and first-refreshes the coordinator, forwards to sensor/binary_sensor placeholder platforms, registers an options update listener that applies the poll interval (clamped to at least 60 s) and requests a refresh, and unloads platforms, cancels the coordinator timer, and closes the client.

## Alternatives Considered

### Option A: Typed snapshot dataclass built by defensive parsing in the coordinator module (Agreed)

- **Approach**: `coordinator.py` defines `SalicruEquinoxData`, nested `SalicruDevice`/`SalicruInverter`/`SalicruInverterPower` dataclasses, `from_payloads`, and `is_stale(now)`. Entities in Changes 5–6 consume typed fields instead of raw JSON dicts.
- **Pros**: parsing rules live in one testable place; missing/null/malformed input becomes `None`/empty once instead of in every sensor; snapshot immutability matches all-or-nothing refresh semantics; easy to fake in entity tests.
- **Cons**: one more module structure to maintain; new API fields need a dataclass field before exposure.
- **Why not chosen**: chosen — it centralises defensive parsing and gives Changes 5–6 a clean contract.

### Option B: Store raw `realTime` and `plant` dicts and parse inside sensors

- **Approach**: `SalicruEquinoxData` holds `real_time: dict` and `plant: dict`; each sensor does defensive `.get()` parsing.
- **Pros**: least code in Change 4; exposes new fields without model edits.
- **Cons**: parsing and staleness logic duplicated across 13+ sensors; every sensor must guard against malformed nested data; harder to test all defensive rules at once.
- **Why not chosen**: rejected because defensive parsing per field is an explicit Change 4 deliverable and duplication would drift.

### Option C: Retry 401 inside the API client instead of the coordinator

- **Approach**: `SalicruEquinoxApiClient._request` catches 401, logs in again, and retries the request transparently.
- **Pros**: callers do not need retry logic for normal requests.
- **Cons**: the client would retry only the failing GET rather than re-running both GETs as an all-or-nothing pair; the coordinator could not tell a bad-credentials re-login failure from a persistent 401 to decide between `ConfigEntryAuthFailed` and `UpdateFailed` without extra error types.
- **Why not chosen**: rejected — coordinator-level orchestration gives exact all-or-nothing retry and escalation semantics.

## Agreed Approach

Option A. `coordinator.py` provides:

- `SalicruEquinoxData.from_payloads(plant_id, real_time, plant)` with helpers for floats, strings, lists, epochs, JSON-encoded `errorMessages`, `devices`, and `invertersProps`; all malformed input maps to `None`/empty lists without raising.
- `SalicruEquinoxData.is_stale(now=None)` returns `True` when `timestamp` is missing/null or `now - timestamp > STALE_THRESHOLD`.
- `resolve_poll_interval(options)` returns `poll_interval` clamped to at least `MIN_POLL_INTERVAL` (default `POLL_INTERVAL`, fallback on invalid values).
- `SalicruEquinoxCoordinator(DataUpdateCoordinator[SalicruEquinoxData])` with injected or constructed client. `_async_update_data` fetches `real_time` then `plant`. A `SalicruAuthError` triggers `client.reauthenticate()` once and one retry of both GETs; auth failure during reauthenticate raises `ConfigEntryAuthFailed`; network/5xx/plant 401/403/404/retry-401 raise `UpdateFailed`. All-or-nothing means the previous snapshot stays intact on failure.

`api.py` adds `async def reauthenticate(self) -> None` that calls `_login()` unconditionally so the coordinator can force a fresh token without reaching into private state.

`__init__.py` implements `async_setup_entry` and `async_unload_entry`; `PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]`. Setup first-refreshes, stores the coordinator in `entry.runtime_data`, registers an update listener for options changes, and forwards platform setup. Unload unloads platforms, shuts down the coordinator timer, and closes the client. Placeholder `sensor.py` and `binary_sensor.py` gain minimal `async_setup_entry` hooks returning `True` until Changes 5–6 implement them.

## Key Decisions

- Snapshot timestamps are timezone-aware UTC `datetime` values parsed from epoch milliseconds.
- Staleness uses a strict `>` comparison against `STALE_THRESHOLD`; missing/null timestamp is stale.
- Auth escalation is coordinator-owned; the client only exposes forced `reauthenticate()`.
- On initial 401, re-login once and retry both GETs once; only an authentication failure from `reauthenticate()` becomes `ConfigEntryAuthFailed`. A failed retry or a network/5xx error stays `UpdateFailed`.
- Poll interval is read from entry options with default 300 s and clamped to at least 60 s both at coordinator construction and on options updates.
- Diagnostics/availability rules are not implemented here; Change 5/6 entities consume `data.is_stale()` and the coordinator's `last_update_success`.

## Open Questions

None blocking. The exact nested dataclass field names (`SalicruDevice`, `SalicruInverter`, `SalicruInverterPower`) are fixed in `design.md` so Changes 5–6 can rely on them.
