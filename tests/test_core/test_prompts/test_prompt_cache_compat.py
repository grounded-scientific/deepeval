"""
Offline tests for the Prompt disk cache: its file format, lookup precedence,
what pull() and poll() store, and that a cache written offline can be read
back.

The cache is shared between processes and between versions of deepeval, so the
format is checked against a hand-written file as well as against round trips.
These tests are written to pass on the commit before the prompt refactor as
well as after.
"""

import asyncio
import json
from enum import Enum
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pydantic import BaseModel, ValidationError

import deepeval.prompt.prompt as prompt_mod
from deepeval.prompt.api import (
    ModelSettings,
    OutputSchema,
    OutputSchemaField,
    OutputType,
    PromptInterpolationType,
    PromptMessage,
    PromptType,
    Tool,
)
from deepeval.prompt.prompt import CachedPrompt, CustomEncoder, Prompt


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


class QuietProgress:
    """Stands in for rich's Progress so pull() prints nothing."""

    def __init__(self, *args, **kwargs):
        self.tasks = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def add_task(self, description, total):
        self.tasks.append(SimpleNamespace(description=description))
        return len(self.tasks) - 1

    def update(self, task_id, description):
        self.tasks[task_id].description = description


@pytest.fixture
def progress(monkeypatch):
    created = []

    class Recording(QuietProgress):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            created.append(self)

    monkeypatch.setattr(prompt_mod, "Progress", Recording)
    return created


SCHEMA = OutputSchema(
    name="Answer",
    fields=[
        OutputSchemaField(id="f1", type="STRING", name="text", required=True)
    ],
)
SETTINGS = ModelSettings(name="gpt", temperature=0.5)
TOOL = Tool(
    id="t1",
    name="search",
    description="d",
    mode="STRICT",
    structured_schema=SCHEMA,
)


def response_data(**overrides):
    data = {
        "id": "pid",
        "hash": "server-hash",
        "version": "00.00.02",
        "label": "server-label",
        "text": "Server {name}",
        "type": "TEXT",
        "interpolationType": "MUSTACHE",
        "modelSettings": {"name": "gpt", "temperature": 0.5},
        "outputType": "SCHEMA",
        "outputSchema": SCHEMA.model_dump(),
        "tools": [TOOL.model_dump(by_alias=True)],
        "branch": "server-branch",
    }
    data.update(overrides)
    return data


def stored(cache_file):
    return json.loads(cache_file.read_text())


###################################
# A cache file written by hand
###################################


def entry(template, **overrides):
    values = {
        "alias": "a",
        "hash": "h1",
        "version": "00.00.01",
        "label": "prod",
        "branch": "feat",
        "template": template,
        "messages_template": None,
        "prompt_id": "pid",
        "type": "TEXT",
        "interpolation_type": "FSTRING",
        "model_settings": {"name": "gpt", "temperature": 0.5},
        "output_type": "SCHEMA",
        "output_schema": {
            "name": "Answer",
            "fields": [
                {"id": "f1", "type": "STRING", "name": "text", "required": True}
            ],
        },
        "tools": None,
    }
    values.update(overrides)
    return values


HAND_WRITTEN = {
    "a": {
        "hash": {"h1": entry("from hash")},
        "version": {"00.00.01": entry("from version")},
        "label": {"prod": entry("from label")},
        "branch": {"feat": entry("from branch")},
    },
    "chat": {
        "hash": {
            "c1": entry(
                None,
                alias="chat",
                hash="c1",
                type="LIST",
                messages_template=[{"role": "system", "content": "Hi {name}"}],
            )
        }
    },
}


@pytest.fixture
def hand_written(cache_file):
    cache_file.write_text(json.dumps(HAND_WRITTEN))
    return cache_file


def test_a_hand_written_file_is_read_in_every_section(hand_written):
    prompt = Prompt(alias="a")
    assert prompt._read_from_cache("a", hash="h1").template == "from hash"
    assert (
        prompt._read_from_cache("a", version="00.00.01").template
        == "from version"
    )
    assert prompt._read_from_cache("a", label="prod").template == "from label"
    assert prompt._read_from_cache("a", branch="feat").template == "from branch"


