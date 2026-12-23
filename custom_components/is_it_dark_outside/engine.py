"""The darkness engine: ties sun + weather state to a stable dark/light state."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)

from .const import (
    CONF_BASE_THRESHOLD,
    CONF_CLOUD_WEIGHT,
    CONF_DELAY_OFF,
    CONF_DELAY_ON,
    CONF_HYSTERESIS,
    CONF_LEVEL,
    CONF_WEATHER_ENTITY,
    DEFAULT_BASE_THRESHOLD,
    DEFAULT_CLOUD_WEIGHT,
    DEFAULT_DELAY_OFF,
    DEFAULT_DELAY_ON,
    DEFAULT_HYSTERESIS,
    DEFAULT_LEVEL,
    FALLBACK_CLOUD_COVERAGE,
    LEVEL_OFFSETS,
    RECALC_INTERVAL,
    SUN_ENTITY_ID,
)
from .logic import compute_margin, schmitt

_LOGGER = logging.getLogger(__name__)


def _as_float(value: Any) -> float | None:
    """Convert a value to float, or None if that is not possible."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class DarknessEngine:
    """Computes whether it is dark outside and notifies listeners."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialise the engine from a config entry."""
        self.hass = hass
        self._entry = entry
        self._listeners: list[CALLBACK_TYPE] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._cancel_timer: CALLBACK_TYPE | None = None
        self._pending: bool | None = None
        self._restored = False
        self._warned_cloud = False
        self._last_cloud: float | None = None

        self.is_dark = False
        self.margin: float | None = None
        self.cloud_coverage: float | None = None

        self._read_config()

    # ------------------------------------------------------------------ config
    def _read_config(self) -> None:
        conf = {**self._entry.data, **self._entry.options}
        self.weather_entity: str = conf[CONF_WEATHER_ENTITY]
        self.level: str = conf.get(CONF_LEVEL, DEFAULT_LEVEL)
        self._base = float(conf.get(CONF_BASE_THRESHOLD, DEFAULT_BASE_THRESHOLD))
        self._cloud_weight = float(conf.get(CONF_CLOUD_WEIGHT, DEFAULT_CLOUD_WEIGHT))
        self._hysteresis = float(conf.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS))
        self._delay_on = float(conf.get(CONF_DELAY_ON, DEFAULT_DELAY_ON)) * 60
        self._delay_off = float(conf.get(CONF_DELAY_OFF, DEFAULT_DELAY_OFF)) * 60

    @property
    def cloud_known(self) -> bool:
        """Return True once the weather entity has reported cloud coverage."""
        return self._last_cloud is not None

    def as_diagnostics(self) -> dict[str, Any]:
        """Return the engine's current numbers for the diagnostics download."""
        return {
            "is_dark": self.is_dark,
            "margin": self.margin,
            "level": self.level,
            "level_offset": LEVEL_OFFSETS.get(self.level, 0.0),
            "cloud_coverage_used": self.cloud_coverage,
            "cloud_coverage_reported": self.cloud_known,
            "pending_change": self._pending,
            "weather_entity": self.weather_entity,
            "base_threshold": self._base,
            "cloud_weight": self._cloud_weight,
            "hysteresis": self._hysteresis,
            "delay_on_minutes": self._delay_on / 60,
            "delay_off_minutes": self._delay_off / 60,
        }

    # --------------------------------------------------------------- listeners
    @callback
    def async_add_listener(self, update_callback: CALLBACK_TYPE) -> Callable[[], None]:
        """Register a callback that runs whenever the engine state changes."""
        self._listeners.append(update_callback)

        @callback
        def remove() -> None:
            self._listeners.remove(update_callback)

        return remove

    @callback
    def _notify(self) -> None:
        for update_callback in list(self._listeners):
            update_callback()

    # --------------------------------------------------------------- lifecycle
    @callback
    def restore(self, is_dark: bool) -> None:
        """Restore the last known state (called before async_start)."""
        self.is_dark = is_dark
        self._restored = True

    @callback
    def async_start(self) -> None:
        """Start tracking sun and weather."""
        self._subscribe()
        self._recompute(initial=not self._restored)

    @callback
    def async_stop(self) -> None:
        """Stop tracking and cancel timers."""
        self._cancel_pending()
        self._unsubscribe()

    @callback
    def async_update_config(self) -> None:
        """Apply changed options without losing the current state."""
        self._read_config()
        self._unsubscribe()
        self._subscribe()
        self._cancel_pending()
        self._recompute()
        self._notify()

    @callback
    def _subscribe(self) -> None:
        self._unsubs.append(
            async_track_state_change_event(
                self.hass, [SUN_ENTITY_ID, self.weather_entity], self._handle_state_change
            )
        )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._handle_interval, RECALC_INTERVAL)
        )

    @callback
    def _unsubscribe(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    # --------------------------------------------------------------- recompute
    @callback
    def _handle_state_change(self, _event: Event[EventStateChangedData]) -> None:
        self._recompute()

    @callback
    def _handle_interval(self, _now: datetime) -> None:
        self._recompute()

    def _read_cloud(self) -> float:
        state = self.hass.states.get(self.weather_entity)
        value = _as_float(state.attributes.get("cloud_coverage")) if state else None
        if value is not None:
            self._last_cloud = min(max(value, 0.0), 100.0)
        if self._last_cloud is None:
            if not self._warned_cloud:
                _LOGGER.warning(
                    "%s has not reported cloud_coverage; assuming %s%% until it does. "
                    "This integration needs a weather entity that exposes cloud_coverage",
                    self.weather_entity,
                    FALLBACK_CLOUD_COVERAGE,
                )
                self._warned_cloud = True
            return FALLBACK_CLOUD_COVERAGE
        return self._last_cloud

    @callback
    def _recompute(self, initial: bool = False) -> None:
        sun = self.hass.states.get(SUN_ENTITY_ID)
        elevation = _as_float(sun.attributes.get("elevation")) if sun else None
        if elevation is None:
            return  # sun not ready yet; keep the current state

        cloud = self._read_cloud()
        margin = compute_margin(
            elevation,
            cloud,
            base=self._base,
            cloud_weight=self._cloud_weight,
            offset=LEVEL_OFFSETS.get(self.level, 0.0),
        )
        self.margin = round(margin, 1)
        self.cloud_coverage = cloud

        if initial:
            # No history to protect: start on the right side without waiting.
            self._cancel_pending()
            self.is_dark = margin < 0
            self._notify()
            return

        desired = schmitt(self.is_dark, margin, self._hysteresis)
        if desired == self.is_dark:
            self._cancel_pending()
        elif self._pending != desired:
            self._cancel_pending()
            delay = self._delay_on if desired else self._delay_off
            if delay <= 0:
                self.is_dark = desired
            else:
                self._pending = desired
                self._cancel_timer = async_call_later(self.hass, delay, self._timer_fired)
        self._notify()

    @callback
    def _timer_fired(self, _now: datetime) -> None:
        target = self._pending
        self._cancel_timer = None
        self._pending = None
        if target is not None:
            self.is_dark = target
        self._notify()

    @callback
    def _cancel_pending(self) -> None:
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None
        self._pending = None
