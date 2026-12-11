"""Prompt swallows several errors by design. These check each one is logged."""

import asyncio
import logging
from unittest.mock import patch

import pytest

import deepeval.prompt.prompt as prompt_mod
from deepeval.prompt.prompt import Prompt

LOGGER = "deepeval.prompt.prompt"


@pytest.fixture(autouse=True)
def cache_file(monkeypatch, tmp_path):
    path = tmp_path / "prompt-cache.json"
    monkeypatch.setattr(prompt_mod, "CACHE_FILE_NAME", str(path))
    monkeypatch.setattr(prompt_mod, "HIDDEN_DIR", str(tmp_path))
    return path


@pytest.fixture
def logs(caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)

    def records():
        return [
            (r.levelno, r.getMessage(), r.exc_info is not None)
            for r in caplog.records
            if r.name == LOGGER
        ]

    return records


def fail_with(monkeypatch, error):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(prompt_mod.portalocker, "Lock", fail)


def test_locked_cache_write_logs_debug(monkeypatch, logs):
    fail_with(monkeypatch, prompt_mod.portalocker.LockException())
    Prompt(alias="a")._write_to_cache(cache_key="hash", hash="h")
    assert logs() == [
        (
            logging.DEBUG,
            "prompt cache locked, skipping write: alias='a' key=hash",
            False,
        )
    ]


def test_failed_cache_write_warns_once_per_instance(monkeypatch, logs):
    fail_with(monkeypatch, OSError("read-only"))
    message = "failed to write prompt cache: alias='a' key=hash"
    first, second = Prompt(alias="a"), Prompt(alias="a")
    for prompt in (first, first, second):
        prompt._write_to_cache(cache_key="hash", hash="h")
    assert logs() == [
        (logging.WARNING, message, True),
        (logging.DEBUG, message, True),
        (logging.WARNING, message, True),
    ]


def test_unreadable_cache_logs_on_read_and_rebuild(cache_file, logs):
    cache_file.write_text("{not json")
    prompt = Prompt(alias="a")
    assert prompt._read_from_cache("a", hash="h") is None
    prompt._write_to_cache(cache_key="hash", hash="h")
    assert logs() == [
        (logging.DEBUG, "failed to read prompt cache: alias='a'", True),
        (
            logging.WARNING,
            f"prompt cache file is unreadable and will be rebuilt: {cache_file}",
            True,
        ),
    ]


def test_failed_poll_warns_and_cancel_still_propagates(logs):
    prompt = Prompt(alias="a")
    prompt._refresh_map = {"hash": {"latest": 0}}
    with patch("deepeval.prompt.prompt.Api") as api:
        api.return_value.send_request.side_effect = [
            RuntimeError("down"),
            asyncio.CancelledError(),
        ]
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(prompt.poll())
    assert logs() == [
        (
            logging.WARNING,
            "prompt poll failed: alias='a' error=RuntimeError",
            False,
        ),
        (logging.DEBUG, "prompt poll failure details: alias='a'", True),
    ]


def test_unusable_cached_prompt_and_api_fallback_log_debug(monkeypatch, logs):
    def read(*args, **kwargs):
        raise RuntimeError("bad cache")

    monkeypatch.setattr(Prompt, "_read_from_cache", read)
    monkeypatch.setattr(
        Prompt, "_load_from_cache_with_progress", lambda *a, **k: None
    )
    with patch("deepeval.prompt.prompt.Api") as api:
        api.return_value.send_request.side_effect = RuntimeError("down")
        Prompt(alias="a").pull(refresh=None)
    assert logs() == [
        (logging.DEBUG, "failed to apply cached prompt", True),
        (
            logging.DEBUG,
            "failed to pull prompt, loading from cache: alias='a'",
            True,
        ),
    ]


def test_cleanup_failure_is_suppressed_and_logged(monkeypatch, logs):
    prompt = Prompt(alias="a")

    def fail():
        raise RuntimeError("shutting down")

    monkeypatch.setattr(prompt, "_stop_polling", fail)
    prompt.__del__()
    assert logs() == [
        (logging.DEBUG, "failed to stop prompt polling during cleanup", True)
    ]
