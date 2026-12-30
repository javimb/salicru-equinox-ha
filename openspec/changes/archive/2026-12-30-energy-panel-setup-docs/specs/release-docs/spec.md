## MODIFIED Requirements

### Requirement: README Energy panel setup

`README.md` SHALL include a step-by-step Energy panel setup section opened from **Settings → Dashboards → Energy** using the HA 2026.12 English UI field names (Spanish in parentheses where useful), mapping the grid and solar energy and power sensors, leaving the forecast empty, and recommending against a home meter.

#### Scenario: Sensor-to-slot mapping is explicit

- **WHEN** a user follows the Energy panel setup section
- **THEN** the README names where to open the Energy panel and maps Grid consumption to Import energy (`import_energy`), Return to grid to Export energy (`export_energy`), Power measurement type to Standard with Grid power (`grid_power`), Solar production energy to Daily generation (`daily_generation`), and Solar production power to Plant power (`plant_power`), leaves Solar production forecast empty, and uses the HA 2026.12 English UI field names

#### Scenario: Outdated no-slot statement is replaced

- **WHEN** a user reads the Energy panel setup section or entity tables
- **THEN** no statement says power sensors have no Energy panel slot, and `plant_power` and `grid_power` are marked as Energy panel power-slot sensors (while `daily_consumption` and `plant_demand` are noted as optional home-meter sources)

#### Scenario: Spanish summary reflects the power-sensor setup

- **WHEN** a Spanish reader reads the Español section
- **THEN** its Energy panel summary includes the power-sensor mapping

---

## ADDED Requirements

### Requirement: README Energy panel power sensors and Now tab

`README.md` SHALL document the Energy panel power measurement settings and the Now tab dependency on power sensors. It SHALL explain `grid_power`'s sign convention, warn against Inverted and Two sensors, map solar power to `plant_power` (not per-inverter `inverter_power`), note that **No power sensor** makes the Now tab show solar production only, and give the `solar + grid = consumption` sanity check.

#### Scenario: Grid power sign convention is documented

- **WHEN** a user picks the grid Power measurement type
- **THEN** the README explains `grid_power` is a single signed sensor with positive = importing and negative = exporting under Standard (not Inverted or Two sensors), and notes that with No power sensor the Now tab shows consumption = solar production only (for example, 310 W solar and 740 W import shows 310 W consumption)

#### Scenario: Solar power and Now-tab sanity check are documented

- **WHEN** a user configures solar power and checks the Now tab
- **THEN** the README maps Solar production power to `plant_power` (noting Inverter power is per inverter), keeps Solar production forecast empty, and gives the `solar + grid = consumption` check (for example, 310 W solar plus −100 W grid = 210 W consumption)

### Requirement: README Energy panel home consumption

`README.md` SHALL document the HA 2026.11+ home meter option (**Home consumption** → **Add home meter**, ES «Añadir contador doméstico»), recommending not to add it. It SHALL describe the optional raw Salicru mapping (**Daily consumption** `daily_consumption` for energy, **Plant demand** `plant_demand` for power) and its daily-reset and after-sunset caveats.

#### Scenario: Home meter guidance is explicit

- **WHEN** a user reads the Home consumption guidance
- **THEN** the README recommends not adding a home meter because the panel already computes home consumption, documents the raw `daily_consumption`/`plant_demand` option, notes the counters reset daily, and notes that after sunset the cloud `dailyConsumption` stops matching `importEnergy` + `selfConsumption` (the net identity `exportEnergy − importEnergy = dailyGeneration − dailyConsumption` still holds)

### Requirement: README Energy panel cost tracking

`README.md` SHALL document optional cost tracking with fixed prices per kWh for grid consumption and export compensation, using placeholders only and no user-specific tariffs, plant names, or invoices. It SHALL state that no price sensor is exported, that the panel accepts one fixed price per sensor, and that time-of-use pricing needs a separate price sensor (out of scope).

#### Scenario: Cost tracking uses placeholders and states limits

- **WHEN** a user reads the cost tracking guidance
- **THEN** the README shows fixed-price placeholders with no user-specific tariff, plant name, or invoice data, explains there is no price sensor (API `price`/`paidPrice` are app defaults, not the contracted tariff), and notes that per-hour or time-of-use pricing requires a separate price sensor

### Requirement: README Home Assistant Energy documentation links

`README.md` SHALL link the Home Assistant **Energy** documentation (`https://www.home-assistant.io/docs/energy/`) and **Home consumption** documentation (`https://www.home-assistant.io/docs/energy/home-consumption/`) from the Energy panel setup guidance.

#### Scenario: Home Assistant Energy documentation is linked

- **WHEN** a user looks for authoritative Home Assistant documentation
- **THEN** the README contains links to both `https://www.home-assistant.io/docs/energy/` and `https://www.home-assistant.io/docs/energy/home-consumption/`

### Requirement: README Energy panel setup troubleshooting

`README.md` SHALL tell users that statistics start when the energy sensors are added with no backfill, note that the official Salicru app's "Updated at" timestamp should be checked before suspecting the integration, and state the night `plant_status` WARNING and midnight counter reset behaviour.

#### Scenario: Setup expectations and troubleshooting are documented

- **WHEN** a user opens the Energy panel after configuration
- **THEN** the README explains that statistics start at sensor setup with no backfill, advises checking the Salicru app "Updated at" timestamp (refreshed every few minutes), and notes that at night `plant_status` can show `WARNING` while other sensors keep reporting and that daily counters reset at midnight with Home Assistant handling `total_increasing` resets