def test_a_hand_written_entry_has_every_field_available(hand_written):
    cached = Prompt(alias="a")._read_from_cache("a", hash="h1")
    assert cached.alias == "a"
    assert cached.hash == "h1"
    assert cached.version == "00.00.01"
    assert cached.label == "prod"
    assert cached.branch == "feat"
    assert cached.prompt_id == "pid"
    assert cached.type == "TEXT"
    assert cached.interpolation_type == "FSTRING"
    assert cached.model_settings == SETTINGS
    assert cached.output_type == "SCHEMA"
    assert cached.output_schema == SCHEMA


def test_a_hand_written_message_prompt_is_read(hand_written):
    cached = Prompt(alias="chat")._read_from_cache("chat", hash="c1")
    assert cached.type == "LIST"
    assert cached.template is None
    assert cached.messages_template == [
        PromptMessage(role="system", content="Hi {name}")
    ]


def test_an_entry_without_the_optional_keys_is_still_read(cache_file):
    """Entries written before label, branch and tools existed have no such
    keys."""
    old = entry("old")
    for key in ("label", "branch", "tools"):
        del old[key]
    cache_file.write_text(json.dumps({"a": {"hash": {"h1": old}}}))
    cached = Prompt(alias="a")._read_from_cache("a", hash="h1")
    assert cached.template == "old"
    assert (cached.label, cached.branch, cached.tools) == (None, None, None)


def test_a_pulled_prompt_can_be_loaded_from_a_hand_written_file(
    hand_written, api, progress
):
    prompt = Prompt(alias="a")
    prompt.pull(hash="h1", refresh=None)
    api.assert_not_called()
    assert prompt.text_template == "from hash"
    assert prompt.type == PromptType.TEXT
    assert prompt.interpolation_type == PromptInterpolationType.FSTRING
    assert prompt.output_type == OutputType.SCHEMA
    assert prompt.model_settings == SETTINGS
    assert prompt.hash == "h1"
    assert prompt.version == "00.00.01"
    assert prompt.label == "prod"


###################################
# Lookup precedence
###################################


@pytest.mark.parametrize(
    "lookup, expected",
    [
        ({"hash": "h1"}, "from hash"),
        ({"hash": "h1", "version": "00.00.01", "label": "prod"}, "from hash"),
        ({"version": "00.00.01"}, "from version"),
        ({"version": "00.00.01", "label": "prod"}, "from version"),
        ({"label": "prod"}, "from label"),
        ({"branch": "feat"}, "from branch"),
        ({"label": "prod", "branch": "feat"}, "from label"),
        ({"hash": "h1", "branch": "feat"}, "from hash"),
    ],
)
def test_lookup_prefers_hash_then_version_then_label_then_branch(
    hand_written, lookup, expected
):
    assert (
        Prompt(alias="a")._read_from_cache("a", **lookup).template == expected
    )


@pytest.mark.parametrize(
    "lookup",
    [
        {},
        {"hash": "missing"},
        {"version": "missing"},
        {"label": "missing"},
        {"branch": "missing"},
        # A key that exists only in another section is not found
        {"hash": "00.00.01"},
        {"label": "h1"},
    ],
)
def test_lookup_misses_return_none(hand_written, lookup):
    assert Prompt(alias="a")._read_from_cache("a", **lookup) is None


def test_lookup_for_an_unknown_alias_returns_none(hand_written):
    assert Prompt(alias="x")._read_from_cache("x", hash="h1") is None


def test_lookup_without_a_cache_file_returns_none():
    assert Prompt(alias="a")._read_from_cache("a", hash="h1") is None


def test_lookup_ignores_a_section_the_alias_lacks(cache_file):
    cache_file.write_text(json.dumps({"a": {"hash": {"h1": entry("x")}}}))
    prompt = Prompt(alias="a")
    assert prompt._read_from_cache("a", version="00.00.01") is None
    assert prompt._read_from_cache("a", label="prod") is None
    assert prompt._read_from_cache("a", branch="feat") is None


