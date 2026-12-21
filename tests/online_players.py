"""Online players for integration tests that need one.

A fake player is spawned if the server has a fake-player plugin (FakePlayerPlugin, installed by nox
on the newest Minecraft version, see FAKE_PLAYER_PLUGIN in noxfile.py). Everything specific to
that plugin is in this module, so it can be replaced without touching the tests.
"""

from __future__ import annotations

import time

from mcpq import Minecraft, Player

PLUGIN_NAME = "FakePlayerPlugin"
# like real players, fresh bots cannot be killed right after joining
SETTLE_SECONDS = 3.0


def fake_players_available(mc: Minecraft) -> bool:
    return PLUGIN_NAME in mc.runCommandBlocking("plugins")


def spawn_fake_player(mc: Minecraft, name: str, timeout: float = 10.0) -> Player:
    """Spawn a fake player above the origin of the default world and wait until it is usable."""
    world = mc.worlds[0]
    pos = world.getHighestPos(0, 0).up(1)
    mc.runCommandBlocking(
        f"fpp spawn --name {name} --location {pos.x} {pos.y} {pos.z} {world.name}"
    )
    end = time.monotonic() + timeout
    while name not in [p.name for p in mc.getPlayerList()]:
        if time.monotonic() > end:
            raise TimeoutError(f"fake player {name} did not join within {timeout} s")
        time.sleep(0.1)
    time.sleep(SETTLE_SECONDS)
    return mc.getPlayer(name)


def remove_fake_player(mc: Minecraft, name: str) -> None:
    mc.runCommandBlocking(f"fpp despawn {name}")
