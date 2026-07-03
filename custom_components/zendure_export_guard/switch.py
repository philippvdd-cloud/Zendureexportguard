"""Switch platform for Zendure Export Guard.

A single switch entity is the primary way to activate/deactivate the
guard - simpler and more visible than digging into the integration's
options every time.
"""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN, MANUFACTURER, NAME, VERSION
from .coordinator import ExportGuardCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Export Guard switch."""

    coordinator: ExportGuardCoordinator = entry.runtime_data

    async_add_entities([ExportGuardSwitch(entry, coordinator)])


class ExportGuardSwitch(SwitchEntity, RestoreEntity):
    """Activates/deactivates Zendure Export Guard.

    While off, the coordinator keeps polling and computing its
    decision (so the diagnostic sensor stays meaningful) but never
    writes grid_reverse to any device.
    """

    _attr_has_entity_name = True
    _attr_translation_key = "export_guard_enabled"

    def __init__(
        self,
        entry: ConfigEntry,
        coordinator: ExportGuardCoordinator,
    ) -> None:
        """Initialize the switch."""

        self._coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_enabled"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer=MANUFACTURER,
            model="Export Guard",
            name=entry.title,
            sw_version=VERSION,
        )

    async def async_added_to_hass(self) -> None:
        """Restore the previous on/off state after a restart."""

        await super().async_added_to_hass()

        last_state = await self.async_get_last_state()

        if last_state is not None:
            self._coordinator.enabled = last_state.state == "on"

    @property
    def is_on(self) -> bool:
        """Return True if the guard is currently active."""

        return self._coordinator.enabled

    async def async_turn_on(self, **kwargs: object) -> None:
        """Activate the guard."""

        self._coordinator.enabled = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: object) -> None:
        """Deactivate the guard (devices are left as they currently are)."""

        self._coordinator.enabled = False
        self.async_write_ha_state()