def test_a_branch_lookup_needs_the_hash_section_to_exist(cache_file):
    """Looks unintended, and is kept: the branch section alone is not enough."""
    only_branch = {"a": {"branch": {"feat": entry("from branch")}}}
    cache_file.write_text(json.dumps(only_branch))
    assert Prompt(alias="a")._read_from_cache("a", branch="feat") is None

    with_hash = {"a": {**only_branch["a"], "hash": {}}}
    cache_file.write_text(json.dumps(with_hash))
    assert (
        Prompt(alias="a")._read_from_cache("a", branch="feat").template
        == "from branch"
    )


def test_an_invalid_entry_reads_as_a_miss(cache_file):
    broken = entry("x")
    del broken["prompt_id"]
    cache_file.write_text(json.dumps({"a": {"hash": {"h1": broken}}}))
    assert Prompt(alias="a")._read_from_cache("a", hash="h1") is None


###################################
# Writing
###################################


def write(prompt, cache_key, **overrides):
    values = dict(
        hash="h1",
        version="00.00.01",
        label="prod",
        branch="feat",
        text_template="Hi {name}",
        prompt_id="pid",
        type=PromptType.TEXT,
        interpolation_type=PromptInterpolationType.FSTRING,
        model_settings=SETTINGS,
        output_type=OutputType.SCHEMA,
        output_schema=SCHEMA,
        tools=[TOOL],
    )
    values.update(overrides)
    prompt._write_to_cache(cache_key=cache_key, **values)


@pytest.mark.parametrize(
    "cache_key, entry_key",
    [("hash", "h1"), ("version", "00.00.01"), ("branch", "feat")]
    + [("label", "prod")],
)
def test_each_section_is_keyed_by_its_own_field(
    cache_file, cache_key, entry_key
):
    write(Prompt(alias="a"), cache_key)
    assert list(stored(cache_file)["a"][cache_key]) == [entry_key]


def test_an_unknown_cache_key_files_the_entry_under_the_label(cache_file):
    write(Prompt(alias="a"), "something-else")
    assert list(stored(cache_file)["a"]["something-else"]) == ["prod"]


def test_writes_accumulate_across_sections_aliases_and_keys(cache_file):
    write(Prompt(alias="a"), "hash", hash="h1")
    write(Prompt(alias="a"), "hash", hash="h2")
    write(Prompt(alias="a"), "label", label="prod")
    write(Prompt(alias="b"), "hash", hash="h1")
    data = stored(cache_file)
    assert sorted(data) == ["a", "b"]
    assert sorted(data["a"]) == ["hash", "label"]
    assert sorted(data["a"]["hash"]) == ["h1", "h2"]


def test_writing_a_key_again_replaces_its_entry(cache_file):
    write(Prompt(alias="a"), "hash", text_template="first")
    write(Prompt(alias="a"), "hash", text_template="second")
    assert stored(cache_file)["a"]["hash"]["h1"]["template"] == "second"


def test_a_shorter_rewrite_does_not_leave_trailing_json(cache_file):
    write(Prompt(alias="a"), "hash", text_template="x" * 500)
    write(Prompt(alias="a"), "hash", text_template="y")
    assert stored(cache_file)["a"]["hash"]["h1"]["template"] == "y"


@pytest.mark.parametrize("alias", [None, ""])
def test_nothing_is_written_without_an_alias(cache_file, alias):
    write(Prompt(alias=alias), "hash")
    assert not cache_file.exists()


def test_nothing_is_written_without_portalocker(monkeypatch, cache_file):
    monkeypatch.setattr(prompt_mod, "portalocker", None)
    write(Prompt(alias="a"), "hash")
    assert not cache_file.exists()
    assert Prompt(alias="a")._read_from_cache("a", hash="h1") is None


def test_the_cache_directory_is_created(monkeypatch, tmp_path):
    nested = tmp_path / "does" / "not" / "exist"
    target = nested / "cache.json"
    monkeypatch.setattr(prompt_mod, "HIDDEN_DIR", str(nested))
    monkeypatch.setattr(prompt_mod, "CACHE_FILE_NAME", str(target))
    write(Prompt(alias="a"), "hash")
    assert json.loads(target.read_text())["a"]["hash"]["h1"]["template"]


