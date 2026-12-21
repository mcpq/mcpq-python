"""The public API of 2.0.2 must stay available: no removed names, no incompatible signatures.

The reference ``snapshots/api_v2.0.2.json`` was extracted with ``tests/api_surface.py`` from the
code at tag v2.0.2. Additions are allowed; removals and incompatible changes fail.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .api_surface import extract

REFERENCE = Path(__file__).parent / "snapshots" / "api_v2.0.2.json"
POSITIONAL = {"POSITIONAL_ONLY", "POSITIONAL_OR_KEYWORD"}
KEYWORD = {"POSITIONAL_OR_KEYWORD", "KEYWORD_ONLY"}


def signature_problems(old: list[list[str]], new: list[list[str]]) -> list[str]:
    problems = []
    new_by_name = {p[0]: p for p in new}
    for index, (name, kind, default) in enumerate(old):
        if kind in ("VAR_POSITIONAL", "VAR_KEYWORD"):
            if not any(p[1] == kind for p in new):
                problems.append(f"lost {kind} parameter {name}")
            continue
        if kind in POSITIONAL:
            if index >= len(new) or new[index][1] not in POSITIONAL:
                problems.append(f"parameter {name} no longer positional at {index}")
                continue
            if kind in KEYWORD and new[index][0] != name:
                problems.append(f"parameter {name} renamed to {new[index][0]}")
                continue
        candidate = new_by_name.get(name)
        if kind in KEYWORD and (candidate is None or candidate[1] not in KEYWORD):
            problems.append(f"parameter {name} no longer accepted as keyword")
            continue
        current = candidate if candidate is not None else new[index]
        if default and current[2] != default:
            problems.append(f"default of {name} changed from {default} to {current[2] or 'none'}")
    old_names = {p[0] for p in old}
    for name, kind, default in new:
        if name not in old_names and not default and kind not in ("VAR_POSITIONAL", "VAR_KEYWORD"):
            problems.append(f"new required parameter {name}")
    return problems


def member_problems(path: str, old: dict[str, Any], new: dict[str, Any] | None) -> list[str]:
    if new is None:
        return [f"{path}: removed"]
    if old["kind"] != new["kind"]:
        return [f"{path}: was {old['kind']}, now {new['kind']}"]
    problems = []
    if old["kind"] == "property" and old["settable"] and not new["settable"]:
        problems.append(f"{path}: no longer settable")
    if old["kind"] == "callable" and old["signature"] is not None:
        if new["signature"] is None:
            problems.append(f"{path}: signature no longer inspectable")
        else:
            problems += [
                f"{path}: {p}" for p in signature_problems(old["signature"], new["signature"])
            ]
    for key in ("members", "instance_members"):
        for name, member in old.get(key, {}).items():
            problems += member_problems(f"{path}.{name}", member, new.get(key, {}).get(name))
    return problems


def api_problems(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    problems = []
    for module, content in old.items():
        if module not in new:
            problems.append(f"{module}: module removed")
            continue
        for name, entry in content["names"].items():
            problems += member_problems(f"{module}.{name}", entry, new[module]["names"].get(name))
    return problems


def test_public_api_of_2_0_2_is_kept() -> None:
    old = json.loads(REFERENCE.read_text())
    assert api_problems(old, extract()) == []


def test_detects_incompatible_changes() -> None:
    """Negative cases: each kind of breaking change must be reported."""
    old = json.loads(REFERENCE.read_text())
    new = json.loads(REFERENCE.read_text())
    world = new["mcpq.world"]["names"]["World"]["members"]
    del world["setBlock"]
    world["pvp"]["settable"] = False
    world["setBlockCube"]["signature"][1][0] = "block"  # renamed parameter
    world["spawnItems"]["signature"][3][2] = "2"  # changed default
    world["getEntities"]["signature"].append(["new", "POSITIONAL_OR_KEYWORD", ""])
    del new["mcpq.text"]["names"]["UNDERLINED"]
    problems = api_problems(old, new)
    expected = [
        "mcpq.world.World.setBlock: removed",
        "mcpq.world.World.pvp: no longer settable",
        "mcpq.world.World.setBlockCube: parameter blocktype renamed to block",
        "mcpq.world.World.spawnItems: default of amount changed from 1 to 2",
        "mcpq.world.World.getEntities: new required parameter new",
        "mcpq.text.UNDERLINED: removed",
    ]
    for problem in expected:
        assert problem in problems
