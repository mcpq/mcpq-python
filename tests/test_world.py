"""Tests for World/Minecraft world functions against the fake plugin."""

from __future__ import annotations

import pytest

from mcpq import Minecraft, Vec3

from .fake_server import FakeMinecraft


@pytest.mark.parametrize(
    "call",
    [
        lambda mc, b: mc.setBlock(b, Vec3(1, 2, 3)),
        lambda mc, b: mc.setBlockList(b, [Vec3(1, 2, 3)]),
        lambda mc, b: mc.setBlockCube(b, Vec3(1, 2, 3), Vec3(1, 2, 3)),
        lambda mc, b: mc.nether.setBlock(b, Vec3(1, 2, 3)),
    ],
)
def test_block_data_in_plain_string(call, fake_mc: Minecraft, fake: FakeMinecraft) -> None:
    """B5: block data written in a plain string is sent as block data, not as part of the type."""
    call(fake_mc, "oak_stairs[facing=north]")
    method, request = fake.log[-1]
    assert method in ("setBlock", "setBlocks", "setBlockCube")
    assert request["info"] == {"blockType": "oak_stairs", "blockData": "[facing=north]"}


def test_plain_block_type_is_sent_unchanged(fake_mc: Minecraft, fake: FakeMinecraft) -> None:
    fake_mc.setBlock("minecraft:stone", Vec3(1, 2, 3))
    assert fake.log[-1][1]["info"] == {"blockType": "minecraft:stone"}


def test_wall_hanging_sign_uses_facing(fake_mc: Minecraft, fake: FakeMinecraft) -> None:
    """B16: wall hanging signs got rotation=… like standing signs, which the server rejects."""
    fake_mc.setSign(Vec3(1, 2, 3), "x", direction="east", sign_block="spruce_wall_hanging_sign")
    set_block = fake.requests("setBlock")[-1][1]
    assert set_block["info"] == {
        "blockType": "spruce_wall_hanging_sign",
        "blockData": '[facing="east"]',
    }


def test_pvp_of_named_world(fake_mc: Minecraft, fake: FakeMinecraft) -> None:
    """B3: World.pvp was always False, because named worlds are answered without WorldInfo."""
    fake.pvp.update({"world": True, "world_nether": False, "world_the_end": True})
    assert fake_mc.overworld.pvp is True
    assert fake_mc.nether.pvp is False
    fake_mc.nether.pvp = True
    assert fake_mc.nether.pvp is True
