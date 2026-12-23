<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/perstromqvist/is-it-dark-outside/main/custom_components/is_it_dark_outside/brand/dark_logo.png">
    <img src="https://raw.githubusercontent.com/perstromqvist/is-it-dark-outside/main/custom_components/is_it_dark_outside/brand/logo.png" alt="Is It Dark Outside" width="440">
  </picture>
</p>

<h1 align="center">Is It Dark Outside for Home Assistant</h1>

<p align="center">
  One stable "it is dark" sensor for your lights. No more flicker, no more patchwork of times, lux sensors and sunset offsets.
</p>

<p align="center">
  <a href="https://github.com/hacs/integration">
    <img src="https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge" alt="HACS Custom">
  </a>
  <a href="https://github.com/perstromqvist/is-it-dark-outside/releases">
    <img src="https://img.shields.io/github/v/release/perstromqvist/is-it-dark-outside?style=for-the-badge&v=1" alt="Latest release">
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/github/license/perstromqvist/is-it-dark-outside?style=for-the-badge" alt="License">
  </a>
  <a href="https://www.home-assistant.io/">
    <img src="https://img.shields.io/badge/Home%20Assistant-2026.2%2B-blueviolet?style=for-the-badge&logo=homeassistant&logoColor=white" alt="Home Assistant 2026.2+">
  </a>
  <img src="https://img.shields.io/badge/Coding%20by-Claude-D97757?style=for-the-badge" alt="Coding by Claude">
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=perstromqvist&repository=is-it-dark-outside&category=integration">
    <img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS">
  </a>
</p>

---

A custom Home Assistant integration that answers one question well: **is it dark outside right now?** It combines the sun's elevation with cloud cover from your weather integration and turns the result into a single `binary_sensor` that is safe to base every light automation on.

Time-based rules go wrong when the seasons change. Sunset offsets leave you in the dark in winter. A lux sensor inside the room sees its own lamps and starts flapping. This integration avoids both: the sun's elevation already encodes your latitude, the season and whether the sun is rising or setting, so it behaves correctly all year, anywhere, with nothing to adjust for daylight saving time.