def test_a_written_cache_is_valid_for_a_hand_written_reader(cache_file):
    """Every key a reader of the old format needs is present."""
    write(Prompt(alias="a"), "hash")
    written = stored(cache_file)["a"]["hash"]["h1"]
    assert set(written) == set(entry("x"))
    CachedPrompt(**written)


###################################
# CustomEncoder and CachedPrompt
###################################


class Color(Enum):
    RED = "red"


class Point(BaseModel):
    x: int
    y: int = 0
    note: str = None


def test_encoder_writes_enum_values_and_models_by_alias():
    dumped = json.dumps(
        {"color": Color.RED, "point": Point(x=1), "type": PromptType.LIST},
        cls=CustomEncoder,
    )
    assert json.loads(dumped) == {
        "color": "red",
        "point": {"x": 1, "y": 0},
        "type": "LIST",
    }


def test_encoder_rejects_other_objects():
    with pytest.raises(TypeError):
        json.dumps({"x": object()}, cls=CustomEncoder)


def test_cached_prompt_keeps_enum_values_as_strings():
    cached = CachedPrompt(
        alias="a",
        hash="h",
        version=None,
        template="t",
        messages_template=None,
        prompt_id="p",
        type=PromptType.TEXT,
        interpolation_type=PromptInterpolationType.MUSTACHE,
        model_settings=None,
        output_type=OutputType.TEXT,
        output_schema=None,
    )
    assert cached.type == "TEXT"
    assert cached.interpolation_type == "MUSTACHE"
    assert cached.output_type == "TEXT"
    assert (cached.label, cached.branch, cached.tools) == (None, None, None)


def test_cached_prompt_requires_its_core_fields():
    with pytest.raises(ValidationError):
        CachedPrompt(alias="a")


def test_the_moved_names_are_the_ones_the_module_uses():
    from deepeval.prompt import prompt as module

    assert module.CachedPrompt is CachedPrompt
    assert module.CustomEncoder is CustomEncoder
    assert (
        module.VERSION_CACHE_KEY,
        module.HASH_CACHE_KEY,
        module.BRANCH_CACHE_KEY,
        module.LABEL_CACHE_KEY,
    ) == ("version", "hash", "branch", "label")


###################################
# What pull() and poll() store
###################################


def expected_entry(**overrides):
    values = {
        "alias": "a",
        "hash": "server-hash",
        "version": "00.00.02",
        "label": "server-label",
        "branch": "server-branch",
        "template": "Server {name}",
        "messages_template": None,
        "prompt_id": "pid",
        "type": "TEXT",
        "interpolation_type": "MUSTACHE",
        "model_settings": {"name": "gpt", "temperature": 0.5},
        "output_type": "SCHEMA",
        "output_schema": SCHEMA.model_dump(by_alias=True, exclude_none=True),
        "tools": [
            TOOL.model_dump(by_alias=True, exclude_none=True, mode="json")
        ],
    }
    values.update(overrides)
    return values


def run_poll(prompt, key, value, **kwargs):
    prompt._refresh_map = {key: {value: 0}}
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(prompt.poll(**kwargs))


def test_poll_stores_the_whole_response(api, cache_file):
    api.return_value.send_request.side_effect = [
        (response_data(), None),
        asyncio.CancelledError(),
    ]
    run_poll(Prompt(alias="a"), "hash", "h", hash="h")
    assert stored(cache_file) == {
        "a": {"hash": {"server-hash": expected_entry()}}
    }


def test_poll_stores_a_message_prompt(api, cache_file):
    messages = [{"role": "user", "content": "Hi {name}"}]
    api.return_value.send_request.side_effect = [
        (response_data(text=None, messages=messages, type="LIST"), None),
        asyncio.CancelledError(),
    ]
    run_poll(Prompt(alias="a"), "label", "l", label="l")
    written = stored(cache_file)["a"]["label"]["server-label"]
    assert written["template"] is None
    assert written["messages_template"] == messages
    assert written["type"] == "LIST"


