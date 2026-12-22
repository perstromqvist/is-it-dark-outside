"""Diagnostic sensor: the sun margin in degrees."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import DEGREE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DarknessConfigEntry
from .entity import DarknessEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DarknessConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the margin sensor."""
    async_add_entities([SunMarginSensor(entry.runtime_data, entry)])


class SunMarginSensor(DarknessEntity, SensorEntity):
    """Sun elevation minus the dark threshold. Negative means dark."""

    _attr_translation_key = "margin"
    _attr_native_unit_of_measurement = DEGREE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_suggested_display_precision = 1

    def __init__(self, engine, entry) -> None:
        """Initialise the sensor."""
        super().__init__(engine, entry, "margin")

    @property
    def native_value(self) -> float | None:
        """Return the margin in degrees."""
        return self._engine.margin
