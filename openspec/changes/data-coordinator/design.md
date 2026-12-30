## Context

Change 4 of 7 in `docs/ROADMAP.md`. Changes 1–3 provide the package skeleton, the tested `SalicruEquinoxApiClient`, and the config/reauth/options flows that store `{email, password, plant_id}` in config entry data and `poll_interval` in entry options. `coordinator.py`, `__init__.py`, `sensor.py`, and `binary_sensor.py` are still placeholders. Changes 5–6 will add entities on top of the coordinator and data model.

## Goals / Non-Goals

**Goals:**

- `DataUpdateCoordinator[SalicruEquinoxData]` that fetches `realTime` + `plant` in one all-or-nothing cycle with a single reused client/session.
- Defensive snapshot parsing that never raises for missing/null/malformed payload fields.
- 2 h staleness helper used by entity availability in Changes 5–6.
- Auth escalation: 401 → force re-login once → retry both GETs once; `ConfigEntryAuthFailed` only when re-login cannot produce a `raw-token` (authentication error).
- Options update listener that applies `poll_interval` (clamped to at least 60 s) and requests a refresh.
- `async_setup_entry` / `async_unload_entry`: first refresh, runtime data, platform forwarding, timer cancellation, client close.

**Non-Goals:**

- Entity classes, device registry entries, unique IDs, translations, or availability truth table implementation (Changes 5–6).
- Changing config/reauth flow behavior or options validation (Change 3).
- Outbound timeouts or retry backoff beyond HA's coordinator scheduling and the single 401 re-login rule.
- Exposing new API fields beyond the v1 sensor sources.

## Decisions

### D1 — Snapshot model with nested typed dataclasses and defensive parsing

`coordinator.py` defines:

- `SalicruInverter(sn: str | None, model: str | None)`
- `SalicruDevice(iot_id: str | None, status: str | None, firmware: str | None, inverters: list[SalicruInverter])`
- `SalicruInverterPower(serial_number: str | None, output_power: float | None)`
- `SalicruEquinoxData(plant_id: int, timestamp: datetime | None, daily_generation: float | None, daily_consumption: float | None, self_consumption: float | None, import_energy: float | None, export_energy: float | None, power_daily_generation: float | None, power_daily_consumption: float | None, power_self_consumption: float | None, grid_power: float | None, inverter_alarms: list[Any], error_messages: list[Any], plant_status: str | None, devices: list[SalicruDevice], inverters_props: list[SalicruInverterPower])`

All dataclasses are `frozen=True`. `SalicruEquinoxData.from_payloads(plant_id, real_time, plant)` accepts any values; non-dict payloads are treated as `{}`. Helpers:

- Floats (`dailyGeneration`, `dailyConsumption`, `selfConsumption`, `importEnergy`, `exportEnergy`, `powerDailyGeneration`, `powerDailyConsumption`, `powerSelfConsumption`, `gridPower`, `invertersProps[].outputPower`): accept finite `int`/`float` (excluding `bool`) or numeric strings; otherwise `None`.
- Strings (`plant.status`, `devices[].iotId`, `devices[].status`, `devices[].firmware`, `inverters[].sn`, `inverters[].model`, `invertersProps[].serialNumber`): accept `str` only; otherwise `None`.
- `timestamp`: accept numeric epoch milliseconds (excluding `bool`), convert to timezone-aware UTC `datetime` via `datetime.fromtimestamp(ms / 1000, tz=UTC)`; any invalid value/overflow/out-of-range becomes `None`.
- `inverterAlarms`: list copy; any other type → `[]`.
- `errorMessages`: accept a list as-is or decode a JSON string; invalid JSON or non-list result → `[]`.
- `devices`: non-list → `[]`; each item becomes a `SalicruDevice`; non-dict items and non-dict inverter entries become placeholder entries with `None` fields so list positions are preserved.
- `invertersProps`: non-list → `[]`; non-dict items become placeholder `SalicruInverterPower(None, None)` preserving index positions for Change 5's index fallback.

Alternative rejected: exposing raw dicts and parsing in each sensor (duplicated defensive logic, harder to test).

### D2 — All-or-nothing refresh order

`SalicruEquinoxCoordinator._fetch()` calls `client.get_real_time(plant_id)` then `client.get_plant(plant_id)` with the same client instance. `_async_update_data()` builds `SalicruEquinoxData.from_payloads(...)` only after both calls return. Any failure raises `UpdateFailed`, so HA keeps the previous `coordinator.data` snapshot. The coordinator constructs `SalicruEquinoxApiClient(email, password)` from entry data when no client is injected; tests inject a fake client or patch the class.

### D3 — Staleness helper

`SalicruEquinoxData.is_stale(now: datetime | None = None) -> bool` returns `True` when `timestamp is None`, and otherwise `(now or datetime.now(UTC)) - timestamp > STALE_THRESHOLD`. The comparison is strict (`>`), matching "older than 2 h". Because overnight samples keep advancing `timestamp`, the rule does not fire at night when the API keeps updating the sample.

