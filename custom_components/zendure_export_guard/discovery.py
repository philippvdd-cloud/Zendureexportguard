"""Discovery of Zendure devices controllable by Export Guard.

Looks for the entities Export Guard actually needs: a grid_reverse
select (the only thing it writes to), plus electric_level and
solar_input_power sensors (what it reads). A device only qualifies if
all three are present - partial matches are skipped rather than
guessed at.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_GRID_REVERSE_SUFFIX = "_grid_reverse"
_ELECTRIC_LEVEL_SUFFIX = "_electric_level"
_SOLAR_INPUT_POWER_SUFFIX = "_solar_input_power"


def extract_device_prefixes(
    select_entity_ids: list[str],
    sensor_entity_ids: list[str],
) -> list[str]:
    """Derive qualifying Zendure device prefixes from entity id lists.

    Pure logic, decoupled from ``hass`` so it can be unit tested
    without Home Assistant installed.
    """

    select_ids = set(select_entity_ids)
    sensor_ids = set(sensor_entity_ids)

    prefixes: set[str] = set()

    for entity_id in select_ids:
        if not entity_id.startswith("select."):
            continue

        object_id = entity_id.split(".", 1)[1]

        if object_id.endswith(_GRID_REVERSE_SUFFIX):
            prefixes.add(object_id[: -len(_GRID_REVERSE_SUFFIX)])

    qualifying: list[str] = []

    for prefix in sorted(prefixes):
        electric_level = f"sensor.{prefix}{_ELECTRIC_LEVEL_SUFFIX}"
        solar_input_power = f"sensor.{prefix}{_SOLAR_INPUT_POWER_SUFFIX}"

        if electric_level in sensor_ids and solar_input_power in sensor_ids:
            qualifying.append(prefix)

    return qualifying


def discover_device_prefixes(hass: HomeAssistant) -> list[str]:
    """Find all qualifying Zendure device prefixes in Home Assistant."""

    return extract_device_prefixes(
        list(hass.states.async_entity_ids("select")),
        list(hass.states.async_entity_ids("sensor")),
    )
