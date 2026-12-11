"""
What Prompt writes to the log, and what it must not.

The refactor made Prompt log errors it used to swallow. A log line can be
shipped to a third party, so these check that no prompt text and no API key
reaches one, and that ordinary use is quiet.

A failed poll logs only the exception type at WARNING. Its traceback goes to
DEBUG, because when a response fails validation the traceback quotes the
offending part of the response, which can be prompt text.
"""

import asyncio
import logging
from unittest.mock import patch

import pytest

import deepeval.prompt.prompt as prompt_mod
from deepeval.prompt.prompt import Prompt

LOGGER = "deepeval.prompt.prompt"
SECRET_TEXT = "SECRET-PROMPT-TEXT"
SECRET_KEY = "SECRET-API-KEY"


@pytest.fixture(autouse=True)
def cache_file(monkeypatch, tmp_path):
    path = tmp_path / "prompt-cache.json"
    monkeypatch.setattr(prompt_mod, "CACHE_FILE_NAME", str(path))
    monkeypatch.setattr(prompt_mod, "HIDDEN_DIR", str(tmp_path))
    return path


@pytest.fixture
def api():
    with patch("deepeval.prompt.prompt.Api") as mock_api:
        yield mock_api


def good_response(**overrides):
    data = {
        "id": "pid",
        "hash": "server-hash",
        "text": "Server {name}",
        "type": "TEXT",
        "interpolationType": "FSTRING",
    }
    data.update(overrides)
    return data


def response_with_secret_in_an_invalid_field():
    """A response the client cannot parse: a message with no role, whose
    content is prompt text. Pydantic echoes the invalid item in its error."""
    return good_response(
        text=None,
        type="LIST",
        messages=[{"content": SECRET_TEXT}],
    )


def emitted(caplog, level=logging.DEBUG):
    return [
        r for r in caplog.records if r.name == LOGGER and r.levelno >= level
    ]


def everything_in(record):
    """The message and the formatted traceback of a log record."""
    text = record.getMessage()
    if record.exc_info:
        text += "\n" + logging.Formatter().formatException(record.exc_info)
    return text


def failing_poll(api, data):
    api.return_value.send_request.side_effect = [
        (data, None),
        asyncio.CancelledError(),
    ]
    prompt = Prompt(alias="a", confident_api_key=SECRET_KEY)
    prompt._refresh_map = {"hash": {"latest": 0}}
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(prompt.poll())


###################################
# Ordinary use is quiet
###################################


def test_a_successful_poll_logs_nothing(api, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    api.return_value.send_request.side_effect = [
        (good_response(), None),
        asyncio.CancelledError(),
    ]
    prompt = Prompt(alias="a")
    prompt._refresh_map = {"hash": {"latest": 0}}
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(prompt.poll())
    assert emitted(caplog) == []


def test_a_successful_pull_logs_nothing(api, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    api.return_value.send_request.return_value = (good_response(), None)
    Prompt(alias="a").pull(refresh=None, default_to_cache=False)
    assert emitted(caplog) == []


def test_a_successful_cache_write_and_read_log_nothing(caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    prompt = Prompt(alias="a")
    prompt._write_to_cache(
        cache_key="hash",
        hash="h",
        prompt_id="pid",
        type="TEXT",
        interpolation_type="FSTRING",
        text_template="t",
    )
    assert prompt._read_from_cache("a", hash="h") is not None
    assert emitted(caplog) == []


def test_a_pull_that_falls_back_to_the_cache_is_silent_by_default(api, caplog):
    """Falling back is expected behaviour, so it is only logged at DEBUG."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    Prompt(alias="a")._write_to_cache(
        cache_key="hash",
        hash="h",
        prompt_id="pid",
        type="TEXT",
        interpolation_type="FSTRING",
        text_template="t",
    )
    api.return_value.send_request.side_effect = RuntimeError("offline")
    Prompt(alias="a").pull(hash="h", refresh=None, default_to_cache=False)
    assert emitted(caplog) == []


def test_a_normal_cache_miss_is_not_logged_above_debug(caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    Prompt(alias="a")._read_from_cache("a", hash="missing")
    assert emitted(caplog) == []


###################################
# The log goes nowhere by default
###################################


def test_the_deepeval_logger_has_a_null_handler():
    """Without it Python would print warnings to stderr; with it, nothing is
    shown until the application configures logging."""
    handlers = logging.getLogger("deepeval").handlers
    assert any(isinstance(h, logging.NullHandler) for h in handlers)


###################################
# Nothing sensitive is logged
###################################


def test_log_messages_never_contain_response_text(api, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    failing_poll(api, response_with_secret_in_an_invalid_field())
    records = emitted(caplog)
    assert records, "the failure should have been logged"
    assert all(SECRET_TEXT not in r.getMessage() for r in records)


def test_log_messages_never_contain_the_api_key(api, caplog, monkeypatch):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    failing_poll(api, response_with_secret_in_an_invalid_field())

    def lock_fails(*args, **kwargs):
        raise OSError("read-only")

    monkeypatch.setattr(prompt_mod.portalocker, "Lock", lock_fails)
    Prompt(alias="a", confident_api_key=SECRET_KEY)._write_to_cache(
        cache_key="hash", hash="h"
    )
    records = emitted(caplog)
    assert records
    assert all(SECRET_KEY not in everything_in(r) for r in records)


def test_a_failed_poll_warns_with_the_error_type_and_no_traceback(api, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    failing_poll(api, response_with_secret_in_an_invalid_field())
    warnings_seen = emitted(caplog, logging.WARNING)
    assert len(warnings_seen) == 1
    assert (
        warnings_seen[0].getMessage()
        == "prompt poll failed: alias='a' error=ValidationError"
    )
    assert warnings_seen[0].exc_info is None


def test_a_failed_poll_does_not_put_response_text_in_a_warning(api, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    failing_poll(api, response_with_secret_in_an_invalid_field())
    warnings_seen = emitted(caplog, logging.WARNING)
    assert warnings_seen
    assert all(SECRET_TEXT not in everything_in(r) for r in warnings_seen)


def test_the_traceback_is_available_at_debug(api, caplog):
    """The details are not lost, only kept out of the default log level."""
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    failing_poll(api, response_with_secret_in_an_invalid_field())
    details = [r for r in emitted(caplog) if r.levelno == logging.DEBUG]
    assert len(details) == 1
    assert details[0].getMessage() == "prompt poll failure details: alias='a'"
    assert details[0].exc_info is not None
