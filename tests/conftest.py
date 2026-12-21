from __future__ import annotations

from collections.abc import Iterator

import grpc
import pytest

from mcpq import Minecraft

from .fake_server import FakeMinecraft, FakePlayer, FakeServer
from .online_players import fake_players_available, remove_fake_player, spawn_fake_player

FAKE_PLAYER_NAME = "mcpq_test_bot"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        help="write missing or changed request snapshots instead of failing (review the diff!)",
    )


@pytest.fixture
def fake_server() -> Iterator[FakeServer]:
    server = FakeServer()
    yield server
    server.stop()


@pytest.fixture
def fake(fake_server: FakeServer) -> FakeMinecraft:
    """The fake plugin behind ``fake_mc``, with one online player "Steve"."""
    fake_server.servicer.players["Steve"] = FakePlayer("Steve")
    return fake_server.servicer


@pytest.fixture
def fake_mc(fake_server: FakeServer, fake: FakeMinecraft) -> Iterator[Minecraft]:
    """A real :class:`Minecraft` connected to the fake plugin."""
    mc = Minecraft("localhost", fake_server.port)
    yield mc
    mc._cleanup()


# --- integration tests (real server on localhost) --------------------------------------------


@pytest.fixture
def mc() -> Iterator[Minecraft]:
    client = Minecraft()
    try:
        assert client.getMinecraftVersionTuple()
    except grpc.RpcError as e:
        raise ConnectionError("Connection to server is required for integration tests") from e
    yield client
    client.events.stopEventPollingAndClearCallbacks()


@pytest.fixture
def player(mc: Minecraft):
    """An online real player, else a fake player if the server supports them, else skip."""
    if players := mc.getPlayerList():
        yield players[0]
        return
    if not fake_players_available(mc):
        pytest.skip("No players on server and no fake-player plugin, cannot run player test")
    yield spawn_fake_player(mc, FAKE_PLAYER_NAME)
    remove_fake_player(mc, FAKE_PLAYER_NAME)
