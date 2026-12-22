"""Config flow for Is It Dark Outside."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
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
    DOMAIN,
    LEVELS,
    SECTION_ADVANCED,
)

TITLE = "Is It Dark Outside"


def _validate_weather(hass: HomeAssistant, entity_id: str) -> str | None:
    """Return an error key if the weather entity cannot be used."""
    state = hass.states.get(entity_id)
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return "weather_unavailable"
    if state.attributes.get("cloud_coverage") is None:
        return "no_cloud_coverage"
    return None


def _weather_selector() -> EntitySelector:
    return EntitySelector(EntitySelectorConfig(domain="weather"))


def _level_selector() -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=LEVELS,
            translation_key="level",
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _number(minimum: float, maximum: float, step: float, unit: str) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            mode=NumberSelectorMode.BOX,
            unit_of_measurement=unit,
        )
    )


class IsItDarkOutsideConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the weather entity and the level."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if error := _validate_weather(self.hass, user_input[CONF_WEATHER_ENTITY]):
                errors["base"] = error
            else:
                return self.async_create_entry(title=TITLE, data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_WEATHER_ENTITY): _weather_selector(),
                vol.Required(CONF_LEVEL, default=DEFAULT_LEVEL): _level_selector(),
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return IsItDarkOutsideOptionsFlow()


class IsItDarkOutsideOptionsFlow(OptionsFlow):
    """Change the weather entity, the level and the advanced tuning."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the options form."""
        conf = {**self.config_entry.data, **self.config_entry.options}
        errors: dict[str, str] = {}

        if user_input is not None:
            if error := _validate_weather(self.hass, user_input[CONF_WEATHER_ENTITY]):
                errors["base"] = error
            else:
                data = {k: v for k, v in user_input.items() if k != SECTION_ADVANCED}
                data.update(user_input[SECTION_ADVANCED])
                return self.async_create_entry(data=data)
            conf = {**conf, **user_input, **user_input.get(SECTION_ADVANCED, {})}

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_WEATHER_ENTITY, default=conf[CONF_WEATHER_ENTITY]
                ): _weather_selector(),
                vol.Required(
                    CONF_LEVEL, default=conf.get(CONF_LEVEL, DEFAULT_LEVEL)
                ): _level_selector(),
                vol.Required(SECTION_ADVANCED): section(
                    vol.Schema(
                        {
                            vol.Required(
                                CONF_BASE_THRESHOLD,
                                default=conf.get(CONF_BASE_THRESHOLD, DEFAULT_BASE_THRESHOLD),
                            ): _number(-10, 20, 0.1, "°"),
                            vol.Required(
                                CONF_CLOUD_WEIGHT,
                                default=conf.get(CONF_CLOUD_WEIGHT, DEFAULT_CLOUD_WEIGHT),
                            ): _number(0, 0.3, 0.005, "°/%"),
                            vol.Required(
                                CONF_HYSTERESIS,
                                default=conf.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS),
                            ): _number(0, 10, 0.1, "°"),
                            vol.Required(
                                CONF_DELAY_ON,
                                default=conf.get(CONF_DELAY_ON, DEFAULT_DELAY_ON),
                            ): _number(0, 120, 1, "min"),
                            vol.Required(
                                CONF_DELAY_OFF,
                                default=conf.get(CONF_DELAY_OFF, DEFAULT_DELAY_OFF),
                            ): _number(0, 120, 1, "min"),
                        }
                    ),
                    {"collapsed": True},
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
