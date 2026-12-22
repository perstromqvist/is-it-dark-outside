"""Constants for Is It Dark Outside."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "is_it_dark_outside"

# Config / options keys
CONF_WEATHER_ENTITY = "weather_entity"
CONF_LEVEL = "level"
CONF_BASE_THRESHOLD = "base_threshold"
CONF_CLOUD_WEIGHT = "cloud_weight"
CONF_HYSTERESIS = "hysteresis"
CONF_DELAY_ON = "delay_on"
CONF_DELAY_OFF = "delay_off"
SECTION_ADVANCED = "advanced"

# Comfort levels. Higher offset = "dark" is declared earlier in the evening and
# lifted later in the morning (lights on for longer).
LEVEL_ECO = "eco"
LEVEL_BALANCED = "balanced"
LEVEL_COMFORT = "comfort"
LEVELS = [LEVEL_ECO, LEVEL_BALANCED, LEVEL_COMFORT]
LEVEL_OFFSETS: dict[str, float] = {
    LEVEL_ECO: -2.0,
    LEVEL_BALANCED: 0.0,
    LEVEL_COMFORT: 2.0,
}

# Defaults (degrees of sun elevation / minutes)
DEFAULT_LEVEL = LEVEL_BALANCED
DEFAULT_BASE_THRESHOLD = 1.0
DEFAULT_CLOUD_WEIGHT = 0.07
DEFAULT_HYSTERESIS = 1.5
DEFAULT_DELAY_ON = 5
DEFAULT_DELAY_OFF = 10

# Used only if the weather entity has never reported a cloud coverage value.
FALLBACK_CLOUD_COVERAGE = 50.0

SUN_ENTITY_ID = "sun.sun"
RECALC_INTERVAL = timedelta(minutes=1)
