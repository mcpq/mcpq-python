"""Micro-benchmarks for the hot paths: Vec3 operations, Block handling and the per-call overhead.

usage: python -m tests.benchmarks [--save FILE] [--compare FILE]
       nox -s bench -- [--save FILE] [--compare FILE]

Each benchmark reports the best of several repeats in microseconds per operation. With --compare,
benchmarks slower than the stored result by more than the tolerance are listed and the exit code
is 1. The tolerance is 10% for pure Python operations and 20% for calls through gRPC: three runs
on the same laptop differed by up to 10% and 16%. A reported slowdown should be confirmed by
running again. Timings depend on machine and Python version: compare only results from the same
machine (e.g. saved in the untracked .benchmarks/ folder); other Python versions are refused.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import timeit
from pathlib import Path

from mcpq import Block, Minecraft, Vec3

from .fake_server import FakeServer

REPEAT = 9

PURE: dict[str, tuple[str, int]] = {
    "Vec3(1, -3, 2)": ("Vec3(1, -3, 2)", 1_000_000),
    "Vec3(x=1, y=-3, z=2)": ("Vec3(x=1, y=-3, z=2)", 1_000_000),
    "v.up() + w.down()": ("v.up() + w.down()", 500_000),
    "v.cross(w)": ("v.cross(w)", 500_000),
    "v.length()": ("v.length()", 500_000),
    "v + 1.5": ("v + 1.5", 500_000),
    "v.floor()": ("v.floor()", 500_000),
    "hash(v)": ("hash(v)", 1_000_000),
    "v == w": ("v == w", 1_000_000),
    "Block('stone')": ("Block('stone')", 500_000),
    "Block('oak_stairs').withData(...)": (
        "Block('oak_stairs').withData({'facing': 'east'})",
        10_000,
    ),
}

SETUP = "v = Vec3(1.5, 2.5, -3.5); w = Vec3(-4, 5, 6)"


def run_pure() -> dict[str, float]:
    namespace = {"Vec3": Vec3, "Block": Block}
    results = {}
    for name, (statement, number) in PURE.items():
        best = min(
            timeit.repeat(statement, SETUP, repeat=REPEAT, number=number, globals=namespace)
        )
        results[name] = best / number * 1e6
    return results


def run_calls() -> dict[str, float]:
    """Client overhead per request against the in-process fake server (includes local gRPC)."""
    server = FakeServer()
    mc = Minecraft("localhost", server.port)
    positions = [Vec3(x, 64, 0) for x in range(1000)]
    try:
        mc.getPlayerList()  # warm up the channel
        cases = {
            "setBlock (per call)": (lambda: mc.setBlock("stone", positions[0]), 1000),
            "getBlock (per call)": (lambda: mc.getBlock(positions[0]), 1000),
            "setBlockList 1000 (per block)": (lambda: mc.setBlockList("stone", positions), 30),
        }
        results = {}
        for name, (func, number) in cases.items():
            best = min(timeit.repeat(func, repeat=REPEAT, number=number))
            per = 1000 if "per block" in name else 1
            results[name] = best / number / per * 1e6
    finally:
        mc._cleanup()
        server.stop()
    return results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--tolerance", type=float, default=0.10)
    parser.add_argument("--call-tolerance", type=float, default=0.20)
    args = parser.parse_args()

    pure, calls = run_pure(), run_calls()
    results = {**pure, **calls}
    python = platform.python_version()
    reference = json.loads(args.compare.read_text()) if args.compare else {}
    if reference and reference.get("python") != python:
        print(
            f"reference is from Python {reference.get('python')}, this is {python}: not comparable"
        )
        return 2
    slower = []
    for name, value in results.items():
        line = f"{value:10.3f} us  {name}"
        if isinstance(reference.get(name), float):
            ratio = value / reference[name]
            line += f"   ({ratio:5.2f}x of reference)"
            tolerance = args.call_tolerance if name in calls else args.tolerance
            if ratio > 1 + tolerance:
                slower.append(name)
        print(line)
    if args.save:
        args.save.write_text(json.dumps({"python": python, **results}, indent=1) + "\n")
    if slower:
        print("slower than reference:", ", ".join(slower))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
