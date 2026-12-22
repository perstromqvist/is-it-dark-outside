"""Select: Eco / Balanced / Comfort."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DarknessConfigEntry
from .const import CONF_LEVEL, LEVELS
from .entity import DarknessEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DarknessConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the level select."""
    async_add_entities([LevelSelect(entry.runtime_data, entry)])


class LevelSelect(DarknessEntity, SelectEntity):
    """Choose how long the lights should be on."""

    _attr_translation_key = "level"
    _attr_options = LEVELS

    def __init__(self, engine, entry) -> None:
        """Initialise the select."""
        super().__init__(engine, entry, "level")

    @property
    def current_option(self) -> str:
        """Return the active level."""
        return self._engine.level

    async def async_select_option(self, option: str) -> None:
        """Persist the level; the options listener applies it in place."""
        self.hass.config_entries.async_update_entry(
            self._entry, options={**self._entry.options, CONF_LEVEL: option}
        )
