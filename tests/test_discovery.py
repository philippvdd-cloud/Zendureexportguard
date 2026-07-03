"""Tests for Zendure Export Guard device discovery."""

from __future__ import annotations

from custom_components.zendure_export_guard.discovery import (
    extract_device_prefixes,
)


def test_discovers_devices_with_all_required_entities() -> None:
    """A device only qualifies if grid_reverse, electric_level, and
    solar_input_power are all present."""

    select_ids = [
        "select.solarflow_800_pro_grid_reverse",
        "select.solarflow_800_pro_ac_mode",
        "select.other_thing",
    ]
    sensor_ids = [
        "sensor.solarflow_800_pro_electric_level",
        "sensor.solarflow_800_pro_solar_input_power",
    ]

    result = extract_device_prefixes(select_ids, sensor_ids)

    assert result == ["solarflow_800_pro"]


def test_incomplete_device_is_excluded() -> None:
    """A device missing solar_input_power is not returned, even
    though its grid_reverse select exists."""

    select_ids = ["select.hyper_2000_garage_grid_reverse"]
    sensor_ids = ["sensor.hyper_2000_garage_electric_level"]

    assert extract_device_prefixes(select_ids, sensor_ids) == []


def test_multiple_devices_discovered_and_sorted() -> None:
    """Multiple qualifying devices are all found, sorted for stable
    ordering."""

    select_ids = [
        "select.hyper_2000_gro_grid_reverse",
        "select.solarflow_800_pro_grid_reverse",
        "select.hyper_2000_garage_grid_reverse",
    ]
    sensor_ids = [
        "sensor.hyper_2000_gro_electric_level",
        "sensor.hyper_2000_gro_solar_input_power",
        "sensor.solarflow_800_pro_electric_level",
        "sensor.solarflow_800_pro_solar_input_power",
        "sensor.hyper_2000_garage_electric_level",
        "sensor.hyper_2000_garage_solar_input_power",
    ]

    result = extract_device_prefixes(select_ids, sensor_ids)

    assert result == [
        "hyper_2000_garage",
        "hyper_2000_gro",
        "solarflow_800_pro",
    ]


def test_empty_input_returns_empty_list() -> None:
    """No entities means no discovered devices."""

    assert extract_device_prefixes([], []) == []


def test_ignores_non_grid_reverse_selects() -> None:
    """Only grid_reverse selects are considered - other selects
    (e.g. ac_mode) never produce false-positive prefixes."""

    select_ids = ["select.some_device_ac_mode"]
    sensor_ids = [
        "sensor.some_device_electric_level",
        "sensor.some_device_solar_input_power",
    ]

    assert extract_device_prefixes(select_ids, sensor_ids) == []
