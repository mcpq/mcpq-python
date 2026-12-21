"""Tests for Entity against the fake plugin."""

from __future__ import annotations

import pytest

from mcpq import EntityNotFound, Minecraft, PlayerNotFound


def test_world_of_unknown_entity(fake_mc: Minecraft) -> None:
    """B8: Entity.world raised TypeError when the entity's world was unknown (dead or unloaded)."""
    entity = fake_mc.getEntityById("00000000-0000-0000-0000-00000000dead")
    assert entity.world.name == "world"


def test_allow_unloaded_switch_is_read_at_call_time(fake_mc: Minecraft, monkeypatch) -> None:
    """B10: ALLOW_UNLOADED_ENTITY_OPS was baked into default arguments at import time."""
    entity = fake_mc.getEntityById("00000000-0000-0000-0000-00000000dead")
    monkeypatch.setattr("mcpq.entity.ALLOW_UNLOADED_ENTITY_OPS", False)
    with pytest.raises(EntityNotFound):
        entity.pos  # noqa: B018 (property access is the action)
    monkeypatch.setattr("mcpq.entity.ALLOW_UNLOADED_ENTITY_OPS", True)
    entity._update_ts = 0  # cache expired
    assert entity.pos is not None


def test_allow_offline_switch_is_read_at_call_time(fake_mc: Minecraft, monkeypatch) -> None:
    """B10: ALLOW_OFFLINE_PLAYER_OPS was baked into default arguments at import time."""
    player = fake_mc.getOfflinePlayer("Alex")
    monkeypatch.setattr("mcpq.player.ALLOW_OFFLINE_PLAYER_OPS", False)
    with pytest.raises(PlayerNotFound):
        player.pos  # noqa: B018 (property access is the action)
