"""Diagnostics for Is It Dark Outside."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import DarknessConfigEntry
from .const import SUN_ENTITY_ID


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DarknessConfigEntry
) -> dict[str, Any]:
    """Return the config entry, the engine state and the inputs it reads."""
    engine = entry.runtime_data
    sun = hass.states.get(SUN_ENTITY_ID)
    weather = hass.states.get(engine.weather_entity)
    return {
        "entry": {"data": dict(entry.data), "options": dict(entry.options)},
        "engine": engine.as_diagnostics(),
        "sun": (
            {
                "state": sun.state,
                "elevation": sun.attributes.get("elevation"),
                "rising": sun.attributes.get("rising"),
            }
            if sun
            else None
        ),
        "weather": (
            {
                "entity_id": weather.entity_id,
                "state": weather.state,
                "cloud_coverage": weather.attributes.get("cloud_coverage"),
                "attributes": sorted(weather.attributes),
            }
            if weather
            else None
        ),
    }
