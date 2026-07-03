"""Config flow for Zendure Export Guard."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_GRID_POWER_ENTITY,
    CONF_GRID_POWER_INVERTED,
    CONF_SOC_FULL_THRESHOLD,
    CONF_TARGET_WATTS,
    DEFAULT_SOC_FULL_THRESHOLD,
    DEFAULT_TARGET_WATTS,
    DOMAIN,
)
from .discovery import discover_device_prefixes


class ExportGuardConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle setup - a discovery/confirm flow, no manual input needed."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> "ExportGuardOptionsFlow":
        """Return the options flow."""

        return ExportGuardOptionsFlow()

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Discover Zendure devices and let the user confirm setup."""

        device_prefixes = discover_device_prefixes(self.hass)

        if not device_prefixes:
            return self.async_abort(reason="no_devices_found")

        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(
                title="Zendure Export Guard",
                data={},
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({}),
            description_placeholders={
                "devices": ", ".join(device_prefixes),
                "count": str(len(device_prefixes)),
            },
        )


class ExportGuardOptionsFlow(config_entries.OptionsFlow):
    """Handle Export Guard options: target watts and SoC threshold.

    Note: this deliberately does NOT define __init__ / set
    self.config_entry manually. Recent Home Assistant versions
    provide `self.config_entry` on the base OptionsFlow class as a
    read-only property; assigning to it here would raise an error.
    """

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Let the user adjust the export target and SoC threshold."""

        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_target = self.config_entry.options.get(
            CONF_TARGET_WATTS, DEFAULT_TARGET_WATTS
        )
        current_threshold = self.config_entry.options.get(
            CONF_SOC_FULL_THRESHOLD, DEFAULT_SOC_FULL_THRESHOLD
        )
        current_grid_entity = self.config_entry.options.get(
            CONF_GRID_POWER_ENTITY
        )
        current_inverted = self.config_entry.options.get(
            CONF_GRID_POWER_INVERTED, False
        )

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_TARGET_WATTS,
                    default=current_target,
                ): vol.Coerce(float),
                vol.Optional(
                    CONF_SOC_FULL_THRESHOLD,
                    default=current_threshold,
                ): vol.Coerce(float),
                vol.Optional(
                    CONF_GRID_POWER_ENTITY,
                    description={"suggested_value": current_grid_entity},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor"),
                ),
                vol.Optional(
                    CONF_GRID_POWER_INVERTED,
                    default=current_inverted,
                ): bool,
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
        )
