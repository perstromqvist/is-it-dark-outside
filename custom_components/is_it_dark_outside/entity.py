"""Base entity for Is It Dark Outside."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .engine import DarknessEngine


class DarknessEntity(Entity):
    """Common behaviour: push updates from the engine."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, engine: DarknessEngine, entry: ConfigEntry, key: str) -> None:
        """Initialise the entity."""
        self._engine = engine
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to engine updates."""
        await super().async_added_to_hass()
        self.async_on_remove(self._engine.async_add_listener(self._handle_engine_update))

    @callback
    def _handle_engine_update(self) -> None:
        self.async_write_ha_state()
