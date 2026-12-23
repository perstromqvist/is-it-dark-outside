# Changelog

## 0.1.0

Initial release.

- `binary_sensor.is_it_dark_outside`: on when it is dark outside, based on the sun's elevation and cloud coverage from your weather entity
- Hysteresis (Schmitt trigger) and separate on/off delays, so the sensor does not flicker
- Eco, Balanced and Comfort levels, also available as a `select` entity
- Diagnostic *Sun margin* sensor (degrees, negative means dark)
- Config flow (weather entity and level) and options flow with an advanced tuning section
- State is restored after a restart
- Diagnostics download
- Brand images (`icon`, `logo` and dark variants) in `custom_components/is_it_dark_outside/brand/`
- Swedish and English translations
