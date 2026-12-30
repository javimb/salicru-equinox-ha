## ADDED Requirements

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
