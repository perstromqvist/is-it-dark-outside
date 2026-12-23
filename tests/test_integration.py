"""Integration tests: entities, delays, hysteresis, levels, restore."""

from datetime import timedelta

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)

from custom_components.is_it_dark_outside.const import (
    CONF_LEVEL,
    CONF_WEATHER_ENTITY,
    DOMAIN,
)

SUN = "sun.sun"
WEATHER = "weather.home"


def set_sun(hass: HomeAssistant, elevation: float) -> None:
    hass.states.async_set(SUN, "above_horizon", {"elevation": elevation})


def set_cloud(hass: HomeAssistant, cloud: float) -> None:
    hass.states.async_set(WEATHER, "cloudy", {"cloud_coverage": cloud})


async def setup_entry(hass, *, elevation, cloud=0.0, level="balanced", options=None):
    set_sun(hass, elevation)
    set_cloud(hass, cloud)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Is It Dark Outside",
        data={CONF_WEATHER_ENTITY: WEATHER, CONF_LEVEL: level},
        options=options or {},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def eid(hass, platform, entry, key):
    entity_id = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
    assert entity_id is not None
    return entity_id


def dark(hass, entry):
    return hass.states.get(eid(hass, "binary_sensor", entry, "dark")).state


def margin(hass, entry):
    return float(hass.states.get(eid(hass, "sensor", entry, "margin")).state)


async def advance(hass, freezer, minutes):
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_starts_dark_at_night(hass):
    entry = await setup_entry(hass, elevation=-20)
    assert dark(hass, entry) == "on"
    assert margin(hass, entry) == -21.0


async def test_starts_light_by_day(hass):
    entry = await setup_entry(hass, elevation=20)
    assert dark(hass, entry) == "off"


async def test_delay_before_dark(hass, freezer):
    entry = await setup_entry(hass, elevation=20)
    set_sun(hass, -10)
    await hass.async_block_till_done()
    assert dark(hass, entry) == "off"
    await advance(hass, freezer, 4)
    assert dark(hass, entry) == "off"
    await advance(hass, freezer, 2)
    assert dark(hass, entry) == "on"


async def test_delay_cancelled_if_it_gets_light_again(hass, freezer):
    entry = await setup_entry(hass, elevation=20)
    set_sun(hass, -10)
    await hass.async_block_till_done()
    await advance(hass, freezer, 2)
    set_sun(hass, 20)
    await hass.async_block_till_done()
    await advance(hass, freezer, 10)
    assert dark(hass, entry) == "off"


async def test_hysteresis_and_off_delay(hass, freezer):
    entry = await setup_entry(hass, elevation=-10)
    assert dark(hass, entry) == "on"

    set_sun(hass, 1.0)  # margin 0: inside the dead band
    await hass.async_block_till_done()
    await advance(hass, freezer, 20)
    assert dark(hass, entry) == "on"

    set_sun(hass, 5.0)  # margin 4: clearly light, but the off delay is 10 min
    await hass.async_block_till_done()
    await advance(hass, freezer, 5)
    assert dark(hass, entry) == "on"
    await advance(hass, freezer, 6)
    assert dark(hass, entry) == "off"


async def test_cloud_cover_makes_it_dark(hass, freezer):
    entry = await setup_entry(hass, elevation=5.0, cloud=0)
    assert dark(hass, entry) == "off"
    assert margin(hass, entry) == 4.0

    set_cloud(hass, 100)
    await hass.async_block_till_done()
    assert margin(hass, entry) == -3.0
    await advance(hass, freezer, 6)
    assert dark(hass, entry) == "on"


async def test_level_select_shifts_margin(hass):
    entry = await setup_entry(hass, elevation=5.0)
    select_id = eid(hass, "select", entry, "level")
    assert hass.states.get(select_id).state == "balanced"
    assert margin(hass, entry) == 4.0

    for option, expected in (("comfort", 2.0), ("eco", 6.0), ("balanced", 4.0)):
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": select_id, "option": option},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert hass.states.get(select_id).state == option
        assert margin(hass, entry) == expected
    assert entry.options[CONF_LEVEL] == "balanced"