### D4 — Explicit forced re-authentication on the client

Add `SalicruEquinoxApiClient.reauthenticate() -> None` that unconditionally calls `self._login()`. It exists so the coordinator can force a fresh `raw-token` after a 401 without touching private attributes. Existing `_ensure_authenticated()` expiry behavior is unchanged. `_login()` already raises `SalicruAuthError` when the callback fails or no `raw-token` is produced, and `SalicruConnectionError` for network/5xx failures.

### D5 — Coordinator auth escalation and error mapping

In `_async_update_data`:

1. Fetch both endpoints.
2. On `SalicruAuthError` (initial 401 or auth error): call `await client.reauthenticate()` once.
   - `SalicruAuthError` from `reauthenticate` → raise `ConfigEntryAuthFailed` (bad credentials; HA starts reauth).
   - `SalicruConnectionError` / `TimeoutError` from `reauthenticate` → `UpdateFailed`.
   - On success, retry both GETs once. Any `SalicruApiError` / `TimeoutError` from the retry (including another 401 or plant 403/404) → `UpdateFailed`; no second reauthentication.
3. On `SalicruPlantError` (403/404, including plant-endpoint 401 mapped by client only on retry) → `UpdateFailed` with no reauthentication.
4. On `SalicruConnectionError` (network/5xx) or `TimeoutError` → `UpdateFailed`.

No secrets are logged; exception messages contain no email, password, or token.

### D6 — Poll interval resolution and options listener

`resolve_poll_interval(options: Mapping[str, Any]) -> int` returns `max(MIN_POLL_INTERVAL, int(options.get(CONF_POLL_INTERVAL, POLL_INTERVAL)))`, falling back to `POLL_INTERVAL` when the value is missing or not a valid integer (and treating `bool` as invalid). The coordinator sets `update_interval=timedelta(seconds=resolve_poll_interval(entry.options))`.

`__init__.py` registers `entry.add_update_listener(_async_options_updated)`. The listener reads the coordinator from `entry.runtime_data`, sets `coordinator.update_interval = timedelta(seconds=resolve_poll_interval(entry.options))`, and calls `await coordinator.async_request_refresh()`. This enforces one cycle per interval and never below 60 s even if options are edited outside the flow.

### D7 — Entry setup and unload

`PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]`.

`async_setup_entry(hass, entry)`:

1. Create client + coordinator, call `await coordinator.async_config_entry_first_refresh()`. If it raises, `await coordinator.async_shutdown()` and `await client.close()` then re-raise so HA handles `ConfigEntryAuthFailed`/`ConfigEntryNotReady` without leaking the session.
2. Store `entry.runtime_data = coordinator`.
3. Register the options update listener with `entry.async_on_unload(entry.add_update_listener(_async_options_updated))`.
4. `await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)`.
5. Return `True`.

Placeholder `sensor.py` and `binary_sensor.py` get minimal `async_setup_entry(hass, entry, async_add_entities)` returning `True` so forwarding succeeds until Changes 5–6 replace them.

`async_unload_entry(hass, entry)`: unload platforms via `async_unload_platforms(entry, PLATFORMS)`; when unloaded, `await coordinator.async_shutdown()` (cancels the refresh timer and debouncer; also registered by the coordinator on config entry unload), `await coordinator.client.close()`, return `True`; otherwise return `False`.

### D8 — Test strategy

New `tests/test_coordinator.py` covers defensive parsing, staleness boundary/overnight behavior, interval resolution, refresh success/all-or-nothing, auth escalation paths, and entry setup/unload/options listener. Existing `tests/test_api.py` gains forced reauthenticate tests. Flow tests from Change 3 stay unchanged and green.

## Risks / Trade-offs

- [Coordinator tests need a realistic `hass` fixture and setup path] → use `pytest-homeassistant-custom-component` with `enable_custom_integrations`; patch/inject a fake client and assert public behavior.
- [Double `async_shutdown` (explicit unload + config entry on_unload)] → HA's `DataUpdateCoordinator.async_shutdown` and `Debouncer.async_shutdown` are idempotent; keep both so timer cancellation does not depend on ordering.
- [Client 401 retry loops] → exactly one reauthenticate attempt and one retry of both GETs; retry failure raises `UpdateFailed` without further auth attempts.
- [Malformed payloads] → central parsing helpers normalize to `None`/empty and are tested with null/missing/wrong-type inputs.
- [Session leak on first-refresh failure] → setup closes client and shuts coordinator down on any first-refresh exception.

## Migration Plan

Greenfield runtime layer; no data migration. Existing config entries remain compatible because entry data/options keys are unchanged. Rollback is a revert of `coordinator.py`, `api.py`, `__init__.py`, placeholder platform hooks, and the new tests.

## Open Questions

None blocking.
