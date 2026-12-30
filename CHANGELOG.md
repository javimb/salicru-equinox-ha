# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-30

### Added

- Config flow, options flow (polling interval, default 300 s, minimum 60 s), and reauth flow.
- Cloud API client with NextAuth login and session refresh.
- Data coordinator with a 2-hour staleness rule and night-safe snapshot handling.
- Plant sensors (power, daily/history energy, diagnostics).
- Per-inverter power sensors and inverter sub-devices.
- `plant_connected` binary sensor.
- English and Spanish entity names.
- README documentation.

### Notes / Constraints

- Read-only integration: monitoring only, no control or write capabilities.
- One plant per config entry.
- No battery entities.
- `manifest.json` `requirements` stays empty (`[]`).
- Not affiliated with, endorsed by, or supported by Salicru.