async def test_missing_cloud_coverage_uses_neutral_fallback(hass):
    hass.states.async_set(WEATHER, "cloudy", {})
    entry = await setup_entry_without_weather(hass, elevation=5.0)
    # fallback 50 % -> threshold 1 + 3.5 = 4.5 -> margin 0.5
    assert margin(hass, entry) == 0.5
    attrs = hass.states.get(eid(hass, "binary_sensor", entry, "dark")).attributes
    assert attrs["cloud_coverage_reported"] is False


async def setup_entry_without_weather(hass, *, elevation):
    set_sun(hass, elevation)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Is It Dark Outside",
        data={CONF_WEATHER_ENTITY: WEATHER, CONF_LEVEL: "balanced"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_restored_state_is_kept_inside_dead_band(hass):
    mock_restore_cache(hass, [State("binary_sensor.is_it_dark_outside", "on")])
    entry = await setup_entry(hass, elevation=1.0)  # margin 0
    assert dark(hass, entry) == "on"


async def test_without_restore_dead_band_starts_by_sign(hass):
    entry = await setup_entry(hass, elevation=1.0)  # margin 0 -> not dark
    assert dark(hass, entry) == "off"


async def test_config_flow_creates_entry(hass):
    set_cloud(hass, 40)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_WEATHER_ENTITY: WEATHER, CONF_LEVEL: "comfort"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_WEATHER_ENTITY: WEATHER, CONF_LEVEL: "comfort"}


async def test_config_flow_rejects_weather_without_cloud_coverage(hass):
    hass.states.async_set(WEATHER, "cloudy", {"temperature": 3})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_WEATHER_ENTITY: WEATHER, CONF_LEVEL: "balanced"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "no_cloud_coverage"}


async def test_config_flow_rejects_unavailable_weather(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_WEATHER_ENTITY: "weather.missing", CONF_LEVEL: "balanced"}
    )
    assert result["errors"] == {"base": "weather_unavailable"}


async def test_options_flow_applies_without_reload(hass):
    entry = await setup_entry(hass, elevation=5.0)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_WEATHER_ENTITY: WEATHER,
            CONF_LEVEL: "eco",
            "advanced": {
                "base_threshold": 2.0,
                "cloud_weight": 0.07,
                "hysteresis": 1.5,
                "delay_on": 0,
                "delay_off": 0,
            },
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert entry.options["base_threshold"] == 2.0
    assert entry.options[CONF_LEVEL] == "eco"
    # 5 - (2 + 0 + (-2)) = 5.0
    assert margin(hass, entry) == 5.0
    # delays are zero now, so darkness applies immediately
    set_sun(hass, -10)
    await hass.async_block_till_done()
    assert dark(hass, entry) == "on"


async def test_entity_ids_match_readme(hass):
    entry = await setup_entry(hass, elevation=5.0)
    assert eid(hass, "binary_sensor", entry, "dark") == "binary_sensor.is_it_dark_outside"
    assert eid(hass, "select", entry, "level") == "select.is_it_dark_outside_light_level"
    assert eid(hass, "sensor", entry, "margin") == "sensor.is_it_dark_outside_sun_margin"


async def test_diagnostics(hass):
    from custom_components.is_it_dark_outside.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = await setup_entry(hass, elevation=5.0, cloud=40)
    data = await async_get_config_entry_diagnostics(hass, entry)
    assert data["engine"]["level"] == "balanced"
    assert data["engine"]["cloud_coverage_used"] == 40.0
    assert data["engine"]["is_dark"] is False
    assert data["sun"]["elevation"] == 5.0
    assert data["weather"]["cloud_coverage"] == 40
