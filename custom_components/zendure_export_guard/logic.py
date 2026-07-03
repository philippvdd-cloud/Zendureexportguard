"""Core decision logic for Zendure Export Guard.

Two pieces:

1. A small moving-average smoother per device, so brief cloud flicker
   doesn't cause rapid grid_reverse flapping, and so the evening PV
   decline is followed gradually rather than reacted to instantly.

2. The combination-selection algorithm: among currently-full devices,
   choose which combination's combined (smoothed) solar production is
   closest to the configured target - that combination stays
   "allowed", the rest are set to "forbidden". As smoothed production
   falls below the target (e.g. towards evening), the best
   combination naturally becomes "leave everyone allowed" - no
   separate trend/evening-specific rule is needed, this falls out of
   the same distance-minimization logic.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field


@dataclass(slots=True)
class ProductionSmoother:
    """Tracks a smoothed (moving-average) solar production value.

    A separate instance is kept per device by the coordinator.
    """

    window_size: int = 10
    _samples: deque[float] = field(default_factory=deque, repr=False)

    def add(self, value: float) -> float:
        """Add a new raw reading and return the updated smoothed value."""

        if self._samples.maxlen != self.window_size:
            self._samples = deque(self._samples, maxlen=self.window_size)

        self._samples.append(value)

        return self.value

    @property
    def value(self) -> float:
        """Return the current smoothed value (0.0 if no samples yet)."""

        if not self._samples:
            return 0.0

        return sum(self._samples) / len(self._samples)

    def reset(self) -> None:
        """Clear all samples."""

        self._samples.clear()


def choose_forbidden_devices(
    candidates: list[tuple[str, float, float]],
    target_watts: float,
    soc_full_threshold: float,
) -> set[str]:
    """Decide which full devices should have grid export forbidden.

    Pure logic, decoupled from ``hass``.

    ``candidates`` is a list of ``(entity_prefix, soc, solar_power)``
    tuples, where ``solar_power`` should already be the SMOOTHED
    value (see ProductionSmoother) to avoid reacting to noise.

    Devices below ``soc_full_threshold`` are never forbidden - Export
    Guard only acts on the full-battery bypass scenario, nothing
    else. Among the full devices, every combination of "kept allowed"
    devices is tried; whichever combination's combined solar
    production is closest to ``target_watts`` is left allowed, the
    rest are forbidden.
    """

    full_devices = [
        (prefix, solar_power)
        for prefix, soc, solar_power in candidates
        if soc >= soc_full_threshold
    ]

    if not full_devices:
        return set()

    device_count = len(full_devices)
    best_allowed: tuple[str, ...] = ()
    best_diff: float | None = None

    for mask in range(1 << device_count):
        subset = [
            full_devices[i]
            for i in range(device_count)
            if mask & (1 << i)
        ]
        total = sum(power for _, power in subset)
        diff = abs(total - target_watts)

        if best_diff is None or diff < best_diff:
            best_diff = diff
            best_allowed = tuple(prefix for prefix, _ in subset)

    allowed = set(best_allowed)

    return {prefix for prefix, _ in full_devices if prefix not in allowed}
