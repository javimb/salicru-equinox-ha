## Context Sources

- `docs/PRD.md` §4 — verified API reference (real HTTP 200 calls): the NextAuth auth flow (CSRF → credentials callback → `raw-token` JWT cookie) and the response shapes of `GET /plants/{id}/realTime` and `GET /plants/{id}`.
- `docs/PRD.md` §5 — integration layout; `api.py` is a thin async HTTP client with no secret logging.
- `docs/ROADMAP.md` — Change 2 "Cloud API client (authentication + data fetch)" working items and acceptance criteria.
- `openspec/changes/archive/2026-12-29-project-scaffolding/` — the accepted Change 1; it produced `const.py` (endpoints, polling defaults, static User-Agent) and the `api.py` stub this change fills.
- Human confirmation (2026-12-29) of the three approach decisions below.

## Design Summary

A thin async HTTP client in `custom_components/salicru_equinox/api.py` that authenticates against the Salicru EQUINOX cloud (NextAuth) and fetches the two read endpoints the integration needs: `GET /plants/{id}/realTime` and `GET /plants/{id}`. It uses `aiohttp` with its own `CookieJar` to carry the NextAuth `raw-token` JWT, re-logins proactively when the token's `exp` claim is near, and raises typed exceptions so later changes can map them to config-flow errors and coordinator states.

## Alternatives Considered

### Option A: aiohttp + proactive token-expiry re-login (Agreed)

- **Approach**: `aiohttp.ClientSession` with an `aiohttp.CookieJar`. An auth helper runs CSRF → credentials callback → captures the `raw-token` cookie. The client decodes the JWT `exp` claim (base64 payload only, no signature check) and re-logins before expiry. Errors surface as typed exceptions (`SalicruConnectionError`, `SalicruAuthError`, `SalicruPlantError`).
- **Pros**: canonical Home Assistant async client; the cookie jar keeps the NextAuth session naturally; proactive re-login avoids a failed refresh cycle; typed exceptions give later changes a clean mapping.
- **Cons**: slightly more logic in `api.py` (exp decode and re-login trigger).
- **Why not chosen**: chosen — it fully meets the ROADMAP Change 2 "session reuse + re-login on expiry" requirement.

### Option B: aiohttp + reactive 401-only re-login

- **Approach**: the same client, but it only stores the token and attaches it; re-login happens only when the coordinator (Change 4) sees an API `401`.
- **Pros**: simpler `api.py`; re-login logic lives in one place.
- **Cons**: a token that expires mid-interval produces one failed refresh before recovery; the "re-login when it expires" requirement is only partly met in this change.
- **Why not chosen**: the PRD/ROADMAP want token reuse and re-login on expiry at the client, with the coordinator's `401 → re-login once` as a safety net. Option B pushes the primary expiry handling to a later change.

### Option C: httpx-based client

- **Approach**: `httpx.AsyncClient` with persisted cookies.
- **Pros**: modern API, also async.
- **Cons**: less common in HA custom integrations than aiohttp; cookie persistence is less idiomatic; no benefit over aiohttp here.
- **Why not chosen**: aiohttp is the HA-integration convention and matches `requirements: []` (both ship with HA, so neither needs a manifest entry).

## Agreed Approach

Option A. Build `api.py` as a thin aiohttp client that:

- authenticates with NextAuth (CSRF → credentials callback → capture the `raw-token` cookie),
- attaches `Authorization: Bearer <raw-token>` and `Platform-Referer: EquinoxWeb` to every API call,
- exposes `get_real_time(plant_id)` and `get_plant(plant_id)`,
- reuses the token and re-logins proactively when `exp` is near,
- treats a login as successful only when the `raw-token` cookie is present AND the first API call returns 200,
- logs no secrets (password, token, or full responses).

## Key Decisions

- HTTP library: `aiohttp` (not `httpx`), with no `manifest.json` `requirements` entry.
- Token lifecycle: proactive re-login keyed off the JWT `exp` claim (base64 decode, no signature verification); the coordinator's `401 → re-login once` remains the Change-4 safety net.
- Error contract: typed exceptions (`SalicruConnectionError`, `SalicruAuthError`, `SalicruPlantError`) instead of status codes or booleans.
- Client scope: authentication plus the two read GETs only; no plant-list calls and no `POST /plants`.

## Open Questions

None blocking. Remaining detail (JWT `exp` decode approach, exact class name, error mapping) is resolved in `design.md`.
