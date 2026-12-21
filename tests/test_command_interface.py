"""Public API names and keyword arguments that existing user scripts rely on must keep working.

``snapshots/command_interface.json`` lists public mcpq names only: imported names per module,
used API attributes, and the keyword arguments passed to them (keyword arguments of ``text``
were removed by hand: those calls are Pillow's ``ImageDraw.text``, not mcpq).
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from .api_surface import extract

USAGE = Path(__file__).parent / "snapshots" / "command_interface.json"


def usage_problems(usage: dict[str, Any], api: dict[str, Any]) -> list[str]:
    problems = []
    for module, names in usage["imports"].items():
        mod = importlib.import_module(module)
        for name in names:
            if name != "*" and not hasattr(mod, name):
                problems.append(f"from {module} import {name}: missing")
    signatures: dict[str, list[list[list[str]] | None]] = {}
    for content in api.values():
        for name, entry in content["names"].items():
            members = {
                name: entry,
                **entry.get("members", {}),
                **entry.get("instance_members", {}),
            }
            for member_name, member in members.items():
                signatures.setdefault(member_name, []).append(member.get("signature"))
    for attribute, keywords in usage["attributes"].items():
        if attribute not in signatures:
            problems.append(f"{attribute}: missing")
            continue
        for keyword in keywords:
            accepted = any(
                sig is None or any(p[0] == keyword or p[1] == "VAR_KEYWORD" for p in sig)
                for sig in signatures[attribute]
            )
            if not accepted:
                problems.append(f"{attribute}({keyword}=...): keyword not accepted")
    return problems


def test_command_interface_is_kept() -> None:
    assert usage_problems(json.loads(USAGE.read_text()), extract()) == []


def test_detects_missing_usage() -> None:
    usage = {
        "imports": {"mcpq": ["Minecraft", "Nonexistent"]},
        "attributes": {"setBlock": [], "teleport": ["pos", "nowhere"], "noSuchMethod": []},
    }
    assert usage_problems(usage, extract()) == [
        "from mcpq import Nonexistent: missing",
        "teleport(nowhere=...): keyword not accepted",
        "noSuchMethod: missing",
    ]
