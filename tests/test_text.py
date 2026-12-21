"""Formatting codes must be ones Java Edition knows (0-9, a-f, k-o, r)."""

from __future__ import annotations

import re

from mcpq import text

JAVA_CODE = re.compile(r"§[0-9a-fk-or]")


def test_underline_is_the_java_code() -> None:
    """B14: UNDERLINED was "§u" (Bedrock); Java uses "§n" (checked in a 26.4.1 client)."""
    assert text.UNDERLINED == "§n"
    assert text.UNTERSTRICHEN == "§n"


def test_all_codes_are_java_codes_except_minecoin_gold() -> None:
    bedrock_only = {"MINECOIN_GOLD"}
    for name, value in vars(text).items():
        if name.isupper() and name not in bedrock_only:
            assert JAVA_CODE.fullmatch(value), f"{name} = {value!r}"
