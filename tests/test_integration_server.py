"""Integration tests against a running server (see README, `nox -s smoke`).

- What is written can be read back: block data, signs, beds, copy/paste, items, equipment.
- Every block and entity type the server lists can be used.
- Errors of the server arrive as the documented exceptions.

Many functions are built from commands whose syntax and NBT layout change between Minecraft
versions; the helpers below therefore compare only what the library promises (texts, item ids,
enchantment levels), not an exact NBT layout.
"""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Iterator
from typing import Any

import pytest

from mcpq import (
    NBT,
    Block,
    BlockTypeNotFound,
    EntityNotFound,
    EntityNotSpawnable,
    EntityTypeNotFound,
    InvalidArgument,
    Minecraft,
    PlayerNotFound,
    Vec3,
    WorldNotFound,
)

from .online_players import fake_players_available, remove_fake_player, spawn_fake_player

# far from spawn and from the area of test_full_integration; tests use the inner part, the margin
# keeps leftovers of other tests (dropped items) away from them
AREA_ORIGIN = Vec3(4096, 150, 4096)
AREA_SIZE = 96
AREA_MARGIN = 16
# blocks that need a specific block below them to stay (game rule); all others get stone
SUPPORT = {"soul_fire": "soul_soil"}


# for the test area: no random ticks (leaf decay, fire), no item drops from blocks and entities
# (cleanup); name since 1.21.11 -> name before
GAMERULES = {
    "random_tick_speed": ("randomTickSpeed", "0"),
    "block_drops": ("doTileDrops", "false"),
    "entity_drops": ("doEntityDrops", "false"),
    "mob_drops": ("doMobLoot", "false"),
}


def set_gamerules(mc: Minecraft, values: dict[str, str]) -> dict[str, str]:
    """Set gamerules (given by their current names) and return their previous values."""
    renamed = mc.getMinecraftVersionTuple() < (1, 21, 11)
    previous = {}
    for name, value in values.items():
        rule = GAMERULES[name][0] if renamed else name
        previous[name] = mc.runCommandBlocking(f"gamerule {rule}").split()[-1]
        mc.runCommandBlocking(f"gamerule {rule} {value}")
    return previous


def sync(mc: Minecraft) -> None:
    """Wait until all earlier writes are applied (writes are queued for the next tick, reads are
    answered at once, see B1); a blocking command runs after them on the main thread."""
    mc.runCommandBlocking("list")


@pytest.fixture
def area(mc: Minecraft) -> Iterator[Vec3]:
    """The lowest corner of a force-loaded, empty test area; cleared afterwards."""
    inner = AREA_ORIGIN + Vec3(AREA_MARGIN, 0, AREA_MARGIN)
    full = AREA_SIZE + 2 * AREA_MARGIN
    low, high = AREA_ORIGIN, AREA_ORIGIN + Vec3(full - 1, 0, full - 1)
    mc.runCommandBlocking(f"forceload add {low.x} {low.z} {high.x} {high.z}")

    box = f"x={low.x},y={low.y - 1},z={low.z},dx={full},dy=10,dz={full}"

    def clear() -> None:
        mc.setBlockCube("air", low.down(1), high.up(8))
        sync(mc)
        mc.runCommandBlocking(f"kill @e[type=!player,{box}]")

    previous = set_gamerules(mc, {name: value for name, (_, value) in GAMERULES.items()})
    clear()
    yield inner
    clear()
    set_gamerules(mc, previous)
    mc.runCommandBlocking(f"forceload remove {low.x} {low.z} {high.x} {high.z}")


# --- version-tolerant views on NBT ------------------------------------------------------------


def text_of(message: Any) -> str:
    """Plain text of a sign line: a text component as JSON (up to 1.21.4: '"Hello"' or
    '{"text": ...}'), as SNBT in a string (newer: '{text:"Hello"}'), or already a compound."""
    if isinstance(message, str):
        try:
            message = json.loads(message)
        except json.JSONDecodeError:
            message = NBT.parse(message) if message.startswith("{") else message
    if isinstance(message, str):
        return message
    return str(message.get("text", ""))


def enchantments(item: Any) -> dict[str, int]:
    """Enchantments of an item stack in NBT, e.g. {"sharpness": 5}."""
    found = item.get("components", {}).get("minecraft:enchantments", {})
    found = found.get("levels", found)  # 1.20.5 to 1.21.4 nest the levels
    return {str(key).removeprefix("minecraft:"): int(level) for key, level in found.items()}


def item_id(item: Any) -> str:
    return str(item["id"]).removeprefix("minecraft:")


