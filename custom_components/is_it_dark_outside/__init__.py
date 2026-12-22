"""Is It Dark Outside: a stable "it is dark outside" binary sensor."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .engine import DarknessEngine

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR, Platform.SELECT]

type DarknessConfigEntry = ConfigEntry[DarknessEngine]


async def async_setup_entry(hass: HomeAssistant, entry: DarknessConfigEntry) -> bool:
    """Set up Is It Dark Outside from a config entry."""
    engine = DarknessEngine(hass, entry)
    entry.runtime_data = engine

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Start after the entities exist, so restored state is applied first.
    engine.async_start()
    entry.async_on_unload(engine.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: DarknessConfigEntry) -> None:
    """Apply changed options in place (no reload, so the state is kept)."""
    entry.runtime_data.async_update_config()


async def async_unload_entry(hass: HomeAssistant, entry: DarknessConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
