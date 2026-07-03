"""Binary sensor platform for Zendure Export Guard."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, MANUFACTURER, VERSION
from .coordinator import ExportGuardCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Export Guard diagnostic binary sensor."""

    coordinator: ExportGuardCoordinator = entry.runtime_data

    async_add_entities([ExportGuardLimitingSensor(entry, coordinator)])


class ExportGuardLimitingSensor(BinarySensorEntity):
    """True while at least one device currently has export forbidden."""

    _attr_has_entity_name = True
    _attr_translation_key = "currently_limiting"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        entry: ConfigEntry,
        coordinator: ExportGuardCoordinator,
    ) -> None:
        """Initialize the sensor."""

        self._coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_currently_limiting"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer=MANUFACTURER,
            model="Export Guard",
            name=entry.title,
            sw_version=VERSION,
        )

    @property
    def is_on(self) -> bool:
        """Return True if any device is currently being throttled."""

        return bool(self._coordinator.last_forbidden)

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Expose the current decision detail for diagnostics."""

        return {
            "forbidden_devices": sorted(self._coordinator.last_forbidden),
            "full_devices": sorted(self._coordinator.last_full_devices),
            "target_watts": self._coordinator.target_watts,
            "grid_import_override_active": (
                self._coordinator.last_import_override
            ),
        }
