"""Constants for the Zendure Export Guard integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "zendure_export_guard"
NAME: Final = "Zendure Export Guard"
MANUFACTURER: Final = "Zendure"
VERSION: Final = "0.1.0"

# How often the guard polls SoC/solar production and re-evaluates its
# grid_reverse decision.
DEFAULT_POLL_INTERVAL: Final = timedelta(seconds=30)

# Number of poll cycles averaged per device before deciding - smooths
# cloud flicker and makes the evening decline followed gradually
# rather than reacted to instantly (30s * 10 = 5 minutes).
DEFAULT_SMOOTHING_WINDOW: Final = 10

DEFAULT_TARGET_WATTS: Final = 800.0
DEFAULT_SOC_FULL_THRESHOLD: Final = 99.0

CONF_TARGET_WATTS: Final = "target_watts"
CONF_SOC_FULL_THRESHOLD: Final = "soc_full_threshold"

# Optional safety net: a grid power sensor (e.g. an EcoTracker) that,
# once it shows import above a small deadband, immediately releases
# ALL devices back to "allow" - overriding the normal target-matching
# decision. Addresses an unverified but real risk: it's unconfirmed
# whether grid_reverse=forbidden also blocks a device from
# discharging to cover a sudden load spike, so this reacts fast
# rather than waiting for SoC to (maybe) drop.
CONF_GRID_POWER_ENTITY: Final = "grid_power_entity"
CONF_GRID_POWER_INVERTED: Final = "grid_power_inverted"
DEFAULT_IMPORT_THRESHOLD_WATTS: Final = 20.0
