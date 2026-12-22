# Is It Dark Outside

A Home Assistant integration that gives you **one stable `binary_sensor` that says whether it is dark outside**, so your lights stop flapping and stop being a patchwork of times, lux sensors and sunset offsets.

It works the same way all year and at any latitude, because it is built on the sun's **elevation** (which already encodes your position, the season and whether the sun is rising or setting) and on **cloud cover** from your weather integration.

- One sensor to base every light automation on: `binary_sensor.is_it_dark_outside`
- Three levels: **Eco**, **Balanced**, **Comfort**, to decide how long the lights should be on
- Hysteresis and on/off delays built in, so no more rapid on/off flicker
- Fully configured from the UI, no YAML
- Swedish and English translations

## Requirements

**Your weather entity must expose a `cloud_coverage` attribute.** The integration does not guess cloud cover from the weather *condition* (sunny, cloudy, ...). If your weather entity has no `cloud_coverage`, setup will tell you and you need to pick another one.

Check yours in **Developer tools → States**: find your `weather.*` entity and look for `cloud_coverage: <number>` among the attributes.

Home Assistant core weather integrations that report a **current** `cloud_coverage` (checked against Home Assistant core in December 2026):

| Works | Integration |
|---|---|
| ✅ | AccuWeather |
| ✅ | Apple WeatherKit |
| ✅ | Foreca |
| ✅ | Google Weather |
| ✅ | Meteo.lt |
| ✅ | Met.no (Meteorologisk institutt) |
| ✅ | Met Éireann |
| ✅ | OpenWeatherMap |
| ✅ | SMHI |
| ✅ | Template weather (if you set `cloud_coverage` yourself) |

Core weather integrations that do **not** report a current `cloud_coverage` and therefore do not work: AEMET, Buienradar, Ecobee, Environment Canada, HKO, IPMA, IRM KMI, Météo-France, Meteoclimatic, Met Office, NWS, Open-Meteo (forecast only), Tomorrow.io, WeatherFlow Cloud, Xiaomi, ZAMG and a few others. If you use one of these, you can create a [template weather entity](https://www.home-assistant.io/integrations/weather.template/) that exposes `cloud_coverage` from another source.

Custom (HACS) weather integrations are not covered by this list. Check the attributes as described above.

Also required: the `sun` integration (enabled by default in Home Assistant).

## Installation

### HACS (custom repository)

1. HACS → ⋮ → **Custom repositories**
2. Add `https://github.com/perstromqvist/is-it-dark-outside`, category **Integration**
3. Install **Is It Dark Outside** and restart Home Assistant
4. **Settings → Devices & services → Add integration → Is It Dark Outside**

### Manual

Copy `custom_components/is_it_dark_outside` into your Home Assistant `config/custom_components/` folder, restart, and add the integration as above.

## Setup

You choose two things:

| Option | Meaning |
|---|---|
| **Weather entity** | The weather entity that provides `cloud_coverage` |
| **Level** | Eco, Balanced or Comfort (see below) |

## Entities

| Entity | Purpose |
|---|---|
| `binary_sensor.is_it_dark_outside` | **On when it is dark outside.** Use this in your automations. |
| `select.is_it_dark_outside_light_level` | Change the level (Eco / Balanced / Comfort) from a dashboard or automation |
| `sensor.is_it_dark_outside_sun_margin` | Diagnostic: the margin in degrees. Negative means dark. Handy for tuning |

The binary sensor also has attributes (`margin`, `level`, `cloud_coverage`, `cloud_coverage_reported`, `weather_entity`) that show what the decision is based on.

## Levels

| Level | Behaviour |
|---|---|
| **Eco** | Lights on later in the evening, off earlier in the morning. Shortest lit time |
| **Balanced** | In between (default) |
| **Comfort** | Lights on earlier, off later. Longest lit time |

Eco and Comfort shift the darkness threshold by 2° of sun elevation in either direction.

## How it works

Every minute (and whenever the sun or the weather changes) it computes a **margin**:

```
margin = sun elevation − (base threshold + cloud cover % × cloud weight + level offset)
```

- A **negative** margin means dark, a **positive** one means light.
- On a clear day the threshold is about 1° (dark shortly after sunset). With 100 % cloud it is about 8°, so a heavily overcast winter day can count as dark even around noon, while a cloudy summer afternoon never does.
- A **Schmitt trigger** (hysteresis) turns the margin into on/off: when light it needs to drop below −1.5° to become dark, and when dark it needs to rise above +1.5° to become light.
- **Delays** (5 min before dark, 10 min before light by default) absorb short fluctuations such as a passing cloud.
- The state is **restored after a restart**, so a restart in the dead band does not flip your lights.

Because it uses the sun's elevation, there is nothing to configure for daylight saving time, latitude or season.

### Advanced options

Open the integration's **Configure** dialog and expand **Advanced tuning**. The defaults suit most homes.

| Option | Default | Effect |
|---|---|---|
| Base threshold | 1.0° | Sun elevation below which it counts as dark in clear weather. Higher means dark earlier |
| Cloud weight | 0.07 °/% | Extra threshold per percent of cloud cover. Higher means clouds count as dark sooner |
| Hysteresis | 1.5° | Dead band on each side of the threshold |
| Delay before dark | 5 min | The margin must stay dark this long before the sensor turns on |
| Delay before light | 10 min | The margin must stay light this long before the sensor turns off |

Tip: add the **Sun margin** sensor to a history graph for a few days, compare it with how dark it actually was, and adjust the base threshold and cloud weight.

## Example automation

```yaml
alias: Living room lights when dark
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
mode: single
```

Keep the "should this particular light be on?" decision (presence, motion, scene) in your automations and let this sensor answer only "is it dark outside?".

## Limitations

- It models outdoor light from the sun and cloud cover. It does not measure it. A real outdoor lux sensor is more accurate; support for one is a possible future addition.
- It requires a weather entity with `cloud_coverage` (see Requirements).
- If the weather entity has never reported `cloud_coverage` since startup, 50 % is assumed until it does, and a warning is logged.

## Prior art

Similar ground is covered by [Illuminance](https://github.com/pnbruckner/ha-illuminance) (estimates outdoor lux) and [Sun2](https://github.com/pnbruckner/ha-sun2) (elevation based binary sensors). This integration is a small, ready-made "is it dark" sensor with levels, hysteresis and delays.

## Development

```bash
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
```

## License and credits

Free to use, MIT licensed, see [LICENSE](LICENSE). Contributions are welcome.

Built together with [Claude](https://claude.ai) by Anthropic, which contributed to the design and code.
