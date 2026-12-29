## Context

Change 2 of 7 in `docs/ROADMAP.md`. Change 1 created the installable package and `const.py` (endpoints `https://equinox.salicru.com` / `https://api.equinox.salicru.com`, polling defaults, `STALE_THRESHOLD`, static `USER_AGENT`). `api.py` is currently a stub. This change fills it with the cloud API client, the foundation that Changes 3–6 build on.

The API is private and read-only. `docs/PRD.md` §4 documents the auth flow and response shapes, verified with real HTTP 200 calls. §5 pins `api.py` as a "thin async HTTP client (CSRF, login, GET) — no secret logging".

## Goals / Non-Goals

**Goals:**

- Authenticate with the Salicru EQUINOX cloud (NextAuth) and obtain the `raw-token` JWT.
- Expose `get_real_time(plant_id)` and `get_plant(plant_id)` returning the decoded JSON body.
- Reuse the session token across calls and re-login when it expires.
- Surface failures as typed exceptions.
- Log no secrets (password, `raw-token`, full responses).

**Non-Goals:**

- The coordinator refresh loop, staleness rule, and auth escalation (Change 4).
- The config flow, reauth, and options flows (Change 3).
- Sensors and the binary sensor (Changes 5–6).
- Plant-list discovery or any write endpoint (`POST /plants`).
- Defensive parsing of individual response fields (that is the coordinator's data model, Change 4).

## Decisions

### D1 — HTTP client: aiohttp

Use `aiohttp.ClientSession` with an `aiohttp.CookieJar`. Alternative: `httpx.AsyncClient`. aiohttp is the canonical async client in Home Assistant custom integrations, and its cookie jar naturally carries the NextAuth CSRF and `raw-token` cookies. No `manifest.json` `requirements` entry is needed (aiohttp ships with HA).

### D2 — Session and cookie management

The client owns one `ClientSession` + `CookieJar` for its lifetime. The auth flow populates the jar:

1. `GET {BASE_URL}/api/auth/csrf` → `{"csrfToken": "..."}` (cookies kept in the jar).
2. `POST {BASE_URL}/api/auth/callback/credentials`, form-encoded `email`, `password`, `redirect=false`, `csrfToken`, `callbackUrl={BASE_URL}/`, `json=true`, with `Origin: {BASE_URL}` and `Referer: {BASE_URL}/login`.
3. The `raw-token` cookie lands in the jar; the client reads it from there.

Every API call adds `Authorization: Bearer <raw-token>` and `Platform-Referer: EquinoxWeb`.

### D3 — Token expiry: proactive `exp` decode

Decode the JWT `exp` claim locally and re-login before it expires. Split the token on `.`, base64url-decode the second segment (with padding), and read `exp` (seconds since epoch). No signature verification — the server re-validates the signature on every call; the client only needs the unauthenticated `exp` claim. Use a small safety margin (re-login when fewer than 60 s remain). If the decode fails, treat the expiry as unknown and leave recovery to the coordinator's `401 → re-login once` (Change 4). No `PyJWT` dependency (keeps `requirements: []`).

### D4 — Login success criterion

A login counts as successful only when the `raw-token` cookie is present AND the first authenticated API call returns 200. The NextAuth credentials callback can answer 200 with an error/redirect, so HTTP status alone is not enough.

### D5 — Error contract: typed exceptions

A small hierarchy, all subclassing a `SalicruApiError` base:

- `SalicruAuthError` — auth failed / bad credentials / unexpected `401`.
- `SalicruConnectionError` — network, timeout, or 5xx.
- `SalicruPlantError` — plant endpoint `401`/`403`/`404` (the account cannot see that plant).

Each carries the HTTP status where relevant. Change 3 maps these to `invalid_auth`, `cannot_connect`, and `invalid_plant`; Change 4 maps them to `UpdateFailed` / `ConfigEntryAuthFailed`.

### D6 — Method surface

`get_real_time(plant_id) -> dict` and `get_plant(plant_id) -> dict` return the parsed JSON body. The client performs auth (once, or re-login per D3) before the request. It does not parse individual fields — downstream layers own that.

### D7 — No secret logging, polite client

Never log the password, the `raw-token`, or full responses. Use the static `USER_AGENT` from `const.py`. Do not call plant-list endpoints or `POST /plants`.

## Risks / Trade-offs

- [NextAuth rejects repeated re-logins or changes the cookie shape] → the flow is documented in PRD §4 and verified; keep the login path isolated in one helper so it can be adjusted without touching the GET methods.
- [JWT `exp` decode is wrong or the token has no `exp`] → wrap in try/except; on failure, fall back to reactive `401` recovery in Change 4, and log a debug line (no token content).
- [The private API changes and breaks the client] → accepted risk, stated in the README disclaimer (D8); the typed error contract makes breakage visible as a clear error state rather than a crash.
- [Cookie jar reuse leaks the session across entries] → one client per config entry (one plant per entry per PRD §2); the client is not shared.
- [Tests couple to response shape] → fixtures are sanitised snapshots of the real responses; they live in `tests/` and are the contract for Change 4's data model.

## Migration Plan

Non-breaking and greenfield: only `api.py` and new `tests/` fixtures change. No config entries, data, or existing files are affected. Rollback is a revert of `api.py`. No schema or version changes.

## Open Questions

None blocking. The class name (`SalicruEquinoxApiClient` vs shorter) and the exact re-login margin are settled at implementation time.
