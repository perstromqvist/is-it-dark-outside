"""Binary sensor: is it dark outside?"""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import DarknessConfigEntry
from .entity import DarknessEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DarknessConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensor."""
    async_add_entities([DarknessBinarySensor(entry.runtime_data, entry)])


class DarknessBinarySensor(DarknessEntity, BinarySensorEntity, RestoreEntity):
    """On when it is dark outside."""

    _attr_name = None  # the primary entity takes the device name
    _attr_translation_key = "dark"

    def __init__(self, engine, entry) -> None:
        """Initialise the binary sensor."""
        super().__init__(engine, entry, "dark")

    async def async_added_to_hass(self) -> None:
        """Restore the previous state so hysteresis survives restarts."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in (STATE_ON, STATE_OFF):
            self._engine.restore(last.state == STATE_ON)

    @property
    def is_on(self) -> bool:
        """Return True when it is dark outside."""
        return self._engine.is_dark

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the numbers behind the decision."""
        return {
            "margin": self._engine.margin,
            "level": self._engine.level,
            "cloud_coverage": self._engine.cloud_coverage,
            "cloud_coverage_reported": self._engine.cloud_known,
            "weather_entity": self._engine.weather_entity,
        }
