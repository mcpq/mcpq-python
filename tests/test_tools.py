"""Tests for mcpq.tools against the fake plugin."""

from __future__ import annotations

import threading

from mcpq import Minecraft, Vec3
from mcpq._proto import minecraft_pb2 as pb
from mcpq.tools import ChatCmd

from .fake_server import FakeMinecraft


def chat(fake: FakeMinecraft, message: str) -> None:
    fake.push_event(
        pb.Event(
            type=pb.EVENT_CHAT_MESSAGE,
            playerMsg=pb.Event.PlayerAndMessage(trigger=pb.Player(name="Steve"), message=message),
        )
    )


def test_chatcmd_loop_runs_commands_until_stopped(fake_mc: Minecraft, fake: FakeMinecraft) -> None:
    """B4: ChatCmd.schleife used the removed Minecraft.pollChatEvents."""
    calls = []

    class Commands(ChatCmd):
        wartezeit = 0.01
        fange_fehler = False

        def do_add(self, spieler, a, b):
            calls.append((spieler.name, a + b))

        def do_stop(self, spieler):
            return True

    loop = threading.Thread(target=Commands(fake_mc).schleife, daemon=True)
    errors = []
    loop.run = _record_errors(loop.run, errors)
    loop.start()
    chat(fake, "no command")
    chat(fake, "!add 2 3")
    chat(fake, "!stop")
    loop.join(timeout=10)
    assert errors == []
    assert not loop.is_alive()
    assert calls == [("Steve", 5)]


def _record_errors(run, errors):
    def wrapped():
        try:
            run()
        except Exception as e:
            errors.append(e)

    return wrapped


def test_turtle_stop_batch_mode_chains_when_not_batching(
    fake_mc: Minecraft, fake: FakeMinecraft
) -> None:
    """B22: stop_batch_mode returned None when no batch was running, which broke chaining."""
    from mcpq.tools import Turtle

    fake.materials += ["minecraft:diamond_block", "minecraft:black_wool"]

    turtle = Turtle(fake_mc, pos=Vec3(0, 64, 0))
    assert turtle.stop_batch_mode() is turtle
