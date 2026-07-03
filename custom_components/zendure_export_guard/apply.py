"""Reads Zendure device states and applies grid_reverse decisions.

This is the only place that touches Home Assistant services/states
directly - logic.py stays pure and hass-independent.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

_GRID_REVERSE_SUFFIX = "_grid_reverse"
_ELECTRIC_LEVEL_SUFFIX = "_electric_level"
_SOLAR_INPUT_POWER_SUFFIX = "_solar_input_power"

# Keywords used to find the "allow"/"forbidden" options among a
# grid_reverse select entity's own `options` attribute, rather than
# hardcoding an exact string - raw option values from the Zendure HA
# integration are English ("allow"/"forbidden"), but this also
# matches German display labels defensively.
_ALLOW_HINTS = ("allow", "erlaubt")
_FORBID_HINTS = ("forbidden", "verboten", "forbid")


def resolve_grid_reverse_option(
    options: list[str],
    forbid: bool,
) -> str | None:
    """Find the matching grid_reverse option from a select's options.

    Pure logic, decoupled from ``hass``. Never matches "disabled" -
    only actively toggles between allow/forbidden.
    """

    hints = _FORBID_HINTS if forbid else _ALLOW_HINTS

    for option in options:
        lowered = option.lower()

        if any(hint in lowered for hint in hints):
            return option

    return None


def _read_float_state(hass: "HomeAssistant", entity_id: str) -> float | None:
    """Safely read a sensor's numeric state, or None if unavailable."""

    state = hass.states.get(entity_id)

    if state is None or state.state in ("unknown", "unavailable"):
        return None

    try:
        return float(state.state)
    except ValueError:
        return None


def read_device_reading(
    hass: "HomeAssistant",
    entity_prefix: str,
) -> tuple[float, float] | None:
    """Read (soc, solar_power) for one device, or None if unavailable."""

    soc = _read_float_state(
        hass, f"sensor.{entity_prefix}{_ELECTRIC_LEVEL_SUFFIX}"
    )
    solar_power = _read_float_state(
        hass, f"sensor.{entity_prefix}{_SOLAR_INPUT_POWER_SUFFIX}"
    )

    if soc is None or solar_power is None:
        return None

    return soc, solar_power


async def async_apply_grid_reverse(
    hass: "HomeAssistant",
    entity_prefix: str,
    forbid: bool,
) -> None:
    """Set one device's grid_reverse select, if it actually needs changing."""

    entity_id = f"select.{entity_prefix}{_GRID_REVERSE_SUFFIX}"
    entity = hass.states.get(entity_id)

    if entity is None:
        return

    options = list(entity.attributes.get("options", []))
    target_option = resolve_grid_reverse_option(options, forbid=forbid)

    if target_option is None:
        _LOGGER.warning(
            "Zendure Export Guard: could not find a grid_reverse "
            "option for '%s' on '%s' among %s",
            "forbidden" if forbid else "allow",
            entity_prefix,
            options,
        )
        return

    if entity.state == target_option:
        return

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": entity_id, "option": target_option},
        blocking=True,
    )

    _LOGGER.info(
        "Zendure Export Guard: set '%s' grid_reverse to '%s'",
        entity_prefix,
        target_option,
    )
