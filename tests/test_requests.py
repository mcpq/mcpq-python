"""Characterisation tests: the exact requests the library sends for typical calls.

Each scenario runs against the fake plugin; the recorded requests (and the repr of the scenario's
return value) are compared with ``tests/snapshots/requests/<scenario>.json``. A refactor must keep
them identical; an intended change is recorded again with ``pytest --update-snapshots`` and shows
up as a reviewable diff of the snapshot file.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from mcpq import NBT, Block, Minecraft, Vec3
from mcpq._proto import minecraft_pb2 as pb

from .fake_server import FakeMinecraft

SNAPSHOTS = Path(__file__).parent / "snapshots" / "requests"

Scenario = Callable[[Minecraft, FakeMinecraft], Any]
SCENARIOS: dict[str, Scenario] = {}


def scenario(func: Scenario) -> Scenario:
    SCENARIOS[func.__name__] = func
    return func


# --- server and chat ------------------------------------------------------------------------


@scenario
def server_info(mc, fake):
    return [
        mc.getMinecraftVersion(),
        mc.getMinecraftVersionTuple(),
        mc.getPluginVersion(),
        mc.getServerVersion(),
    ]


@scenario
def post_to_chat(mc, fake):
    mc.postToChat("Hello", 1, Vec3(1, 2, 3), sep="-")
    mc.getPlayer("Steve").postToChat("only you")


@scenario
def run_commands(mc, fake):
    fake.command_output["list"] = "There are 1 of a max of 20 players online: Steve"
    mc.runCommand("gamerule doDaylightCycle false")
    return [mc.runCommandBlocking("list"), mc.nether.runCommandBlocking("list")]


@scenario
def titles(mc, fake):
    mc.showTitle("Hi", mode="subtitle", color="red", bold=True, duration=3)
    mc.clearTitle()
    player = mc.getPlayer()
    player.showTitle('He said "hi"', mode="actionbar")
    player.clearTitle()


# --- worlds and blocks ----------------------------------------------------------------------


@scenario
def worlds(mc, fake):
    return [
        [w.name for w in mc.worlds],
        mc.overworld.key,
        mc.nether.name,
        mc.end.key,
        mc.getWorldByKey("the_nether").name,
        mc.getWorldByName("world_the_end").key,
    ]


@scenario
def pvp(mc, fake):
    before = [mc.pvp, mc.overworld.pvp, mc.nether.pvp]
    mc.pvp = False
    mc.nether.pvp = True
    return before + [mc.pvp]


@scenario
def set_blocks(mc, fake):
    mc.setBlock("stone", Vec3(1, 2, 3))
    mc.setBlock(Block("oak_stairs").withData({"facing": "north"}), Vec3(1.7, 2.2, -3.5))
    mc.nether.setBlock("minecraft:stone", Vec3(0, 0, 0))
    mc.setBlockList("stone", [Vec3(0, 0, i) for i in range(3)])
    mc.setBlockCube("stone", Vec3(0, 0, 0), Vec3(1, 1, -1))


@scenario
def get_blocks(mc, fake):
    mc.setBlock(Block("oak_stairs").withData({"facing": "north"}), Vec3(1, 2, 3))
    return [
        mc.getBlock(Vec3(1, 2, 3)),
        mc.getBlockWithData(Vec3(1, 2, 3)),
        mc.getBlockList([Vec3(1, 2, 3), Vec3(0, 0, 0)]),
        mc.getHeight(1, 3),
        mc.getHighestPos(1.5, 3.5),
    ]


@scenario
def bed_and_signs(mc, fake):
    mc.setBed(Vec3(0, 64, 0), "north", "blue")
    mc.setSign(Vec3(1, 64, 0), "Hello\nWorld")
    mc.setSign(Vec3(2, 64, 0), ["a", {"text": "b", "color": "red"}], color="green", glowing=True)
    mc.setSign(Vec3(3, 64, 0), ["x"], direction="east", sign_block="oak_wall_sign")
    mc.setSign(Vec3(4, 64, 0), ["y"], direction=4, sign_block="spruce_hanging_sign")


@scenario
def copy_paste(mc, fake):
    mc.setBlock("stone", Vec3(0, 0, 0))
    mc.setBlock(Block("oak_stairs").withData({"facing": "east"}), Vec3(1, 0, 0))
    blocks = mc.copyBlockCube(Vec3(0, 0, 0), Vec3(1, 0, 1), withData=True)
    mc.pasteBlockCube(blocks, Vec3(10, 0, 0))
    mc.pasteBlockCube(blocks, Vec3(20, 0, 0), rotation="north", flip_y=True)
    return blocks


@scenario
def block_nbt(mc, fake):
    fake.command_output["data get block 1 2 3"] = (
        'Furnace at 1, 2, 3 has the following block data: {BurnTime: 0s, id: "minecraft:furnace"}'
    )
    return [mc.getNbt(Vec3(1, 2, 3)), mc.getNbt(Vec3(5, 5, 5))]


# --- entities -------------------------------------------------------------------------------


@scenario
def spawn_and_query_entities(mc, fake):
    pig = mc.spawnEntity("pig", Vec3(0.5, 64, 0.5))
    sheep = mc.nether.spawnEntity("sheep", Vec3(1, 2, 3))
    mc.spawnItems("diamond_sword", Vec3(0, 64, 0), 2)
    mc.spawnItems(Block("oak_stairs").withData({"waterlogged": True}), Vec3(0, 64, 0))
    return [
        pig,
        sheep,
        pig.pos,
        sheep.world.name,
        mc.getEntities(),
        mc.getEntities("sheep"),
        mc.nether.getEntities("sheep"),
        mc.getEntitiesAround(Vec3(0, 64, 0), 5),
        mc.getEntityById(pig.id) is pig,
    ]


@scenario
def change_entities(mc, fake):
    pig = mc.spawnEntity("pig", Vec3(0, 64, 0))
    pig.pos = Vec3(1, 65, 1)
    pig.facing = Vec3(1, 0, 0)
    pig.teleport(pos=Vec3(2, 66, 2), world=mc.nether)
    pig.giveEffect("speed", 10, 2, particles=False)
    pig.replaceHelmet("iron_helmet", color="red")
    pig.replaceItem("weapon.mainhand", "diamond_sword", 2)
    pig.kill()
    pig.remove()
    mc.removeEntities()
    mc.nether.removeEntities("zombie")


@scenario
def entity_nbt(mc, fake):
    pig = mc.spawnEntity("pig", Vec3(0, 64, 0))
    fake.command_output[f"data get entity {pig.id}"] = (
        f'{pig.id} has the following entity data: {{Health: 10.0f, id: "minecraft:pig"}}'
    )
    return pig.getNbt()


# --- players --------------------------------------------------------------------------------


@scenario
def players(mc, fake):
    steve = mc.getPlayer()
    return [
        steve,
        steve.name,
        steve.pos,
        steve.facing,
        steve.world.name,
        mc.getPlayerList(),
        mc.getPlayer("Steve") is steve,
        mc.getOfflinePlayer("Alex").name,
    ]


@scenario
def change_players(mc, fake):
    steve = mc.getPlayer()
    steve.pos = Vec3(10, 70, 10)
    steve.world = mc.end
    steve.gamemode("creative")
    steve.adventure()
    steve.survival()
    steve.spectator()
    steve.giveItems("diamond_sword", 3)
    steve.giveItems(Block("oak_stairs").withData({"waterlogged": True}))
    steve.giveEffect("night_vision")
    steve.op()
    steve.deop()
    steve.kick()
    steve.ban()
    steve.pardon()


# --- events ---------------------------------------------------------------------------------


@scenario
def events(mc, fake):
    player = pb.Player(name="Steve")
    fake.push_event(
        pb.Event(
            type=pb.EVENT_CHAT_MESSAGE,
            playerMsg=pb.Event.PlayerAndMessage(trigger=player, message="hello"),
        )
    )
    chat = mc.events.chat.get(timeout=5)
    fake.push_event(
        pb.Event(
            type=pb.EVENT_BLOCK_HIT,
            blockHit=pb.Event.BlockHit(
                trigger=player,
                right_hand=True,
                item_type="stone",
                pos=pb.Vec3(x=1, y=2, z=3),
                face="up",
            ),
        )
    )
    hit = mc.events.block_hit.get(timeout=5)
    return [chat, hit]


# --- materials and entity types -------------------------------------------------------------


@scenario
def filters(mc, fake):
    return [
        mc.blocks.get(),
        mc.materials.get(),
        mc.materials.block().solid().get(),
        mc.spawnables.get(),
        mc.entity_types.get(),
        NBT({"a": 1}),
    ]


# --- the test -------------------------------------------------------------------------------


def _jsonable(value: Any) -> Any:
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if (
        value is None
        or isinstance(value, (bool, int, float, str))
        and type(value)
        in (
            bool,
            int,
            float,
            str,
        )
    ):
        return value
    return repr(value)


@pytest.fixture(autouse=True)
def _no_cache_expiry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cached entity/player data must not expire in a scenario, or requests depend on timing."""
    monkeypatch.setattr("mcpq.entity.CACHE_ENTITY_TIME", 3600)
    monkeypatch.setattr("mcpq.player.CACHE_PLAYER_TIME", 3600)


@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_requests(name: str, fake_mc: Minecraft, fake: FakeMinecraft, request) -> None:
    result = SCENARIOS[name](fake_mc, fake)
    recorded = {
        "requests": [[method, req] for method, req in fake.log],
        "result": _jsonable(result),
    }
    text = json.dumps(recorded, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    path = SNAPSHOTS / f"{name}.json"
    if request.config.getoption("--update-snapshots"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return
    assert path.exists(), f"no snapshot {path}; record it with --update-snapshots and review it"
    assert text == path.read_text(), f"requests of scenario {name!r} changed"
