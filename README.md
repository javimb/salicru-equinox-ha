<div align="center">

# Salicru Equinox - Home Assistant integration

<a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=javimb&amp;repository=salicru-equinox-ha&amp;category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open Salicru Equinox in the Home Assistant Marketplace" height="40"></a>

![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-41BDF5?logo=homeassistant&logoColor=white)
![IoT class](https://img.shields.io/badge/IoT%20class-cloud__polling-blue)
![Mode](https://img.shields.io/badge/mode-read--only-green)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Monitor your Salicru EQUINOX2 solar inverter in Home Assistant.  
Read-only cloud sensors for power, energy, and diagnostics.

Author: [Javi Imbernón](https://github.com/javimb) · License: MIT

</div>

---

## ⚡ How it works

```mermaid
flowchart LR
    INV["Salicru EQUINOX2 inverter"] --> CLOUD["Salicru EQUINOX cloud"]
    CLOUD --> INT["Salicru Equinox integration"]
    INT --> HA["Home Assistant"]
```

The integration polls the Salicru EQUINOX cloud. No MQTT, no add-on, and no local Modbus.

---

## ⚠️ Disclaimer

This is an **unofficial** project, **not affiliated with, endorsed by, or supported by Salicru**. It uses Salicru's **private EQUINOX web API**, which can change or break at any time. The software is provided **without warranty** (see [`LICENSE`](LICENSE)).

---

## 🚀 Installation

<a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=javimb&amp;repository=salicru-equinox-ha&amp;category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open Salicru Equinox in the Home Assistant Marketplace" height="40"></a>

**Requirements:**

- Home Assistant **2026.11.0** or newer (Marketplace / HACS is built in since 2026.11).
- A Salicru EQUINOX cloud account with access to the plant to monitor (owner or shared user).
- Internet access: the integration polls the cloud (`cloud_polling`).
- No extra Python requirements (`requirements: []`).

**Steps:**

1. Click the Marketplace badge above (or open the **Marketplace** UI in Home Assistant).
2. Install **Salicru Equinox**.
3. Restart Home Assistant if the Marketplace prompts you to.

**Manual custom-repository fallback:** add `https://github.com/javimb/salicru-equinox-ha` as a custom repository with category **Integration**, then find and install **Salicru Equinox**.

Installation is UI-only: you do not need to copy files.

---

## 🧩 Configuration

1. Go to **Settings → Devices & services** and click **Add integration**.
2. Search for **Salicru Equinox**.
3. Enter:
   - **Email** — your EQUINOX cloud account email (for example `you@example.com`).
   - **Password** — your EQUINOX account password.
   - **Plant ID** — the numeric plant identifier.
4. The integration tests the connection before saving. It reports if the credentials are invalid, the plant is not accessible with the account, or the cloud cannot be reached.

**Find the Plant ID:** log in to `https://equinox.salicru.com`, open your plant, and look at the browser address. The Plant ID is the number in `https://equinox.salicru.com/plant/<plant_id>/measures`.

### Options and reauthentication

**Options flow:** open the integration entry and choose **Configure** to set the **polling interval** in seconds. The default is **300 s** (5 minutes); the minimum is **60 s**. One config entry covers one plant; add the integration again for another plant.

**Reauthentication:** if the stored session expires or the credentials change, Home Assistant shows a reauthentication prompt for the integration. Enter the email and the updated password.

---

## 🔒 Monitoring, not real-time control

This integration is **read-only** and is intended for monitoring: it does **not** write to the cloud, does **not** control the inverter, and has **no** zero-injection or settings features.

The cloud cadence is about **5 minutes** (default poll 300 s). Values are snapshots from the cloud, not a live meter reading.

**Optional hardening:** use a dedicated EQUINOX account for Home Assistant instead of your main account. Ask the installer to invite it to the plant as `sharedUser`; reading works the same with a shared account.

---

## 📡 Entities and availability

Each plant exposes 12 sensors, each inverter is a sub-device with one power sensor, and the plant has a `plant_connected` binary sensor.

### Entity tables

Plant sensors:

| Entity | Key | Unit | Notes |
| --- | --- | --- | --- |
| Plant power | `plant_power` | kW | Instantaneous plant production; Energy panel solar production power slot |
| Daily generation | `daily_generation` | kWh | Energy generated today; solar production slot |
| Daily consumption | `daily_consumption` | kWh | Optional home meter energy; not recommended (see Energy panel setup) |
| Import energy | `import_energy` | kWh | Energy imported from grid today; grid consumption slot |
| Export energy | `export_energy` | kWh | Energy exported to grid today; grid return slot |
| Self-consumption | `self_consumption` | kWh | Solar energy consumed on site today |
| Grid power | `grid_power` | kW | Energy panel grid power (Standard) slot; positive = importing, negative = exporting |
| Plant demand | `plant_demand` | kW | Optional home meter power (see Energy panel setup) |
| Alarm count | `alarm_count` | — | Diagnostic: number of inverter alarms |
| Alarms | `alarms` | — | Diagnostic: alarm list (text; `unknown` when empty) |
| Plant status | `plant_status` | — | Diagnostic text: `NORMAL`, `WARNING`, or `OFFLINE` |
| Last update | `last_update` | timestamp | Diagnostic: time of the cloud sample |

Inverter sub-device:

| Entity | Key | Unit | Notes |
| --- | --- | --- | --- |
| Inverter power | `inverter_power` | kW | One sensor per inverter; not the solar production power slot (see Energy panel setup) |

Plant availability binary sensor:

| Entity | Key | Notes |
| --- | --- | --- |
| Plant connected | `plant_connected` | On when the sample is fresh and every device is `CONNECTED` |

### Staleness and night behaviour

**Staleness rule (2 hours):** on a successful refresh, if the cloud sample (`timestamp`) is missing or older than **2 hours**, the measurement and energy sensors and `last_update` become `unavailable`. `plant_connected` does **not** become unavailable: it reports **off** while staying available. Diagnostic sensors (`alarm_count`, `alarms`, `plant_status`) stay available while the API answers. A failed refresh (network or server error) makes all entities of the entry `unavailable`.

**Night behaviour:** after sunset, `plant_status` can show `WARNING` while the devices stay `CONNECTED` and no alarms exist. This is normal, not a fault. Daily counters reset to 0 at midnight; Home Assistant handles the reset of the `total_increasing` sensors automatically, so you need no helpers or `utility_meter`.

---

## 📊 Energy panel setup

Open the Energy panel from the sidebar **Energy**, or go to **Settings → Dashboards → Energy**.

### 1. Grid connection

- **Energy imported from grid** (ES: «Energía importada de la red»; panel slot **Grid consumption**, ES: «Consumo de red») → **Import energy** (`import_energy`)
- **Energy exported from grid** (ES: «Energía exportada de la red»; panel slot **Return to grid**, ES: «Retorno a red») → **Export energy** (`export_energy`)
- **Type of power measurement** (ES: «Tipo de medición de potencia») → **Standard** (ES: «Estándar»), then in **Power measurement** pick **Grid power** (`grid_power`)
- `grid_power` is a single signed sensor: positive = importing, negative = exporting. That is Home Assistant's **Standard** convention — do not use **Inverted** or **Two sensors** (the integration provides no separate import/export power sensors).
- With **No power sensor**, the **Now** tab shows consumption = solar production only (for example, solar 310 W → "Consumption 310 W" while the plant is importing 740 W). This looks like a wrong data source, but it is expected.
- The display name is your preference (by default it inherits the energy sensor's name).

### 2. Solar production

- **Solar production energy** → **Daily generation** (`daily_generation`)
- **Solar production power** → **Plant power** (`plant_power`) — optional, but needed for the Now / live views; **Inverter power** is per inverter
- **Solar production forecast** → leave empty (the integration provides no forecast)

### 3. Home consumption (HA ≥ 2026.11)

- **Home consumption** → **Add home meter** (ES: «Añadir contador doméstico»).
- Recommendation: **do not add it** — the panel already computes home consumption as solar + grid (signed), and while the cloud reports self-consumption, `dailyConsumption` equals `importEnergy` + `selfConsumption`, so nothing is gained.
- If you want the raw Salicru figure anyway: energy = **Daily consumption** (`daily_consumption`), power = **Plant demand** (`plant_demand`). Caveats: the sensor resets daily, and after sunset the cloud's `dailyConsumption` stops matching `importEnergy` + `selfConsumption` (observed: `selfConsumption` reports 0 and sub-identities break; the net identity `exportEnergy − importEnergy = dailyGeneration − dailyConsumption` still holds).

### 4. Cost tracking (optional — no price data from the integration)

- Grid consumption → **Cost tracking** → **Use a static price** → **Price**: use your own tariff (for a 3-period 2.0TD tariff, the weighted average of the P1/P2/P3 energy prices, VAT included). Use a placeholder such as `0.XX €/kWh` — never real tariff data.
- Return to grid → **Export compensation** → **Use a static rate** → **Rate**: your compensation price per kWh, if any (placeholder only).
- No price sensor is exported: the Salicru API has `price` and `paidPrice` fields, but they are app defaults, not the contracted tariff.
- One fixed price per sensor is accepted; per-hour or P1/P2/P3 time-of-use pricing needs a separate price sensor (out of scope for this repo).

### 5. After setup and troubleshooting

- Statistics start when the sensors are added: the chart is empty before that moment and there is no backfill.
- The **Now** tab (ES: «Ahora») computes consumption = solar + grid (signed). Quick sanity check: `solar + grid = consumption` (for example, 310 W solar, −100 W grid → 210 W consumption).
- The official Salicru app shows an "Updated at" time and refreshes every few minutes; check that timestamp before suspecting the integration.
- At night `plant_status` may show `WARNING` while everything else keeps reporting normally; daily energy counters reset at midnight and Home Assistant handles the `total_increasing` reset by itself.

**Home Assistant documentation:** [Energy](https://www.home-assistant.io/docs/energy/) and [Home consumption](https://www.home-assistant.io/docs/energy/home-consumption/).

**Entity IDs:** entity IDs include the plant device name (the plant name from the cloud account, or `Salicru Equinox <plant_id>` as a fallback). Pick sensors by display name in the Energy panel, or check the exact entity ID on the integration's device page in **Settings → Devices & services**.

---

## 🤖 Example automation

This automation alerts you when the plant reports zero power at midday while the sun is up: a time trigger at 12:30, sun elevation above 15°, plant power below 0.1 kW, and a persistent notification.

Replace the illustrative entity ID `sensor.home_plant_plant_power` with your own plant power entity ID before saving.

```yaml
alias: "Salicru Equinox: no production at midday"
description: Alert when the plant reports near-zero power at midday while the sun is up.
trigger:
  - platform: time
    at: "12:30:00"
condition:
  - condition: numeric_state
    entity_id: sun.sun
    attribute: elevation
    above: 15
  - condition: numeric_state
    entity_id: sensor.home_plant_plant_power
    below: 0.1
action:
  - action: persistent_notification.create
    data:
      title: "Salicru Equinox: no solar production"
      message: >-
        The plant reported near-zero power at midday while the sun is up.
        Check the inverter and the plant status.
mode: single
```

---

## 📚 References

**Home Assistant and Marketplace documentation:**

- Home Assistant docs — apps vs integrations: https://www.home-assistant.io/docs/apps-and-integrations/
- HACS integration requirements: https://www.hacs.xyz/docs/publish/integration/
- Publishing a custom integration (Marketplace guide): https://contributors.home-assistant.io/marketplace/guides/integrations/

**Salicru hardware manuals:**

- Salicru EQUINOX2 S/SX manual: https://www.dmi.es/pdf/8862/98927/22923400/manual-pdf.pdf
- Salicru EQUINOX2 T manual: https://www.dmi.es/pdf/8862/98935/22924776/manual-pdf.pdf

**Community projects (reference only — no community code or text was copied):**

- Community add-on: https://github.com/aeespigares/salicru-equinox-ha
- Community Prometheus exporter: https://github.com/alejandroscf/prometheus_salicru_exporter

---

## 🇪🇸 Español

**Salicru Equinox** monitoriza plantas Salicru EQUINOX2 desde Home Assistant en **solo lectura**, sin control en tiempo real, con una cadencia de nube de unos **5 minutos**.

- **Instalación y configuración:** instala desde el Marketplace (HACS) o con el repositorio
  `https://github.com/javimb/salicru-equinox-ha`, y añade la integración en **Ajustes → Dispositivos y
  servicios → Añadir integración → Salicru Equinox** con correo, contraseña e **ID de planta** (el
  número en `https://equinox.salicru.com/plant/<plant_id>/measures`).
- **Panel de energía:** asigna **Generación diaria** (`daily_generation`) a **Producción solar**,
  **Energía importada** (`import_energy`) a **Consumo de red** y **Energía exportada** (`export_energy`)
  a **Retorno a red**; elige **Estándar** como **Tipo de medición de potencia** con **Potencia de red**
  (`grid_power`), asigna **Potencia de la planta** (`plant_power`) a la potencia solar y **no añadas**
  **Consumo diario** (`daily_consumption`) como contador doméstico, porque el panel ya calcula el
  consumo. La pestaña **Ahora** necesita los sensores de potencia.
- **Aviso:** proyecto **no oficial**, sin afiliación ni respaldo de Salicru; usa su **API privada** y
  puede dejar de funcionar en cualquier momento.
