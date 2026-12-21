"""mcpq warnings are always shown but leave the user's warning filters alone."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def run(script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_filters_are_not_changed_and_warnings_repeat() -> None:
    """B19: warning()/deprecated() replaced the user's filters on every call."""
    result = run(
        """
import warnings
from mcpq._util import warning, deprecated
warnings.filterwarnings("ignore", message="user filter")
before = list(warnings.filters)
for _ in range(2):
    warning("mcpq-warning")
    deprecated("mcpq-deprecated")(lambda: None)()
assert warnings.filters == before, "filters changed"
print("ok")
"""
    )
    assert result.stdout.strip() == "ok", result.stderr
    assert result.stderr.count("mcpq-warning") == 2
    assert result.stderr.count("mcpq-deprecated") == 2


def test_user_filter_wins() -> None:
    result = run(
        """
import warnings
import mcpq
from mcpq._util import warning
warnings.simplefilter("error")
try:
    warning("mcpq-warning")
except Warning:
    print("raised")
"""
    )
    assert result.stdout.strip() == "raised", result.stderr
