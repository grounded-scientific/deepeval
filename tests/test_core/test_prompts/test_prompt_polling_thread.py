"""
Prompt polling on the real background thread.

Every other polling test drives poll() directly. These start the shared
polling loop through pull(refresh=...) and check that a prompt really is
refreshed in the background, that an error does not stop the refresh, and that
stopping polling really stops requests. The Api is mocked, so nothing leaves
the machine, and the refresh interval is a fraction of a second.

They are written to pass on the commit before the prompt refactor as well as
after.
"""

import itertools
import json
import threading
import time
from unittest.mock import patch

import pytest

import deepeval.prompt.prompt as prompt_mod
from deepeval.prompt.prompt import Prompt

INTERVAL = 0.05
PATIENCE = 10


@pytest.fixture(autouse=True)
def cache_file(monkeypatch, tmp_path):
    path = tmp_path / "prompt-cache.json"
    monkeypatch.setattr(prompt_mod, "CACHE_FILE_NAME", str(path))
    monkeypatch.setattr(prompt_mod, "HIDDEN_DIR", str(tmp_path))
    return path


class Server:
    """A fake Confident AI that serves "Server v<n>" on its n-th request."""

    def __init__(self, fail_on=()):
        self.count = itertools.count(1)
        self.fail_on = set(fail_on)
        self.requests = 0
        self._lock = threading.Lock()

    def send_request(self, **kwargs):
        with self._lock:
            n = next(self.count)
            self.requests = n
        if n in self.fail_on:
            raise RuntimeError(f"request {n} failed")
        return (
            {
                "id": "pid",
                "hash": f"hash-{n}",
                "text": f"Server v{n}",
                "type": "TEXT",
                "interpolationType": "FSTRING",
            },
            None,
        )


@pytest.fixture
def server(request):
    server = Server(fail_on=getattr(request, "param", ()))
    with patch("deepeval.prompt.prompt.Api") as api:
        api.return_value.send_request.side_effect = server.send_request
        yield server


@pytest.fixture
def prompts():
    """Prompts made by a test; their polling is always stopped afterwards."""
    made = []

    def make(**kwargs):
        prompt = Prompt(alias="a", **kwargs)
        made.append(prompt)
        return prompt

    yield make
    for prompt in made:
        prompt._stop_polling()
    time.sleep(0.2)


def wait_for(condition, what):
    deadline = time.monotonic() + PATIENCE
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.01)
    pytest.fail(f"timed out waiting for {what}")


def refreshed(prompt):
    return prompt.text_template not in (None, "Server v1")


def test_a_pulled_prompt_is_refreshed_in_the_background(server, prompts):
    prompt = prompts()
    prompt.pull(refresh=INTERVAL, default_to_cache=False)
    assert prompt.text_template == "Server v1"

    wait_for(lambda: refreshed(prompt), "a background refresh")
    assert prompt.text_template.startswith("Server v")
    assert prompt.text_template != "Server v1"
    assert prompt._prompt_id == "pid"


def test_the_refresh_is_written_to_the_cache(server, prompts, cache_file):
    prompt = prompts()
    prompt.pull(refresh=INTERVAL, default_to_cache=False)
    wait_for(lambda: refreshed(prompt), "a background refresh")
    wait_for(
        lambda: len(json.loads(cache_file.read_text())["a"]["hash"]) >= 2,
        "a refreshed entry in the cache",
    )
    entries = json.loads(cache_file.read_text())["a"]["hash"]
    assert all(e["template"].startswith("Server v") for e in entries.values())


@pytest.mark.parametrize("server", [(2, 3)], indirect=True)
def test_a_failed_refresh_does_not_stop_the_next_one(server, prompts):
    prompt = prompts()
    prompt.pull(refresh=INTERVAL, default_to_cache=False)
    assert prompt.text_template == "Server v1"

    wait_for(lambda: server.requests >= 4, "requests after two failures")
    wait_for(lambda: refreshed(prompt), "a refresh after the failures")
    assert int(prompt.text_template.rsplit("v", 1)[1]) >= 4


def test_stopping_polling_stops_the_requests(server, prompts):
    prompt = prompts()
    prompt.pull(refresh=INTERVAL, default_to_cache=False)
    wait_for(lambda: server.requests >= 3, "a few refreshes")

    prompt._stop_polling()
    time.sleep(0.3)  # let any request already in flight finish
    settled = server.requests
    time.sleep(0.4)
    assert server.requests == settled
    assert prompt._polling_tasks.get("hash") == {}
    assert prompt._refresh_map.get("hash") == {}


def test_deleting_a_prompt_stops_its_polling(server, prompts):
    prompt = prompts()
    prompt.pull(refresh=INTERVAL, default_to_cache=False)
    wait_for(lambda: server.requests >= 2, "a refresh")

    prompt.__del__()
    time.sleep(0.3)
    settled = server.requests
    time.sleep(0.4)
    assert server.requests == settled


def test_two_prompts_poll_independently(server, prompts):
    first, second = prompts(), prompts()
    first.pull(refresh=INTERVAL, default_to_cache=False)
    second.pull(refresh=INTERVAL, default_to_cache=False)
    wait_for(
        lambda: refreshed(first) and refreshed(second),
        "both prompts to be refreshed",
    )

    first._stop_polling()
    time.sleep(0.3)
    frozen = first.text_template
    wait_for(
        lambda: second.text_template != frozen
        and second.text_template != "Server v1",
        "the second prompt to keep refreshing",
    )
    time.sleep(0.3)
    assert first.text_template == frozen


def test_pulling_again_does_not_start_a_second_poller(server, prompts):
    prompt = prompts()
    prompt.pull(refresh=INTERVAL, default_to_cache=False)
    prompt.pull(refresh=INTERVAL, default_to_cache=False)
    wait_for(lambda: server.requests >= 6, "several refreshes")
    assert list(prompt._polling_tasks["hash"]) == ["latest"]
    assert len(prompt._polling_tasks["hash"]) == 1
