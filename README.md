# Salicru Equinox

A read-only Home Assistant custom integration that monitors a Salicru **EQUINOX2** solar inverter
through the Salicru EQUINOX cloud. It exposes the plant and inverter data as native Home Assistant
sensors (power, daily energy, grid import/export, diagnostics), ready for the Energy dashboard and
dashboard cards. It is a cloud-polling integration: no MQTT, no add-on, no local Modbus. Use it for
**monitoring, not real-time control** — the cloud updates about every 5 minutes.

Author: Javi Imbernón. Licence: MIT.

## Disclaimer

This is an **unofficial** project. It is **not affiliated with, endorsed by, or supported by
Salicru**.

The integration uses Salicru's **private EQUINOX web API**, which is not public. Salicru can change,
restrict, or break it at any time, and this project may stop working as a result. The software is
provided **without warranty** of any kind (see `LICENSE`).

## Requirements

- Home Assistant **2026.11.0** or newer (Marketplace / HACS is built in since 2026.11).
- A Salicru EQUINOX cloud account with access to the plant to monitor (owner or shared user).
- Internet access: the integration polls the Salicru EQUINOX cloud (`cloud_polling`).
- No extra Python requirements (`requirements: []`).

## Installation (Marketplace / HACS)

1. Open the **Marketplace** (HACS) UI in Home Assistant.
2. Add a custom repository with the URL `https://github.com/javimb/salicru-equinox-ha` and the
   category **Integration**.
3. Find and install **Salicru Equinox**.
4. Restart Home Assistant if the Marketplace prompts you to.

Installation is UI-only: you do not need to copy files.

## Configuration

1. Go to **Settings → Devices & services** and click **Add integration**.
2. Search for **Salicru Equinox**.
3. Enter:
   - **Email** — your Salicru EQUINOX cloud account email (for example `you@example.com`).
   - **Password** — your EQUINOX account password.
   - **Plant ID** — the numeric plant identifier.
4. The integration tests the connection before saving. It reports if the credentials are invalid, the
   plant is not accessible with the account, or the cloud cannot be reached.

**How to find the Plant ID:** log in to `https://equinox.salicru.com`, open your plant, and look at
the browser address. The Plant ID is the number in
`https://equinox.salicru.com/plant/<plant_id>/measures`.

**Options flow:** open the integration entry and choose **Configure** to set the **polling interval**
in seconds. The default is **300 s** (5 minutes); the minimum is **60 s**. One config entry covers one
plant; add the integration again for another plant.

**Reauthentication:** if the stored session expires or the credentials change, Home Assistant shows a
reauthentication prompt for the integration. Enter the email and the updated password.

## Monitoring, not real-time control

This integration is **read-only** and is intended for monitoring. It does **not** write to the cloud,
does **not** control the inverter, and has **no** zero-injection or settings features.

The cloud cadence is about **5 minutes** (default poll interval 300 s). Values are snapshots from the
cloud, not a live meter reading.

**Optional hardening:** consider a dedicated EQUINOX account for Home Assistant instead of your main
account. Ask the installer to invite it to the plant as `sharedUser`. Reading works the same with a
shared account.

## Entities and availability

Each plant device exposes these sensors:

| Entity | Key | Unit | Notes |
| --- | --- | --- | --- |
| Plant power | `plant_power` | kW | Instantaneous plant production |
| Daily generation | `daily_generation` | kWh | Energy generated today; solar production slot |
| Daily consumption | `daily_consumption` | kWh | Not added to the Energy panel (see below) |
| Import energy | `import_energy` | kWh | Energy imported from grid today; grid consumption slot |
| Export energy | `export_energy` | kWh | Energy exported to grid today; grid return slot |
| Self-consumption | `self_consumption` | kWh | Solar energy consumed on site today |
| Grid power | `grid_power` | kW | Positive = importing, negative = exporting |
| Plant demand | `plant_demand` | kW | Instantaneous plant demand |
| Alarm count | `alarm_count` | — | Diagnostic: number of inverter alarms |
| Alarms | `alarms` | — | Diagnostic: alarm list (text; `unknown` when empty) |
| Plant status | `plant_status` | — | Diagnostic text: `NORMAL`, `WARNING`, or `OFFLINE` |
| Last update | `last_update` | timestamp | Diagnostic: time of the cloud sample |

Each inverter is a sub-device with one power sensor:

| Entity | Key | Unit | Notes |
| --- | --- | --- | --- |
| Inverter power | `inverter_power` | kW | One sensor per inverter |

Plant availability binary sensor:

| Entity | Key | Notes |
| --- | --- | --- |
| Plant connected | `plant_connected` | On when the sample is fresh and every device is `CONNECTED` |

