"""Tests for event handling against the fake plugin."""

from __future__ import annotations

import logging
import subprocess
import sys
import threading
import time
from pathlib import Path

from mcpq import Minecraft
from mcpq._proto import minecraft_pb2 as pb

from .fake_server import FakeMinecraft, FakeServer


def chat(fake: FakeMinecraft, message: str) -> None:
    fake.push_event(
        pb.Event(
            type=pb.EVENT_CHAT_MESSAGE,
            playerMsg=pb.Event.PlayerAndMessage(trigger=pb.Player(name="Steve"), message=message),
        )
    )


def wait_until(condition, timeout: float = 5.0) -> bool:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_stop_inside_callback(fake_mc: Minecraft, fake: FakeMinecraft, caplog) -> None:
    """B23: calling stop() inside a callback tried to join the current thread and failed."""
    received = []
    done = threading.Event()

    def callback(event):
        received.append(event.message)
        fake_mc.events.chat.stop()
        done.set()

    fake_mc.events.chat.register(callback)
    chat(fake, "first")
    assert done.wait(5)
    time.sleep(0.2)
    errors = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors == []
    assert received == ["first"]
    # receiving can be started again afterwards
    fake_mc.events.chat.register(lambda e: received.append(e.message))
    assert wait_until(lambda: len(fake.requests("getEventStream")) == 2)
    chat(fake, "second")
    assert wait_until(lambda: received == ["first", "second"])


def test_end_of_stream_with_callbacks_is_reported(
    fake_mc: Minecraft, fake: FakeMinecraft, caplog
) -> None:
    """B23: when the server ended the stream, registered callbacks stopped silently."""
    fake_mc.events.chat.register(lambda e: None)
    assert wait_until(lambda: len(fake.requests("getEventStream")) == 1)
    fake.event_queue(pb.EVENT_CHAT_MESSAGE).put(None)  # server ends the stream
    assert wait_until(
        lambda: any(r.levelno == logging.WARNING for r in caplog.records), timeout=5
    ), "no warning when the stream ended"


EXIT_SCRIPT = """
import sys
from mcpq import Minecraft
mc = Minecraft("localhost", int(sys.argv[1]))
mc.events.chat.register(print)
mc.postToChat("hi")
print("script ends")
"""


def test_script_with_callback_ends_without_traceback(fake_server: FakeServer) -> None:
    """B30: on Python 3.14+ the end of a script with a registered callback printed a
    PythonFinalizationError traceback (joining the event thread during interpreter shutdown)."""
    root = Path(__file__).parents[1]
    result = subprocess.run(
        [sys.executable, "-c", EXIT_SCRIPT, str(fake_server.port)],
        cwd=root,
        env={"PYTHONPATH": str(root)},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0
    assert "script ends" in result.stdout
    assert "Traceback" not in result.stderr, result.stderr


def test_server_aborting_stream_gives_warning_not_traceback(
    fake_mc: Minecraft, fake_server: FakeServer, caplog, monkeypatch
) -> None:
    """A reload or restart of the server aborts event streams: one warning for registered
    callbacks instead of an error and a traceback from the event thread."""
    thread_errors = []
    monkeypatch.setattr(threading, "excepthook", lambda args: thread_errors.append(args))
    fake_mc.events.chat.register(lambda e: None)
    fake = fake_server.servicer
    assert wait_until(lambda: len(fake.requests("getEventStream")) == 1)
    fake_server._server.stop(grace=None)  # abort, like a plugin reload
    assert wait_until(lambda: fake_mc.events.chat._thread_cancelled is not False)
    time.sleep(0.2)
    assert thread_errors == []
    assert [r.levelno for r in caplog.records if r.levelno >= logging.WARNING] == [logging.WARNING]
