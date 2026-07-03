"""Periodic polling loop for Zendure Export Guard."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_interval

from .apply import async_apply_grid_reverse, read_device_reading
from .const import (
    DEFAULT_IMPORT_THRESHOLD_WATTS,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_SMOOTHING_WINDOW,
    DEFAULT_SOC_FULL_THRESHOLD,
    DEFAULT_TARGET_WATTS,
)
from .logic import ProductionSmoother, choose_forbidden_devices

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


class ExportGuardCoordinator:
    """Owns the polling loop and current decision state.

    ``enabled`` is controlled by the companion switch entity
    (switch.py) - when off, the loop still runs (so sensors/state stay
    current for the UI) but never writes grid_reverse to any device.
    """

    def __init__(
        self,
        hass: "HomeAssistant",
        entity_prefixes: list[str],
        target_watts: float = DEFAULT_TARGET_WATTS,
        soc_full_threshold: float = DEFAULT_SOC_FULL_THRESHOLD,
        grid_power_entity: str | None = None,
        grid_power_inverted: bool = False,
        import_threshold_watts: float = DEFAULT_IMPORT_THRESHOLD_WATTS,
    ) -> None:
        """Initialize the coordinator (does not yet start polling)."""

        self.hass = hass
        self.entity_prefixes = entity_prefixes
        self.target_watts = target_watts
        self.soc_full_threshold = soc_full_threshold
        self.grid_power_entity = grid_power_entity
        self.grid_power_inverted = grid_power_inverted
        self.import_threshold_watts = import_threshold_watts

        self.enabled = True
        self.last_forbidden: set[str] = set()
        self.last_full_devices: set[str] = set()
        self.last_import_override = False

        self._smoothers: dict[str, ProductionSmoother] = {
            prefix: ProductionSmoother(window_size=DEFAULT_SMOOTHING_WINDOW)
            for prefix in entity_prefixes
        }

        self._unsub_timer: "Callable[[], None] | None" = None

    def async_start(self) -> None:
        """Start the polling loop."""

        self._unsub_timer = async_track_time_interval(
            self.hass,
            self._async_tick,
            DEFAULT_POLL_INTERVAL,
        )

    def async_stop(self) -> None:
        """Stop the polling loop."""

        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None

    @callback
    def _async_tick(self, _now: object) -> None:
        """Timer callback - schedule the async poll step."""

        self.hass.async_create_task(
            self._async_poll_step(),
            name="zendure_export_guard_poll",
        )

    def _read_grid_import(self) -> float | None:
        """Read the configured grid power sensor as a signed import value.

        Returns None if no sensor is configured or it's unavailable.
        Positive means import, following the ``grid_power_inverted``
        setting to match whichever sign convention the configured
        sensor actually uses.
        """

        if self.grid_power_entity is None:
            return None

        state = self.hass.states.get(self.grid_power_entity)

        if state is None or state.state in ("unknown", "unavailable"):
            return None

        try:
            value = float(state.state)
        except ValueError:
            return None

        return -value if self.grid_power_inverted else value

    async def _async_poll_step(self) -> None:
        """Read all devices, smooth, decide, and apply (if enabled)."""

        candidates: list[tuple[str, float, float]] = []

        for prefix in self.entity_prefixes:
            reading = read_device_reading(self.hass, prefix)

            if reading is None:
                continue

            soc, raw_solar_power = reading
            smoothed = self._smoothers[prefix].add(raw_solar_power)

            candidates.append((prefix, soc, smoothed))

        self.last_full_devices = {
            prefix
            for prefix, soc, _ in candidates
            if soc >= self.soc_full_threshold
        }

        # Safety override: if the grid is currently importing, release
        # ALL devices back to "allow" immediately, regardless of SoC
        # or the normal target-matching decision. It is not confirmed
        # whether grid_reverse=forbidden also blocks a device from
        # discharging to cover a sudden load spike - reacting
        # immediately here is safer than waiting for SoC to (maybe)
        # drop on its own.
        grid_import = self._read_grid_import()
        import_detected = (
            grid_import is not None
            and grid_import > self.import_threshold_watts
        )

        self.last_import_override = import_detected

        if import_detected:
            forbidden: set[str] = set()
        else:
            forbidden = choose_forbidden_devices(
                candidates,
                self.target_watts,
                self.soc_full_threshold,
            )

        self.last_forbidden = forbidden

        if not self.enabled:
            _LOGGER.debug(
                "Zendure Export Guard: disabled, not applying decision "
                "(would forbid: %s, import_override=%s)",
                forbidden,
                import_detected,
            )
            return

        if import_detected:
            _LOGGER.info(
                "Zendure Export Guard: grid import detected (%.0fW) - "
                "releasing all devices to 'allow'",
                grid_import,
            )
            for prefix in self.entity_prefixes:
                await async_apply_grid_reverse(
                    self.hass, prefix, forbid=False
                )
            return

        for prefix, soc, _ in candidates:
            if soc < self.soc_full_threshold:
                # Not full - always ensure export stays allowed.
                await async_apply_grid_reverse(
                    self.hass, prefix, forbid=False
                )
                continue

            await async_apply_grid_reverse(
                self.hass, prefix, forbid=prefix in forbidden
            )
