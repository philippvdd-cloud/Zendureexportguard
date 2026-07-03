"""Tests for Zendure Export Guard's core decision logic."""

from __future__ import annotations

from custom_components.zendure_export_guard.logic import (
    ProductionSmoother,
    choose_forbidden_devices,
)


# -- ProductionSmoother -------------------------------------------------


def test_smoother_averages_over_window() -> None:
    """The smoothed value is the mean of the samples in the window."""

    smoother = ProductionSmoother(window_size=5)

    for value in (800.0, 750.0, 900.0, 820.0, 780.0):
        smoother.add(value)

    assert smoother.value == 810.0


def test_smoother_drops_oldest_sample_once_full() -> None:
    """Once the window is full, the oldest sample is dropped."""

    smoother = ProductionSmoother(window_size=3)

    for value in (100.0, 100.0, 100.0, 400.0):
        smoother.add(value)

    # Window now holds (100, 100, 400) - the first 100 was dropped.
    assert smoother.value == 200.0


def test_smoother_empty_is_zero() -> None:
    """With no samples yet, the smoothed value is 0.0."""

    assert ProductionSmoother(window_size=5).value == 0.0


def test_smoother_reset_clears_samples() -> None:
    """reset() clears all history."""

    smoother = ProductionSmoother(window_size=3)
    smoother.add(500.0)
    smoother.reset()

    assert smoother.value == 0.0


def test_smoother_follows_decline_gradually() -> None:
    """A sharp drop is followed gradually, not instantly - this is
    what makes the evening release gradual rather than abrupt."""

    smoother = ProductionSmoother(window_size=3)
    smoother.add(900.0)
    smoother.add(900.0)
    smoother.add(900.0)

    after_drop = smoother.add(0.0)

    # Not 0 immediately - averaged with the still-present history.
    assert after_drop == 600.0
    assert after_drop > 0.0


# -- choose_forbidden_devices --------------------------------------------


def test_no_full_devices_forbids_nothing() -> None:
    """If nothing is full, grid_reverse is never touched."""

    candidates = [("a", 50.0, 300.0), ("b", 60.0, 500.0)]

    assert choose_forbidden_devices(candidates, 800.0, 99.0) == set()


def test_overshooting_single_device_is_forbidden() -> None:
    """A single full device producing far more than the target is
    forbidden rather than left to overshoot freely."""

    candidates = [("a", 100.0, 2000.0)]

    assert choose_forbidden_devices(candidates, 800.0, 99.0) == {"a"}


def test_close_single_device_stays_allowed() -> None:
    """A single full device close to the target is left allowed."""

    candidates = [("a", 100.0, 750.0)]

    assert choose_forbidden_devices(candidates, 800.0, 99.0) == set()


def test_picks_exact_combination_matching_target() -> None:
    """Two devices summing exactly to the target are kept allowed,
    the third (would overshoot alone) is forbidden."""

    candidates = [
        ("solarflow_800_pro", 100.0, 300.0),
        ("hyper_2000_garage", 100.0, 500.0),
        ("hyper_2000_gro", 100.0, 900.0),
    ]

    forbidden = choose_forbidden_devices(candidates, 800.0, 99.0)

    assert forbidden == {"hyper_2000_gro"}


def test_only_full_devices_participate() -> None:
    """A non-full device is never forbidden, regardless of its
    production value."""

    candidates = [
        ("full_device", 100.0, 2000.0),
        ("not_full_device", 50.0, 2000.0),
    ]

    forbidden = choose_forbidden_devices(candidates, 800.0, 99.0)

    assert "not_full_device" not in forbidden


def test_low_production_below_target_forbids_nobody() -> None:
    """Once combined production is comfortably below the target,
    nobody is forbidden - this is the mechanism behind the evening
    release, no separate rule needed."""

    candidates = [
        ("a", 100.0, 50.0),
        ("b", 100.0, 30.0),
        ("c", 100.0, 20.0),
    ]

    assert choose_forbidden_devices(candidates, 800.0, 99.0) == set()


def test_custom_soc_threshold_changes_participation() -> None:
    """A looser SoC threshold brings more devices into consideration."""

    candidates = [("a", 95.0, 1000.0), ("b", 99.5, 1000.0)]

    # Default-ish strict threshold: only "b" is full.
    assert choose_forbidden_devices(candidates, 0.0, 99.0) == {"b"}

    # Looser threshold: both count as full.
    assert choose_forbidden_devices(candidates, 0.0, 90.0) == {"a", "b"}


def test_evening_decline_integration() -> None:
    """Full pipeline: smoothed production declining through the
    evening naturally transitions from forbidding devices to
    forbidding nobody, without any special-cased evening logic."""

    smoothers = {
        "a": ProductionSmoother(window_size=3),
        "b": ProductionSmoother(window_size=3),
    }
    raw_traces = {
        "a": [900.0, 850.0, 400.0, 100.0, 0.0],
        "b": [900.0, 850.0, 400.0, 100.0, 0.0],
    }

    results = []

    for step in range(5):
        candidates = [
            (prefix, 100.0, smoothers[prefix].add(raw_traces[prefix][step]))
            for prefix in ("a", "b")
        ]
        results.append(choose_forbidden_devices(candidates, 800.0, 99.0))

    # Early on (high combined production), someone gets forbidden.
    assert any(results[i] for i in range(2))
    # By the end (low combined production), nobody is forbidden.
    assert results[-1] == set()
