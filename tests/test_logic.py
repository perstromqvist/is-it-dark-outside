"""Tests for the pure darkness logic."""

import pytest

from custom_components.is_it_dark_outside.logic import compute_margin, schmitt


def margin(elevation, cloud=0.0, base=1.0, weight=0.07, offset=0.0):
    return compute_margin(elevation, cloud, base=base, cloud_weight=weight, offset=offset)


def test_clear_sky_margin():
    assert margin(5.0) == pytest.approx(4.0)


def test_cloud_cover_raises_threshold():
    # 100 % cloud: threshold 1 + 7 = 8 degrees
    assert margin(5.0, cloud=100) == pytest.approx(-3.0)


def test_offset_moves_threshold():
    assert margin(5.0, offset=2.0) == pytest.approx(2.0)  # comfort
    assert margin(5.0, offset=-2.0) == pytest.approx(6.0)  # eco


def test_light_becomes_dark_only_below_minus_hysteresis():
    assert schmitt(False, -1.4, 1.5) is False
    assert schmitt(False, -1.6, 1.5) is True


def test_dark_becomes_light_only_above_plus_hysteresis():
    assert schmitt(True, 1.4, 1.5) is True
    assert schmitt(True, 1.6, 1.5) is False


def test_dead_band_keeps_state():
    for m in (-1.5, 0.0, 1.5):
        assert schmitt(True, m, 1.5) is True
        assert schmitt(False, m, 1.5) is False
