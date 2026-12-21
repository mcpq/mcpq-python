"""mcpq log messages are shown once, also when the user configures logging."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]

SCRIPT = """
import logging
import mcpq
logging.basicConfig()
logging.getLogger("mcpq").warning("visible-once")
"""


def test_message_shown_once_with_basic_config() -> None:
    """B20: after logging.basicConfig every mcpq message was printed twice."""
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.stderr.count("visible-once") == 1, result.stderr