def test_pull_stores_the_response_under_the_callers_branch(
    api, progress, cache_file
):
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(
        hash="h", branch="caller-branch", refresh=None, default_to_cache=False
    )
    assert stored(cache_file) == {
        "a": {"hash": {"server-hash": expected_entry(branch="caller-branch")}}
    }


@pytest.mark.parametrize(
    "kwargs, section, key",
    [
        ({"label": "l"}, "label", "server-label"),
        ({"version": "v"}, "version", "00.00.02"),
        ({"hash": "h"}, "hash", "server-hash"),
        ({}, "hash", "server-hash"),
    ],
)
def test_pull_files_the_entry_by_how_it_was_requested(
    api, progress, cache_file, kwargs, section, key
):
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(refresh=None, default_to_cache=False, **kwargs)
    assert {s: list(v) for s, v in stored(cache_file)["a"].items()} == {
        section: [key]
    }


def test_pull_does_not_write_when_told_not_to(api, progress, cache_file):
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(
        refresh=None, default_to_cache=False, write_to_cache=False
    )
    assert not cache_file.exists()


###################################
# Reading back what was written
###################################


def pulled_state(prompt):
    return {
        "text": prompt.text_template,
        "messages": prompt.messages_template,
        "type": prompt.type,
        "interpolation": prompt.interpolation_type,
        "settings": prompt.model_settings,
        "output_type": prompt.output_type,
        "tools": prompt.tools,
        "version": prompt.version,
        "label": prompt.label,
        "hash": prompt._hash,
        "prompt_id": prompt._prompt_id,
    }


def test_an_offline_process_gets_the_same_prompt_from_the_cache(
    api, progress, cache_file
):
    api.return_value.send_request.return_value = (response_data(), None)
    online = Prompt(alias="a")
    online.pull(hash="server-hash", refresh=None, default_to_cache=False)

    api.return_value.send_request.side_effect = RuntimeError("offline")
    offline = Prompt(alias="a")
    offline.pull(hash="server-hash", refresh=None)
    assert pulled_state(offline) == {
        **pulled_state(online),
        "hash": "server-hash",
    }


def test_the_api_is_not_called_when_the_cache_has_the_prompt(
    api, progress, cache_file
):
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(hash="server-hash", refresh=None)
    api.reset_mock()
    Prompt(alias="a").pull(hash="server-hash", refresh=None)
    api.assert_not_called()


def test_a_plain_pull_cannot_read_what_it_wrote_when_offline(
    api, progress, cache_file
):
    """The cache is filed under the server's hash, but a pull with no
    arguments looks up no hash, so the offline fallback finds nothing."""
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(refresh=None)
    assert "server-hash" in stored(cache_file)["a"]["hash"]

    api.return_value.send_request.side_effect = RuntimeError("offline")
    with pytest.raises(
        ValueError, match="Unable to fetch prompt and load from cache"
    ):
        Prompt(alias="a").pull(refresh=None)


###################################
# The progress hint
###################################


@pytest.mark.parametrize(
    "init_branch, kwargs, hint",
    [
        (None, {}, "hash=latest, branch=main"),
        (None, {"hash": "h"}, "hash=h, branch=main"),
        (None, {"branch": "feat"}, "hash=latest, branch=feat"),
        ("own", {}, "hash=latest, branch=own"),
        ("own", {"branch": "feat"}, "hash=latest, branch=feat"),
        ("own", {"label": "l"}, "label=l"),
        ("own", {"version": "v"}, "version=v"),
        (None, {"label": "l", "version": "v"}, "label=l"),
    ],
)
def test_the_progress_hint_names_what_is_being_pulled(
    api, progress, init_branch, kwargs, hint
):
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a", branch=init_branch).pull(
        refresh=None,
        default_to_cache=False,
        write_to_cache=False,
        **kwargs,
    )
    assert f"'a' ({hint})" in progress[0].tasks[0].description
