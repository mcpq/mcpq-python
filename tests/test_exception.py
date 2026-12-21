"""Tests for the mapping of status codes to exceptions."""

from __future__ import annotations

import pytest

from mcpq import MCPQError
from mcpq._proto import minecraft_pb2 as pb
from mcpq.exception import UnknownError, exception_from_status, raise_on_error


def test_unknown_status_code_is_an_mcpq_error() -> None:
    """B24: unknown codes became a plain NotImplementedError that `except MCPQError` missed."""
    error = exception_from_status(pb.Status(code=99))
    assert isinstance(error, MCPQError)
    assert isinstance(error, UnknownError)
    assert isinstance(error, NotImplementedError)  # what 2.0.2 raised, still catchable
    assert "99" in str(error)
    with pytest.raises(MCPQError):
        raise_on_error(pb.Status(code=99))
