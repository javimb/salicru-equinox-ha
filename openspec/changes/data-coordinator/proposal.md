## Why

Change 3 created config entries that store Salicru EQUINOX credentials, plant ID, and poll interval, but `coordinator.py` is still a placeholder, so the integration never fetches plant data. This change adds the coordinated refresh loop, a defensively parsed snapshot model, the 2 h staleness rule, and 401 → re-login escalation so the entity platforms in Changes 5–6 can expose reliable sensor state and availability.

## What Changes

**Coordinator and snapshot model**

- From: `coordinator.py` placeholder with no runtime data fetching.
- To: `SalicruEquinoxCoordinator(DataUpdateCoordinator[SalicruEquinoxData])` that fetches `realTime` and `plant` with the same client, all-or-nothing, builds an immutable defensively parsed `SalicruEquinoxData` snapshot, keeps the previous snapshot on failure, and exposes `is_stale(now)` for the 2 h rule.
- Reason: single source of truth for refresh semantics, defensive parsing, and staleness used by entity availability.
- Impact: non-breaking; new runtime module.

**Auth escalation**

- From: API 401 simply raises `SalicruAuthError`.
- To: client adds `reauthenticate()`; coordinator calls it once after a 401, retries both GETs once, and raises `ConfigEntryAuthFailed` only when re-login fails authentication. Network/5xx, plant 403/404, and retry failures raise `UpdateFailed`.
- Reason: recover from expired tokens automatically, prompt reauth only for bad credentials, and avoid reauth loops on transient or plant-specific errors.
- Impact: modifies `cloud-api-client` with a forced reauthentication method; coordinator behavior new.

**Entry lifecycle and options update listener**

- From: `__init__.py` no setup or unload logic.
- To: `async_setup_entry` creates and first-refreshes the coordinator, stores it in `entry.runtime_data`, registers an options listener that applies `poll_interval` clamped to at least 60 s and requests a refresh, and forwards to sensor/binary_sensor placeholder platforms. `async_unload_entry` unloads platforms, cancels the coordinator timer, and closes the client.
- Reason: runtime wiring for the coordinator and polite polling cadence (one cycle per interval, never below 60 s).
- Impact: non-breaking; placeholder platform modules gain minimal `async_setup_entry` hooks until Changes 5–6.

## Capabilities

### New Capabilities

- `data-coordinator`: coordinated polling refresh, defensive snapshot data model, 2 h staleness helper, auth escalation, entry setup/unload lifecycle, and options-driven poll interval updates.

### Modified Capabilities

- `cloud-api-client`: adds a public forced `reauthenticate()` method used by the coordinator after a 401.

## Impact

- **Modified**: `custom_components/salicru_equinox/api.py`, `coordinator.py`, `__init__.py`, placeholder `sensor.py`, `binary_sensor.py`, `tests/test_api.py`.
- **New**: `tests/test_coordinator.py` (or tests split by concern).
- **Dependencies**: none new; runtime `manifest.json` `requirements` stays `[]`.
- **Constraints**: read-only API usage, no secret logging, all-or-nothing refresh, 401 escalation only on re-login authentication failure, poll interval never below 60 s.
