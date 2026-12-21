"""The generated stubs must not take or shadow top-level module names of the user's project."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]

SCRIPT = """
import minecraft_pb2                      # the user's own module of that name
import mcpq
from mcpq._proto import minecraft_pb2 as ours
import minecraft_pb2 as again
assert minecraft_pb2.MARKER == "user", "user module replaced"
assert again is minecraft_pb2, "user module replaced in sys.modules"
assert hasattr(ours, "Status"), "mcpq uses the wrong module"
print("ok")
"""


def test_user_module_named_minecraft_pb2(tmp_path: Path) -> None:
    """B25: mcpq imported its stubs as top-level `minecraft_pb2` and collided with user modules."""
    (tmp_path / "minecraft_pb2.py").write_text('MARKER = "user"\n')
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        cwd=tmp_path,
        env={"PYTHONPATH": f"{tmp_path}:{ROOT}"},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.stdout.strip() == "ok", result.stderr
