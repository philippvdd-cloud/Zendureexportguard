"""Tests for the grid_reverse option resolution logic."""

from __future__ import annotations

from custom_components.zendure_export_guard.apply import (
    resolve_grid_reverse_option,
)


def test_resolves_from_real_raw_options() -> None:
    """Regression test using the exact option set from Zendure-HA's
    own source (entity.py: {0: "disabled", 1: "allow", 2: "forbidden"})."""

    options = ["disabled", "allow", "forbidden"]

    assert resolve_grid_reverse_option(options, forbid=True) == "forbidden"
    assert resolve_grid_reverse_option(options, forbid=False) == "allow"


def test_resolves_german_labels() -> None:
    """Also resolves against translated display labels."""

    options = ["Deaktiviert", "Erlaubt", "Verboten"]

    assert resolve_grid_reverse_option(options, forbid=True) == "Verboten"
    assert resolve_grid_reverse_option(options, forbid=False) == "Erlaubt"


def test_disabled_never_matched() -> None:
    """Export Guard only toggles allow/forbidden, never "disabled"."""

    assert resolve_grid_reverse_option(["disabled"], forbid=True) is None
    assert resolve_grid_reverse_option(["disabled"], forbid=False) is None


def test_unknown_wording_returns_none() -> None:
    """Unrecognized wording fails safe rather than guessing."""

    assert resolve_grid_reverse_option(["Mode A", "Mode B"], True) is None
