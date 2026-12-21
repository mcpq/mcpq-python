"""Tests for Player and player lookup against the fake plugin (which matches names like Bukkit:
exact, else case-insensitive prefix)."""

from __future__ import annotations

import pytest

from mcpq import Minecraft, PlayerNotFound, Vec3


def test_name_in_other_case(fake_mc: Minecraft) -> None:
    """B2: getOfflinePlayer("steve").pos raised AssertionError; the server answers "Steve"."""
    assert fake_mc.getOfflinePlayer("steve").pos == Vec3(0.5, 64.0, 0.5)
    assert fake_mc.getPlayer("steve").name == "Steve"


def test_prefix_of_a_name_is_not_that_player(fake_mc: Minecraft) -> None:
    """B2: the server matches name prefixes, so "St" was answered with Steve's data."""
    with pytest.raises(PlayerNotFound):
        fake_mc.getPlayer("St")
    with pytest.raises(PlayerNotFound):
        fake_mc.getPlayerList(["Steve", "St"])
    assert not fake_mc.getOfflinePlayer("St").online