> [!IMPORTANT]
> Your weather entity must expose a `cloud_coverage` attribute. See [Requirements](#-requirements) for the integrations that do.

## ✨ Features

- **One sensor for all your lights.** `binary_sensor.is_it_dark_outside` is on when it is dark outside. Keep the "should *this* lamp be on?" logic (presence, motion, scenes) in your automations.
- **Works at any latitude, all year.** Based on the sun's elevation, so a Swedish December and a Spanish July both come out right without special cases.
- **Reacts to the weather.** A heavily overcast winter day can count as dark even around noon, while a cloudy summer afternoon never does.
- **Three levels.** **Eco** (lights on later, off earlier), **Balanced** and **Comfort** (lights on earlier, off later). Change level from a dashboard with the included `select` entity.
- **No flicker.** Hysteresis and separate on/off delays absorb passing clouds and borderline light.
- **Survives restarts.** The state is restored, so a restart in the grey zone does not flip your lights.
- **Tunable when you want it.** Sensible defaults, plus an advanced section for base threshold, cloud weight, hysteresis and delays.
- **Diagnostic sun margin sensor.** See exactly how close you are to the switching point.
- **Set up in the UI.** No YAML. Swedish and English translations.

## 🧠 How it works

```
sun.sun elevation ──┐
                    ├──► margin ──► hysteresis ──► delays ──► binary_sensor.is_it_dark_outside
weather cloud cover ┘      ▲
                           └── level (Eco / Balanced / Comfort)
```

Every minute, and whenever the sun or the weather changes, the integration computes a **margin** in degrees:

```
margin = sun elevation − (base threshold + cloud cover % × cloud weight + level offset)
```

- A **negative** margin means dark, a **positive** margin means light.
- With defaults the threshold is about **1°** on a clear day (dark shortly after sunset) and about **8°** under 100 % cloud.
- The level shifts the threshold by **−2°** (Eco), **0°** (Balanced) or **+2°** (Comfort).
- A **Schmitt trigger** turns the margin into on/off. When light, the margin must fall below **−1.5°** before it becomes dark. When dark, it must rise above **+1.5°** before it becomes light.
- The change is applied only after a **delay**: 5 minutes before turning dark, 10 minutes before turning light.

### What to expect

Approximate times when the sensor is **on** (dark) in Stockholm with default settings, before the delays. Sun position is calculated for 59.33° N, 18.07° E, so your own times will differ with location and local conditions.

| Day and weather | Eco | Balanced | Comfort |
|---|---|---|---|
| Winter solstice, clear | until 09:00, from 15:08 | until 09:28, from 14:45 | until 10:02, from 14:19 |
| Winter solstice, overcast | dark all day | dark all day | dark all day |
| Spring equinox, clear | until 06:01, from 18:16 | until 06:16, from 18:00 | until 06:32, from 17:44 |
| Spring equinox, overcast | until 06:56, from 17:20 | until 07:12, from 17:05 | until 07:29, from 16:48 |
| Midsummer, clear | until 03:48, from 22:32 | until 04:11, from 22:04 | until 04:33, from 21:40 |
| Midsummer, overcast | until 05:02, from 21:07 | until 05:21, from 20:47 | until 05:39, from 20:28 |

Times are local clock time (CET in winter and spring, CEST in summer).

## 📋 Requirements

- Home Assistant **2026.2.0** or newer
- [HACS](https://hacs.xyz/) (or manual installation)
- The `sun` integration (enabled by default)
- A weather entity that reports **`cloud_coverage`**

The integration deliberately does not guess cloud cover from the weather *condition* (sunny, cloudy and so on). If the weather entity you pick has no `cloud_coverage`, setup tells you. You can check yours under **Developer tools → States**: open your `weather.*` entity and look for `cloud_coverage` in the attributes.

Home Assistant core weather integrations that report a **current** `cloud_coverage` (checked against Home Assistant core in December 2026):

| Integration | Works |
|---|---|
| AccuWeather | ✅ |
| Apple WeatherKit | ✅ |
| Foreca | ✅ |
| Google Weather | ✅ |
| Meteo.lt | ✅ |
| Met.no (Meteorologisk institutt) | ✅ |
| Met Éireann | ✅ |
| OpenWeatherMap | ✅ |
| SMHI | ✅ |
| Template weather | ✅ if you provide `cloud_coverage` yourself |

Core integrations that do **not** report a current `cloud_coverage`, and therefore do not work: AEMET, Buienradar, Ecobee, Environment Canada, HKO, IPMA, IRM KMI, Météo-France, Meteoclimatic, Met Office, NWS, Open-Meteo (forecast only), Tomorrow.io, WeatherFlow Cloud, Xiaomi and ZAMG.

If you use one of those, you can build a [template weather entity](https://www.home-assistant.io/integrations/weather.template/) that exposes `cloud_coverage` from another source. Custom (HACS) weather integrations are not covered by this list, so check their attributes as described above.

## 📦 Installation

### Via HACS (recommended)

1. Click the **Open in HACS** badge above, or go to **HACS → ⋮ → Custom repositories** and add `https://github.com/perstromqvist/is-it-dark-outside` with category **Integration**.
2. Download **Is It Dark Outside**.
3. Restart Home Assistant.

### Manual

Copy the `custom_components/is_it_dark_outside` folder to `/config/custom_components/is_it_dark_outside` and restart Home Assistant.

## ⚙️ Setup

1. Go to **Settings → Devices & services → Add integration** and search for **Is It Dark Outside**.
2. Pick the **weather entity** that provides cloud cover.
3. Pick a **level**: Eco, Balanced or Comfort.
4. Done. A device named *Is It Dark Outside* is created with all entities.

> [!TIP]
> You can change the level at any time from the **Light level** select entity, so it is easy to put on a dashboard or switch from an automation.

## 🗑️ Entities

All entities belong to one device, *Is It Dark Outside*.

| Entity | Type | Description |
|--------|------|-------------|
| `binary_sensor.is_it_dark_outside` | on/off | **On when it is dark outside.** Use this in your automations. |
| `select.is_it_dark_outside_light_level` | select | Eco, Balanced or Comfort. Changes take effect immediately and are remembered. |
| `sensor.is_it_dark_outside_sun_margin` | degrees | Diagnostic. Negative means dark. Handy for tuning and history graphs. |

### Attributes

**Dark sensor** (`binary_sensor.is_it_dark_outside`)

| Attribute | Example | Description |
|-----------|---------|-------------|
| `margin` | `-2.3` | Current margin in degrees. |
| `level` | `balanced` | Active level. |
| `cloud_coverage` | `100.0` | Cloud cover in percent that the calculation used. |
| `cloud_coverage_reported` | `true` | Whether the weather entity has reported `cloud_coverage` since startup. |
| `weather_entity` | `weather.home` | The weather entity in use. |

## 🔔 Options

Open **Configure** on the integration:

| Option | Description |
|--------|-------------|
| Weather entity | The weather entity that provides `cloud_coverage`. |
| Level | Eco, Balanced or Comfort. Same as the select entity. |

Expand **Advanced tuning** to adjust the model. The defaults suit most homes:

| Option | Default | Effect |
|--------|---------|--------|
| Base threshold | `1.0°` | Sun elevation below which it counts as dark in clear weather. Higher means dark earlier. |
| Cloud weight | `0.07 °/%` | Extra threshold per percent of cloud cover. Higher means clouds count as dark sooner. |
| Hysteresis | `1.5°` | Dead band on each side of the threshold. Larger is steadier but switches later. |
| Delay before dark | `5 min` | The margin must stay dark this long before the sensor turns on. |
| Delay before light | `10 min` | The margin must stay light this long before the sensor turns off. |

> [!TIP]
> Add the **Sun margin** sensor to a history graph for a few days and compare it with how dark it really was. If evenings feel too early or too late, adjust the base threshold. If grey days are handled badly, adjust the cloud weight.

Changes are applied in place, without reloading the integration, so the current state is kept.

## 🤖 Examples

### Lights on when it gets dark

```yaml
automation:
  - alias: "Living room lights when dark"
    triggers:
      - trigger: state
        entity_id: binary_sensor.is_it_dark_outside
        to: "on"
    conditions:
      - condition: state
        entity_id: binary_sensor.living_room_presence
        state: "on"
    actions:
      - action: light.turn_on
        target:
          area_id: living_room
```

### Lights off when it gets light

```yaml
automation:
  - alias: "Living room lights off in daylight"
    triggers:
      - trigger: state
        entity_id: binary_sensor.is_it_dark_outside
        to: "off"
    actions:
      - action: light.turn_off
        target:
          area_id: living_room
```

### Eco when nobody is home

```yaml
automation:
  - alias: "Light level follows presence"
    triggers:
      - trigger: state
        entity_id: zone.home
    actions:
      - action: select.select_option
        target:
          entity_id: select.is_it_dark_outside_light_level
        data:
          option: >-
            {{ 'comfort' if states('zone.home') | int(0) > 0 else 'eco' }}
```

### Dashboard card

```yaml
type: entities
title: Outdoor light
entities:
  - entity: binary_sensor.is_it_dark_outside
  - entity: select.is_it_dark_outside_light_level
  - entity: sensor.is_it_dark_outside_sun_margin
```

Remember to replace the example presence entity with your own. The entity IDs above are created for the device name *Is It Dark Outside*.

## 🔧 Troubleshooting

| Symptom | Likely cause |
|---------|--------------|
| *This weather entity does not report cloud_coverage* in setup | The weather entity has no `cloud_coverage` attribute. Pick another one, see [Requirements](#-requirements). |
| *This weather entity is unavailable right now* in setup | The weather integration has not loaded or has no data yet. Try again in a minute. |
| Lights come on much too early on grey days | The cloud weight is high for your climate. Lower it in **Advanced tuning**. |
| Lights come on too late in the evening | Raise the base threshold, or switch to **Comfort**. |
| Sensor reacts slowly | That is the delays. Lower **Delay before dark** and **Delay before light**. |
| `cloud_coverage_reported` is `false` | The weather entity has not reported `cloud_coverage` since startup. A neutral 50 % is assumed until it does, and a warning is logged. |

To see exactly what the integration is working from, download diagnostics from the device page (⋮ → *Download diagnostics*). It contains the settings, the current margin, and the sun and weather values in use.

Enable debug logging in `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.is_it_dark_outside: debug
```

## 🙋 Contributing

Issues and pull requests are welcome. If the sensor switches at a time that feels wrong for your location, open an issue with your diagnostics file and roughly when it should have switched. Tests run with `pytest` using [pytest-homeassistant-custom-component](https://github.com/MatthewFlamm/pytest-homeassistant-custom-component).

```bash
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
```

Similar ground is covered by [Illuminance](https://github.com/pnbruckner/ha-illuminance), which estimates outdoor lux, and [Sun2](https://github.com/pnbruckner/ha-sun2), which has elevation based binary sensors. This integration is a small ready-made "is it dark" sensor with levels, hysteresis and delays.

## 📄 License

MIT. See [LICENSE](LICENSE). Free to use. Built together with [Claude](https://claude.ai).
