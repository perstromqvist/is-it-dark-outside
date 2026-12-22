"""Pure darkness logic, free of Home Assistant dependencies.

The model: the sun's elevation (which already encodes latitude, season and
whether the sun is rising or setting) is compared with a threshold that moves
up when it is cloudy. A positive margin means "light", a negative one "dark".
A Schmitt trigger (hysteresis) turns the margin into a stable on/off state.
"""

from __future__ import annotations


def compute_margin(
    elevation: float,
    cloud_coverage: float,
    *,
    base: float,
    cloud_weight: float,
    offset: float,
) -> float:
    """Return sun elevation minus the effective "dark" threshold, in degrees.

    threshold = base + cloud_coverage * cloud_weight + offset
    """
    return elevation - (base + cloud_coverage * cloud_weight + offset)


def schmitt(is_dark: bool, margin: float, hysteresis: float) -> bool:
    """Return the desired darkness state given the current state.

    When already dark, it only becomes light once the margin exceeds
    +hysteresis. When light, it only becomes dark once the margin drops below
    -hysteresis.
    """
    if is_dark:
        return margin <= hysteresis
    return margin < -hysteresis