def equipped(entity_nbt: Any) -> dict[str, str]:
    """Item ids per equipment slot ("head", "mainhand", ...) of an entity."""
    if "equipment" in entity_nbt:  # 1.21.5 and newer
        return {slot: item_id(item) for slot, item in entity_nbt["equipment"].items()}
    slots: dict[str, str] = {}
    for slot, item in zip(
        ("feet", "legs", "chest", "head"), entity_nbt.get("ArmorItems", []), strict=False
    ):
        if "id" in item:
            slots[slot] = item_id(item)
    for slot, item in zip(("mainhand", "offhand"), entity_nbt.get("HandItems", []), strict=False):
        if "id" in item:
            slots[slot] = item_id(item)
    return slots


# --- written values can be read back ----------------------------------------------------------


@pytest.mark.integration_test
def test_block_data_round_trip(mc: Minecraft, area: Vec3) -> None:
    mc.setBlock(Block("oak_stairs").withData({"facing": "north", "half": "top"}), area)
    mc.setBlock("oak_stairs[facing=east,half=bottom]", area.up(2))  # data in a plain string
    sync(mc)
    first, second = mc.getBlockWithData(area).getData(), mc.getBlockWithData(area.up(2)).getData()
    assert (first["facing"], first["half"]) == ("north", "top")
    assert (second["facing"], second["half"]) == ("east", "bottom")


@pytest.mark.integration_test
def test_bed_round_trip(mc: Minecraft, area: Vec3) -> None:
    mc.setBed(area, "north", "blue")
    sync(mc)
    foot, head = mc.getBlockWithData(area), mc.getBlockWithData(area.north())
    assert (foot.type, foot.getData()["part"], foot.getData()["facing"]) == (
        "blue_bed",
        "foot",
        "north",
    )
    assert (head.type, head.getData()["part"]) == ("blue_bed", "head")


@pytest.mark.integration_test
def test_sign_text_round_trip(mc: Minecraft, area: Vec3) -> None:
    lines = ["Hello", 'He said "hi"', "äöü \\ end"]
    mc.setSign(area, [lines[0], {"text": lines[1], "color": "red"}, lines[2]], color="green")
    sync(mc)
    nbt = mc.getNbt(area)
    assert nbt, "no block entity data for the sign"
    front = nbt["front_text"]
    assert [text_of(m) for m in front["messages"]][:3] == lines
    assert front["color"] == "green"


