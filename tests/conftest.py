"""Shared fixtures."""

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Allow the custom integration to load in every test."""
    yield


@pytest.fixture(autouse=True)
def sun_already_loaded(hass):
    """Pretend the `sun` dependency is loaded; tests inject sun.sun themselves."""
    hass.config.components.add("sun")
