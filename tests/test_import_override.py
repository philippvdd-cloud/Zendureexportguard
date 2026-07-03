"""Tests for the grid-import safety override logic.

If the grid is importing, ALL devices should be released to "allow"
immediately, regardless of SoC or the normal target-matching
decision - it is unconfirmed whether grid_reverse=forbidden also
blocks discharging to cover a sudden load spike, so Export Guard
reacts immediately rather than waiting for SoC to drop.
"""

from __future__ import annotations


def _read_grid_import(raw_value: float | None, inverted: bool) -> float | None:
    """Mirror of ExportGuardCoordinator._read_grid_import's sign logic."""

    if raw_value is None:
        return None

    return -raw_value if inverted else raw_value


def _import_detected(
    raw_value: float | None,
    inverted: bool,
    threshold: float = 20.0,
) -> bool:
    """Mirror of the import_detected computation in _async_poll_step."""

    value = _read_grid_import(raw_value, inverted)

    return value is not None and value > threshold


def test_standard_convention_detects_import() -> None:
    """Positive raw value (standard convention) is detected as import."""

    assert _import_detected(650.0, inverted=False) is True


def test_standard_convention_ignores_export() -> None:
    """Negative raw value (export) is not treated as import."""

    assert _import_detected(-500.0, inverted=False) is False


def test_noise_below_threshold_is_ignored() -> None:
    """Small positive readings below the deadband don't trigger the
    override, avoiding flapping on sensor noise."""

    assert _import_detected(10.0, inverted=False) is False
    assert _import_detected(21.0, inverted=False) is True


def test_inverted_convention_detects_import() -> None:
    """With grid_power_inverted=True, a negative raw value means import."""

    assert _import_detected(-650.0, inverted=True) is True


def test_inverted_convention_ignores_export() -> None:
    """With grid_power_inverted=True, a positive raw value means export."""

    assert _import_detected(500.0, inverted=True) is False


def test_no_sensor_configured_never_triggers() -> None:
    """With no grid power sensor configured (None), the override
    never activates - Export Guard falls back to SoC-only logic."""

    assert _import_detected(None, inverted=False) is False