@pytest.mark.integration_test
def test_copy_paste_round_trip(mc: Minecraft, area: Vec3) -> None:
    pattern = {
        Vec3(0, 0, 0): "stone",
        Vec3(1, 0, 0): "oak_stairs[facing=north,half=top]",
        Vec3(0, 1, 1): "oak_log[axis=x]",
        Vec3(1, 1, 1): "glass",
    }
    for offset, block in pattern.items():
        mc.setBlock(block, area + offset)
    sync(mc)
    copied = mc.copyBlockCube(area, area + Vec3(1, 1, 1), withData=True)
    target = area + Vec3(10, 0, 0)
    mc.pasteBlockCube(copied, target)
    sync(mc)
    for offset in [Vec3(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]:
        original, pasted = mc.getBlockWithData(area + offset), mc.getBlockWithData(target + offset)
        assert (pasted.type, dict(pasted.getData())) == (original.type, dict(original.getData()))


@pytest.mark.integration_test
def test_give_items_with_components(mc: Minecraft, player) -> None:
    player.runCommandBlocking("clear")
    player.giveItems(Block("diamond_sword").withData({"enchantments": {"sharpness": 5}}))
    player.giveItems("snowball", 7)
    time.sleep(0.5)
    inventory = player.getNbt()["Inventory"]
    swords = [item for item in inventory if item_id(item) == "diamond_sword"]
    assert len(swords) == 1 and enchantments(swords[0]) == {"sharpness": 5}
    snowballs = [item for item in inventory if item_id(item) == "snowball"]
    assert sum(int(item["count"]) for item in snowballs) == 7
    player.runCommandBlocking("clear")


@pytest.mark.integration_test
def test_equipment_round_trip(mc: Minecraft, area: Vec3) -> None:
    stand = mc.spawnEntity("armor_stand", area.up(1))
    stand.replaceHelmet("iron_helmet")
    stand.replaceItem(
        "weapon.mainhand", Block("diamond_sword").withData({"enchantments": {"sharpness": 3}})
    )
    time.sleep(0.5)
    nbt = stand.getNbt()
    assert equipped(nbt) == {"head": "iron_helmet", "mainhand": "diamond_sword"}


@pytest.mark.integration_test
def test_spawn_items_with_components(mc: Minecraft, area: Vec3) -> None:
    mc.setBlock("stone", area)
    mc.spawnItems(
        Block("diamond_sword").withData({"enchantments": {"sharpness": 2}}), area.up(1), 2
    )
    time.sleep(0.5)
    items = mc.getEntitiesAround(area.up(1), 3, "item")
    assert len(items) == 1
    stack = items[0].getNbt()["Item"]
    assert (item_id(stack), int(stack["count"]), enchantments(stack)) == (
        "diamond_sword",
        2,
        {"sharpness": 2},
    )


# --- every listed id can be used ---------------------------------------------------------------


@pytest.mark.integration_test
def test_every_block_can_be_set(mc: Minecraft, area: Vec3) -> None:
    blocks = mc.blocks.get()
    columns = AREA_SIZE // 2
    assert len(blocks) <= columns * columns, "test area too small for all blocks"
    positions = {
        b: area.up(1) + Vec3((i % columns) * 2, 0, (i // columns) * 2)
        for i, b in enumerate(blocks)
    }
    for block, pos in positions.items():
        # str(): Block hashes differently from the equal plain string (B18)
        mc.setBlock(SUPPORT.get(str(block), "stone"), pos.down(1))
        mc.setBlock(block, pos)
    sync(mc)
    differs = {b: str(mc.getBlock(p)) for b, p in positions.items() if mc.getBlock(p) != b}
    assert differs == {}


@pytest.mark.integration_test
def test_every_spawnable_entity_type_can_be_spawned(mc: Minecraft, area: Vec3) -> None:
    problems = {}
    for i, entity_type in enumerate(mc.spawnables.get()):
        pos = area.up(5) + Vec3((i % 12) * 8, 0, (i // 12) * 8)
        entity = mc.spawnEntity(entity_type, pos)
        if entity.type != entity_type:
            problems[entity_type] = str(entity.type)
        entity.remove()
    assert problems == {}


# --- events --------------------------------------------------------------------------------


@pytest.mark.integration_test
def test_join_and_leave_events(mc: Minecraft) -> None:
    if not fake_players_available(mc):
        pytest.skip("join/leave needs a fake-player plugin on the server")
    name = "mcpq_event_bot"
    mc.events.player_join.poll(None)  # start receiving (and drop old events)
    mc.events.player_leave.poll(None)
    time.sleep(1)  # the server registers the event listeners shortly after the request
    spawn_fake_player(mc, name)
    joined = mc.events.player_join.poll(None)
    remove_fake_player(mc, name)
    left = mc.events.player_leave.get(5)
    assert [event.player.name for event in joined] == [name]
    assert left is not None and left.player.name == name
    # the leave event is sent while the player is still listed; it is removed right after
    end = time.monotonic() + 3
    while name in [p.name for p in mc.getPlayerList()] and time.monotonic() < end:
        time.sleep(0.1)
    assert name not in [p.name for p in mc.getPlayerList()]


# --- errors of the server arrive as the documented exceptions ---------------------------------


@pytest.mark.integration_test
@pytest.mark.parametrize(
    ("call", "error"),
    [
        (lambda mc, p: mc.setBlock("no_such_block", p), BlockTypeNotFound),
        (lambda mc, p: mc.setBlock("diamond_sword", p), BlockTypeNotFound),  # item, not a block
        (lambda mc, p: mc.setBlock("oak_stairs[facing=up]", p), InvalidArgument),
        (lambda mc, p: mc.setBlockList("no_such_block", [p]), BlockTypeNotFound),
        (lambda mc, p: mc.setBlockCube("no_such_block", p, p), BlockTypeNotFound),
        (lambda mc, p: mc.spawnEntity("no_such_entity", p), EntityTypeNotFound),
        (lambda mc, p: mc.spawnEntity("player", p), EntityNotSpawnable),
        (lambda mc, p: mc.getEntities("no_such_entity"), EntityTypeNotFound),
        (lambda mc, p: mc.getPlayer("no_such_player_here"), PlayerNotFound),
        (lambda mc, p: mc.getWorldByName("no_such_world"), WorldNotFound),
        (lambda mc, p: mc.getWorldByKey("no_such_world"), WorldNotFound),
    ],
)
def test_server_errors(mc: Minecraft, area: Vec3, call, error) -> None:
    with pytest.raises(error):
        call(mc, area)


@pytest.mark.integration_test
def test_unknown_entity_errors(mc: Minecraft, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("mcpq.entity.ALLOW_UNLOADED_ENTITY_OPS", False)
    with pytest.raises(EntityNotFound):
        mc.getEntityById(str(uuid.uuid4())).pos  # noqa: B018 (property access is the action)
    with pytest.raises(InvalidArgument):
        mc.getEntityById("not-a-uuid").pos  # noqa: B018 (property access is the action)
