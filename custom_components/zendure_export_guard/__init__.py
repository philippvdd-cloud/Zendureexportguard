"""Zendure Export Guard.

A deliberately narrow integration: it does ONE thing - keep grid
export near a target level when Zendure batteries are full, by
toggling each device's grid_reverse ("Energy Export") select. All
charge/discharge distribution is left to Zendure's own Manager
(running in "smart"/P1-matching mode) - this integration does not
touch output_limit, input_limit, or ac_mode at all.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_GRID_POWER_ENTITY,
    CONF_GRID_POWER_INVERTED,
    CONF_SOC_FULL_THRESHOLD,
    CONF_TARGET_WATTS,
    DEFAULT_SOC_FULL_THRESHOLD,
    DEFAULT_TARGET_WATTS,
)
from .coordinator import ExportGuardCoordinator
from .discovery import discover_device_prefixes

PLATFORMS: tuple[Platform, ...] = (
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> bool:
    """Set up Export Guard from a config entry."""

    device_prefixes = discover_device_prefixes(hass)

    coordinator = ExportGuardCoordinator(
        hass=hass,
        entity_prefixes=device_prefixes,
        target_watts=entry.options.get(
            CONF_TARGET_WATTS, DEFAULT_TARGET_WATTS
        ),
        soc_full_threshold=entry.options.get(
            CONF_SOC_FULL_THRESHOLD, DEFAULT_SOC_FULL_THRESHOLD
        ),
        grid_power_entity=entry.options.get(CONF_GRID_POWER_ENTITY),
        grid_power_inverted=entry.options.get(
            CONF_GRID_POWER_INVERTED, False
        ),
    )

    coordinator.async_start()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    return True


async def _async_update_listener(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> None:
    """Reload the entry when its options change."""

    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> bool:
    """Unload Export Guard."""

    coordinator: ExportGuardCoordinator | None = entry.runtime_data

    if coordinator is not None:
        coordinator.async_stop()

    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
