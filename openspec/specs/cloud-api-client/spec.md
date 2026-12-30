# cloud-api-client Specification

## Purpose

Authenticated read access to the Salicru EQUINOX cloud: NextAuth login, retrieval of real-time and plant data, session reuse with re-login on expiry, and typed errors — the foundation the coordinator and sensors build on.

## Requirements

### Requirement: NextAuth authentication

The client SHALL authenticate against the EQUINOX cloud with the NextAuth flow: fetch the CSRF token, post the credentials callback, and capture the `raw-token` cookie from the session cookie jar.

#### Scenario: CSRF token is fetched
- **WHEN** the client logs in
- **THEN** it first sends `GET /api/auth/csrf` and keeps the returned CSRF token and cookies in the session cookie jar

#### Scenario: Credentials callback is posted
- **WHEN** the client logs in
- **THEN** it posts the form-encoded `email`, `password`, `redirect=false`, `csrfToken`, `callbackUrl`, and `json=true` fields to the credentials callback with the `Origin` and `Referer` headers

#### Scenario: raw-token is captured
- **WHEN** the credentials callback sets the `raw-token` cookie
- **THEN** the client reads that cookie from the cookie jar for use in later calls

### Requirement: Authenticated request headers

Every API request SHALL include the `Authorization: Bearer <raw-token>` header and the `Platform-Referer: EquinoxWeb` header.

#### Scenario: Headers are attached
- **WHEN** the client calls any `/plants/{id}` endpoint
- **THEN** both the `Authorization` header and the `Platform-Referer` header are present on the request

### Requirement: Data fetch methods

The client SHALL expose `get_real_time(plant_id)` and `get_plant(plant_id)` that return the parsed JSON body of `GET /plants/{id}/realTime` and `GET /plants/{id}` respectively.

#### Scenario: Real-time data is fetched
- **WHEN** `get_real_time` is called with a plant id
- **THEN** the client sends `GET /plants/{id}/realTime` and returns the decoded JSON body

#### Scenario: Plant data is fetched
- **WHEN** `get_plant` is called with a plant id
- **THEN** the client sends `GET /plants/{id}` and returns the decoded JSON body

### Requirement: Session reuse and re-login on expiry

The client SHALL reuse the `raw-token` across calls and re-login before the token expires. The client SHALL decode the JWT `exp` claim (base64 payload only, no signature verification) to decide when to re-login.

#### Scenario: Token is reused while valid
- **WHEN** the client holds a token whose `exp` claim is beyond the re-login margin
- **THEN** the client reuses that token and does not log in again

#### Scenario: Re-login happens before expiry
- **WHEN** the token's `exp` claim is within the re-login margin
- **THEN** the client logs in again before making the next call

#### Scenario: Expiry is unknown
- **WHEN** the token cannot be decoded to read the `exp` claim
- **THEN** the client does not raise on that alone and leaves recovery to the caller

### Requirement: Login success criterion

A login SHALL be considered successful only when the `raw-token` cookie is present AND the first authenticated API call returns HTTP 200. An HTTP 200 from the credentials callback alone SHALL NOT count as success.

#### Scenario: Callback 200 without token
- **WHEN** the credentials callback answers HTTP 200 but no `raw-token` cookie is set
- **THEN** the login is treated as failed

#### Scenario: Successful login
- **WHEN** the `raw-token` cookie is present and the first authenticated API call returns HTTP 200
- **THEN** the login is treated as successful

### Requirement: Typed error contract

The client SHALL raise typed exceptions for failures: `SalicruAuthError` for authentication failure, `SalicruConnectionError` for network, timeout, or 5xx errors, and `SalicruPlantError` for a plant endpoint returning 403 or 404. Each SHALL subclass the `SalicruApiError` base.

#### Scenario: Authentication failure
- **WHEN** login fails or an API call returns 401 for an auth reason
- **THEN** the client raises `SalicruAuthError`

#### Scenario: Connection failure
- **WHEN** a request fails with a network error, a timeout, or a 5xx response
- **THEN** the client raises `SalicruConnectionError`

#### Scenario: Plant not accessible
- **WHEN** a plant endpoint returns 403 or 404
- **THEN** the client raises `SalicruPlantError`

### Requirement: No secret logging and polite client

The client SHALL NOT log the password, the `raw-token`, or full response bodies. The client SHALL send the static `User-Agent` from `const.py` and SHALL NOT call plant-list endpoints or `POST /plants`.

#### Scenario: Secrets are never logged
- **WHEN** the client logs in or fetches data
- **THEN** no password, `raw-token`, or full response body appears in any log output

#### Scenario: Static user agent is sent
- **WHEN** the client makes a request
- **THEN** it uses the `USER_AGENT` constant from `const.py`

### Requirement: Forced reauthentication

The client SHALL expose `reauthenticate() -> None` to force a fresh NextAuth login and replace the stored `raw-token` even when the current token is still valid. It MUST propagate `SalicruAuthError` when login cannot produce a `raw-token` and `SalicruConnectionError` for network or 5xx failures.

#### Scenario: Valid token is replaced by forced reauthentication
- **WHEN** `reauthenticate()` is called while the client holds an unexpired token
- **THEN** the client performs a new CSRF and credentials login and stores the newly returned `raw-token`

#### Scenario: Forced reauthentication failure is typed
- **WHEN** the forced login callback answers without a `raw-token` or with an authentication error
- **THEN** `reauthenticate()` raises `SalicruAuthError`

#### Scenario: Forced reauthentication network failure is typed
- **WHEN** the forced login fails due to a network error or 5xx response
- **THEN** `reauthenticate()` raises `SalicruConnectionError`
