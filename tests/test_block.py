"""Tests for Block (namespaced ids with optional component data)."""

from __future__ import annotations

import pytest

from mcpq import Block


@pytest.mark.parametrize(
    ("block", "name", "namespace"),
    [
        ("stone", "stone", "minecraft"),
        ("minecraft:stone", "stone", "minecraft"),
        ("mod:thing", "thing", "mod"),
        ("mod:thing[a=b]", "thing", "mod"),
        ('diamond_sword[enchantments={"minecraft:sharpness":5}]', "diamond_sword", "minecraft"),
    ],
)
def test_name_and_namespace(block: str, name: str, namespace: str) -> None:
    """B17: name kept the colon of modded ids; namespace searched the component data."""
    assert Block(block).name == name
    assert Block(block).namespace == namespace