**Staleness rule (2 hours):** on a successful refresh, if the cloud sample (`timestamp`) is missing or
older than **2 hours**, the measurement and energy sensors and `last_update` become `unavailable`.
`plant_connected` does **not** become unavailable: it reports **off** while staying available.
Diagnostic sensors (`alarm_count`, `alarms`, `plant_status`) stay available while the API answers. A
failed refresh (network or server error) makes all entities of the entry `unavailable`.

**Night behaviour:** after sunset, `plant_status` can show `WARNING` while the devices stay
`CONNECTED` and no alarms exist. This is normal, not a fault. Daily counters reset to 0 at midnight;
Home Assistant handles the reset of the `total_increasing` sensors automatically, so you need no
helpers or `utility_meter`.

## Energy panel setup

The energy sensors have `device_class: energy` and `state_class: total_increasing`, so they work in
the Energy dashboard without helpers.

1. Open the Energy panel: in the sidebar click **Energy**, or go to **Settings → Dashboards → Energy**.
2. Add **Solar production**: choose **Daily generation** (`daily_generation`).
3. Add **Grid consumption**: choose **Import energy** (`import_energy`).
4. Add **Grid return**: choose **Export energy** (`export_energy`).

**Why not add Daily consumption?** The Energy panel computes consumption itself as
*solar + import − export*. If you also add **Daily consumption** (`daily_consumption`), the same
energy is counted twice. Do not add it to the Energy panel.

**Power sensors:** the kW sensors (**Plant power**, **Grid power**, **Plant demand**, and
**Inverter power**) have **no slot** in the Energy panel. Use them in dashboard cards and
automations.

**Entity IDs:** entity IDs include the plant device name (the plant name from the cloud account, or
`Salicru Equinox <plant_id>` as a fallback). Pick sensors by display name in the Energy panel, or
check the exact entity ID on the integration's device page in **Settings → Devices & services**.

## Example automation

This automation alerts you when the plant reports zero power at midday while the sun is up. It uses
a time trigger at 12:30, checks that the sun elevation is above 15° and that the plant power sensor
is below 0.1 kW, and creates a persistent notification.

Replace the illustrative entity ID `sensor.home_plant_plant_power` with your own plant power entity ID
before saving.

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

## References

Home Assistant and Marketplace documentation:

- Home Assistant docs — apps vs integrations: https://www.home-assistant.io/docs/apps-and-integrations/
- HACS integration requirements: https://www.hacs.xyz/docs/publish/integration/
- Publishing a custom integration (Marketplace guide): https://contributors.home-assistant.io/marketplace/guides/integrations/

Salicru hardware manuals:

- Salicru EQUINOX2 S/SX manual: https://www.dmi.es/pdf/8862/98927/22923400/manual-pdf.pdf
- Salicru EQUINOX2 T manual: https://www.dmi.es/pdf/8862/98935/22924776/manual-pdf.pdf

Community projects (**reference only** — no community code or text was copied):

- Community add-on: https://github.com/aeespigares/salicru-equinox-ha
- Community Prometheus exporter: https://github.com/alejandroscf/prometheus_salicru_exporter

## Español

**Salicru Equinox** es una integración personalizada de Home Assistant para la **monitorización de
solo lectura** de plantas Salicru EQUINOX2 a través de la nube de Salicru EQUINOX. No permite control
en tiempo real ni escritura en el inversor; la cadencia de la nube es de unos **5 minutos**.

- **Instalación:** abre el Marketplace (HACS), añade el repositorio
  `https://github.com/javimb/salicru-equinox-ha` como integración personalizada e instala
  **Salicru Equinox**.
- **Configuración:** **Ajustes → Dispositivos y servicios → Añadir integración → Salicru Equinox**.
  Introduce tu correo, contraseña e **ID de planta** (el número en la URL
  `https://equinox.salicru.com/plant/<plant_id>/measures`). El intervalo de sondeo por defecto es de
  300 s (mínimo 60 s).
- **Panel de energía:** asigna **Generación diaria** (`daily_generation`) a **Producción solar**,
  **Energía importada** (`import_energy`) a **Consumo de red** y **Energía exportada**
  (`export_energy`) a **Retorno a red**. **No añadas** **Consumo diario** (`daily_consumption`): el
  panel ya calcula el consumo como solar + importada − exportada y se contaría dos veces.
- **Aviso legal:** proyecto **no oficial**, sin afiliación ni respaldo de Salicru. Usa la **API
  privada** de Salicru y puede dejar de funcionar en cualquier momento. Se ofrece **sin garantía**.
