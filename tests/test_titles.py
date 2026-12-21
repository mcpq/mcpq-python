"""Tests for showTitle against the fake plugin."""

from __future__ import annotations

import json

from mcpq import Minecraft

from .fake_server import FakeMinecraft


def test_title_component_is_valid_json(fake_mc: Minecraft, fake: FakeMinecraft) -> None:
    """B13: quotes in the text broke the JSON, and Python booleans (True) were written."""
    fake_mc.showTitle('He said "hi" \\o/ ä', bold=True)
    fake_mc.getPlayer().showTitle('"', mode="actionbar")
    for prefix, command in zip(
        ("title @a title ", "execute as Steve at @s run title @s actionbar "),
        [c for c in fake.commands() if " times " not in c],
        strict=True,
    ):
        assert command.startswith(prefix)
        component = json.loads(command.removeprefix(prefix))
        assert component["text"] in ('He said "hi" \\o/ ä', '"')
    assert json.loads(fake.commands()[1].removeprefix("title @a title "))["bold"] is True
