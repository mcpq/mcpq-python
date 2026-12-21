"""Checks on the docstrings that users copy from."""

from __future__ import annotations

import inspect
import re

import mcpq
from mcpq import Minecraft, World

CALL = re.compile(r"\b(mc|world)\.([A-Za-z_]\w*)\(")


def docstrings() -> list[tuple[str, str]]:
    found = []
    for module in (mcpq, mcpq.world, mcpq.minecraft, mcpq.entity, mcpq.player, mcpq.nbt):
        for name, obj in vars(module).items():
            if inspect.isclass(obj) and obj.__module__.startswith("mcpq"):
                for member_name, member in vars(obj).items():
                    doc = getattr(member, "__doc__", None) or ""
                    found.append((f"{obj.__name__}.{member_name}", doc))
                found.append((name, obj.__doc__ or ""))
    return found


def unknown_calls(found: list[tuple[str, str]]) -> list[str]:
    problems = []
    for where, doc in found:
        for receiver, method in CALL.findall(doc):
            cls = Minecraft if receiver == "mc" else World
            if not hasattr(cls, method):
                problems.append(f"{where}: {receiver}.{method}")
    return sorted(set(problems))


def test_examples_call_existing_methods() -> None:
    """B21: examples called mc.getHeighestPos, which does not exist (getHighestPos does)."""
    assert unknown_calls(docstrings()) == []


def test_unknown_call_is_reported() -> None:
    assert unknown_calls([("x", "mc.setBlock(...); world.noSuchMethod(1)")]) == [
        "x: world.noSuchMethod"
    ]
