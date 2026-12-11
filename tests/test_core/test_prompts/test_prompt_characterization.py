"""
Offline characterization tests for deepeval.prompt.prompt.Prompt.

These pin the behaviour Prompt has today, including places where similar code
paths deliberately differ from each other, so that internal restructuring can
be checked against it.
"""

import asyncio
import inspect
import json
import re
from types import SimpleNamespace
from unittest.mock import patch

import pytest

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
from deepeval.prompt.prompt import CachedPrompt, Prompt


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


class FakeProgress:
    instances = []

    def __init__(self, *args, **kwargs):
        self.tasks = []
        FakeProgress.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def add_task(self, description, total):
        self.tasks.append(SimpleNamespace(description=description))
        return len(self.tasks) - 1

    def update(self, task_id, description):
        self.tasks[task_id].description = description

    def text(self):
        return re.sub(r"\(\d+\.\d\ds\)", "(Xs)", self.tasks[0].description)


@pytest.fixture
def progress(monkeypatch):
    FakeProgress.instances = []
    monkeypatch.setattr(prompt_mod, "Progress", FakeProgress)
    return FakeProgress.instances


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


def cached_prompt(**overrides):
    values = dict(
        alias="a",
        hash="cached-hash",
        version="00.00.01",
        label="cached-label",
        branch="cached-branch",
        template="Cached {name}",
        messages_template=None,
        prompt_id="cached-pid",
        type=PromptType.TEXT,
        interpolation_type=PromptInterpolationType.FSTRING,
        model_settings=SETTINGS,
        output_type=OutputType.SCHEMA,
        output_schema=SCHEMA,
        tools=[TOOL],
    )
    values.update(overrides)
    return CachedPrompt(**values)


def write_entry(prompt, cache_key, **overrides):
    kwargs = dict(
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
    kwargs.update(overrides)
    prompt._write_to_cache(cache_key=cache_key, **kwargs)


###################################
# Cache round trip
###################################


@pytest.mark.parametrize(
    "cache_key, lookup",
    [
        ("hash", {"hash": "h1"}),
        ("version", {"version": "00.00.01"}),
        ("label", {"label": "prod"}),
    ],
)
def test_cache_round_trip(cache_file, cache_key, lookup):
    prompt = Prompt(alias="a")
    write_entry(prompt, cache_key)

    entry_key = next(iter(lookup.values()))
    stored = json.loads(cache_file.read_text())
    assert list(stored) == ["a"]
    assert list(stored["a"]) == [cache_key]
    assert stored["a"][cache_key][entry_key] == {
        "alias": "a",
        "hash": "h1",
        "version": "00.00.01",
        "label": "prod",
        "branch": "feat",
        "template": "Hi {name}",
        "messages_template": None,
        "prompt_id": "pid",
        "type": "TEXT",
        "interpolation_type": "FSTRING",
        "model_settings": {"name": "gpt", "temperature": 0.5},
        "output_type": "SCHEMA",
        "output_schema": SCHEMA.model_dump(by_alias=True, exclude_none=True),
        "tools": [
            TOOL.model_dump(by_alias=True, exclude_none=True, mode="json")
        ],
    }

    cached = prompt._read_from_cache("a", **lookup)
    assert cached.hash == "h1"
    assert cached.template == "Hi {name}"
    assert cached.type == "TEXT"
    assert cached.output_schema == SCHEMA


def test_branch_lookup_needs_a_hash_section_in_the_cache():
    prompt = Prompt(alias="a")
    write_entry(prompt, "branch")
    assert prompt._read_from_cache("a", branch="feat") is None

    write_entry(prompt, "hash")
    assert prompt._read_from_cache("a", branch="feat").hash == "h1"


def test_branch_lookup_without_a_branch_section_returns_none():
    prompt = Prompt(alias="a")
    write_entry(prompt, "hash")
    assert prompt._read_from_cache("a", branch="feat") is None


def test_read_from_cache_returns_none_for_corrupt_file(cache_file):
    cache_file.write_text("{not json")
    assert Prompt(alias="a")._read_from_cache("a", hash="h1") is None


def test_write_to_cache_rebuilds_a_corrupt_file(cache_file):
    cache_file.write_text("{not json")
    write_entry(Prompt(alias="a"), "hash")
    assert list(json.loads(cache_file.read_text())["a"]["hash"]) == ["h1"]


@pytest.mark.parametrize(
    "error", [OSError("read-only"), prompt_mod.portalocker.LockException()]
)
def test_write_to_cache_never_raises(monkeypatch, error):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(prompt_mod.portalocker, "Lock", fail)
    assert write_entry(Prompt(alias="a"), "hash") is None


###################################
# load()
###################################


MESSAGES = [{"role": "system", "content": "Hi {name}"}]


def test_load_txt(tmp_path):
    path = tmp_path / "greeting.txt"
    path.write_text("Hi {name}")
    prompt = Prompt()
    assert prompt.load(str(path)) == "Hi {name}"
    assert prompt.alias == "greeting"
    assert prompt.text_template == "Hi {name}"
    assert prompt.messages_template is None
    assert prompt.type == PromptType.TEXT


@pytest.mark.parametrize(
    "payload, messages_key",
    [(MESSAGES, None), ({"msgs": MESSAGES}, "msgs")],
)
def test_load_json_messages(tmp_path, payload, messages_key):
    path = tmp_path / "chat.v2.json"
    path.write_text(json.dumps(payload))
    prompt = Prompt(text_template="old")
    result = prompt.load(str(path), messages_key=messages_key)
    assert result == [PromptMessage(role="system", content="Hi {name}")]
    assert prompt.alias == "chat"
    assert prompt.messages_template == result
    assert prompt.text_template is None
    assert prompt.type == PromptType.LIST


def test_load_errors(tmp_path):
    path = tmp_path / "chat.json"
    path.write_text(json.dumps({"msgs": MESSAGES}))
    with pytest.raises(ValueError, match="messages `key` must be provided"):
        Prompt().load(str(path))
    with pytest.raises(ValueError, match="Only .json and .txt files"):
        Prompt().load(str(tmp_path / "chat.yaml"))


###################################
# interpolate()
###################################


def test_interpolate_text():
    assert Prompt(text_template="Hi {name}").interpolate(name="Bo") == "Hi Bo"


def test_interpolate_list():
    prompt = Prompt(messages_template=[PromptMessage(**MESSAGES[0])])
    assert prompt.interpolate(name="Bo") == [
        {"role": "system", "content": "Hi Bo"}
    ]


@pytest.mark.parametrize(
    "prompt_type, error, message",
    [
        (PromptType.TEXT, TypeError, "empty prompt template\\."),
        (PromptType.LIST, TypeError, "empty prompt template messages"),
        (None, ValueError, "Unsupported prompt type: None"),
    ],
)
def test_interpolate_errors(prompt_type, error, message):
    prompt = Prompt()
    prompt.type = prompt_type
    with pytest.raises(error, match=message):
        prompt.interpolate()


###################################
# Applying data to self: four paths
###################################


UNTRACKED = {"_lock", "_polling_tasks", "_refresh_map"}


def sentinel_prompt():
    prompt = Prompt(alias="a")
    for name in vars(prompt):
        if name not in UNTRACKED | {"alias"}:
            setattr(prompt, name, f"sentinel{name}")
    return prompt


def state(prompt):
    values = {k: v for k, v in vars(prompt).items() if k not in UNTRACKED}
    schema = values["output_schema"]
    if isinstance(schema, type):
        values["output_schema"] = schema.model_json_schema()
    return values


_construct_base_model = prompt_mod.construct_base_model


def schema_json():
    return _construct_base_model(SCHEMA).model_json_schema()


CACHED_STATE = {
    "alias": "a",
    "text_template": "Cached {name}",
    "messages_template": None,
    "model_settings": SETTINGS,
    "output_type": OutputType.SCHEMA,
    "label": "cached-label",
    "interpolation_type": PromptInterpolationType.FSTRING,
    "confident_api_key": "sentinelconfident_api_key",
    "tools": [TOOL],
    "type": PromptType.TEXT,
    "_version": "00.00.01",
    "_hash": "arg-hash",
    "_prompt_id": "cached-pid",
}

SERVER_STATE = {
    "alias": "a",
    "text_template": "Server {name}",
    "messages_template": None,
    "model_settings": SETTINGS,
    "output_type": OutputType.SCHEMA,
    "label": "server-label",
    "interpolation_type": PromptInterpolationType.MUSTACHE,
    "confident_api_key": "sentinelconfident_api_key",
    "tools": [TOOL],
    "type": PromptType.TEXT,
    "_version": "00.00.02",
    "_prompt_id": "pid",
}


@pytest.fixture
def lock_checked(monkeypatch):
    """Record whether prompt._lock is held while state is being applied."""
    real = prompt_mod.construct_base_model
    seen = SimpleNamespace(prompt=None, locked=[])

    def checking(schema):
        seen.locked.append(seen.prompt._lock.locked())
        return real(schema)

    monkeypatch.setattr(prompt_mod, "construct_base_model", checking)
    return seen


def test_apply_from_cache_with_progress(monkeypatch, lock_checked):
    monkeypatch.setattr(
        Prompt, "_read_from_cache", lambda *a, **k: cached_prompt()
    )
    expected_schema = schema_json()
    prompt = lock_checked.prompt = sentinel_prompt()
    bar = FakeProgress()
    task_id = bar.add_task("Pulling...", total=100)
    prompt._load_from_cache_with_progress(bar, task_id, 0.0, hash="arg-hash")

    assert state(prompt) == {
        **CACHED_STATE,
        "branch": "cached-branch",
        "output_schema": expected_schema,
    }
    assert lock_checked.locked == [True]
    assert re.fullmatch(
        r"Pulling\.\.\.\[rgb\(25,227,160\)\]Loaded from cache! \(.+s\)",
        bar.tasks[0].description,
    )


def test_apply_from_pull_default_to_cache(monkeypatch, lock_checked, api):
    monkeypatch.setattr(
        Prompt, "_read_from_cache", lambda *a, **k: cached_prompt()
    )
    expected_schema = schema_json()
    prompt = lock_checked.prompt = sentinel_prompt()
    assert prompt.pull(hash="arg-hash", refresh=None) is None

    assert state(prompt) == {
        **CACHED_STATE,
        "branch": "sentinelbranch",
        "output_schema": expected_schema,
    }
    assert lock_checked.locked == [True]
    api.assert_not_called()


def test_apply_from_pull_response(lock_checked, api, progress):
    api.return_value.send_request.return_value = (response_data(), None)
    expected_schema = schema_json()
    prompt = lock_checked.prompt = sentinel_prompt()
    prompt.pull(
        hash="arg-hash",
        refresh=None,
        default_to_cache=False,
        write_to_cache=False,
    )

    assert state(prompt) == {
        **SERVER_STATE,
        "_hash": "server-hash",
        "branch": "sentinelbranch",
        "output_schema": expected_schema,
    }
    assert lock_checked.locked == [True]


def run_poll(prompt, key, value, **kwargs):
    prompt._refresh_map = {key: {value: 0}}
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(prompt.poll(**kwargs))


def test_apply_from_poll_response(lock_checked, api):
    api.return_value.send_request.side_effect = [
        (response_data(), None),
        asyncio.CancelledError(),
    ]
    expected_schema = schema_json()
    prompt = lock_checked.prompt = sentinel_prompt()
    run_poll(prompt, "hash", "arg-hash", hash="arg-hash")

    assert state(prompt) == {
        **SERVER_STATE,
        "_hash": "arg-hash",
        "branch": "server-branch",
        "output_schema": expected_schema,
    }
    assert lock_checked.locked == [True]


###################################
# Requests, responses and cache keys
###################################


def request_kwargs(endpoint, url_params, **extra):
    return dict(
        method=prompt_mod.HttpMethods.GET,
        endpoint=endpoint,
        url_params=url_params,
        **extra,
    )


Endpoints = prompt_mod.Endpoints

REQUEST_CASES = [
    (
        {"label": "prod", "version": "v", "hash": "h"},
        request_kwargs(
            Endpoints.PROMPTS_LABEL_ENDPOINT, {"alias": "a", "label": "prod"}
        ),
    ),
    (
        {"version": "v", "hash": "h"},
        request_kwargs(
            Endpoints.PROMPTS_VERSION_ID_ENDPOINT,
            {"alias": "a", "version": "v"},
        ),
    ),
    (
        {"hash": "h"},
        request_kwargs(
            Endpoints.PROMPTS_COMMIT_HASH_ENDPOINT,
            {"alias": "a", "hash": "h"},
            params={"branch": "own-branch"},
        ),
    ),
    (
        {"branch": "feat"},
        request_kwargs(
            Endpoints.PROMPTS_COMMIT_HASH_ENDPOINT,
            {"alias": "a", "hash": "latest"},
            params={"branch": "feat"},
        ),
    ),
]


@pytest.mark.parametrize("kwargs, expected", REQUEST_CASES)
def test_pull_request(api, progress, kwargs, expected):
    api.return_value.send_request.return_value = (response_data(), None)
    prompt = Prompt(alias="a", branch="own-branch", confident_api_key="key")
    prompt.pull(
        refresh=None, default_to_cache=False, write_to_cache=False, **kwargs
    )
    api.assert_called_once_with(api_key="key")
    api.return_value.send_request.assert_called_once_with(**expected)


@pytest.mark.parametrize("kwargs, expected", REQUEST_CASES)
def test_poll_request(api, kwargs, expected):
    api.return_value.send_request.side_effect = asyncio.CancelledError()
    prompt = Prompt(alias="a", branch="own-branch", confident_api_key="key")
    prompt._refresh_map = {
        "label": {"prod": 0},
        "version": {"v": 0},
        "branch": {"feat": 0},
        "hash": {"h": 0},
    }
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(prompt.poll(**kwargs))
    api.assert_called_once_with(api_key="key")
    api.return_value.send_request.assert_called_once_with(**expected)


@pytest.mark.parametrize(
    "kwargs, cache_key",
    [
        ({"label": "l", "version": "v", "hash": "h", "branch": "b"}, "label"),
        ({"version": "v", "hash": "h", "branch": "b"}, "version"),
        ({"hash": "h", "branch": "b"}, "hash"),
        ({"branch": "b"}, "hash"),
        ({}, "hash"),
    ],
)
def test_pull_cache_key(monkeypatch, api, progress, kwargs, cache_key):
    writes = []
    monkeypatch.setattr(
        Prompt, "_write_to_cache", lambda self, **k: writes.append(k)
    )
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(refresh=None, default_to_cache=False, **kwargs)

    assert [w["cache_key"] for w in writes] == [cache_key]
    # pull() caches under the caller's branch, not the response's.
    assert writes[0]["branch"] == kwargs.get("branch")
    assert writes[0]["hash"] == "server-hash"


@pytest.mark.parametrize(
    "args, cache_key, cache_value",
    [
        (("v", "l", "h", "b"), "label", "l"),
        (("v", None, "h", "b"), "version", "v"),
        # A branch is registered under the branch, as poll() looks it up.
        ((None, None, "h", "b"), "branch", "b"),
        ((None, None, None, "b"), "branch", "b"),
        ((None, None, None, None), "hash", "latest"),
    ],
)
def test_create_polling_task_cache_key(
    monkeypatch, args, cache_key, cache_value
):
    polled = []

    async def fake_poll(self, *poll_args):
        polled.append(poll_args)

    monkeypatch.setattr(Prompt, "poll", fake_poll)
    prompt = Prompt(alias="a")

    async def scenario():
        await prompt.create_polling_task(*args, refresh=7)
        assert prompt._refresh_map == {cache_key: {cache_value: 7}}
        assert list(prompt._polling_tasks[cache_key]) == [cache_value]
        await asyncio.sleep(0)
        await prompt.create_polling_task(*args, refresh=None)
        assert prompt._refresh_map == {cache_key: {}}
        assert prompt._polling_tasks == {cache_key: {}}

    asyncio.run(scenario())
    assert polled == [args]


@pytest.mark.parametrize(
    "kwargs, cache_key, cache_value",
    [
        ({"label": "l", "version": "v", "branch": "b"}, "label", "l"),
        ({"version": "v", "hash": "h", "branch": "b"}, "version", "v"),
        ({"hash": "h", "branch": "b"}, "branch", "b"),
        ({"hash": "h"}, "hash", "h"),
        ({}, "hash", "latest"),
    ],
)
def test_poll_cache_key(monkeypatch, api, kwargs, cache_key, cache_value):
    writes = []
    monkeypatch.setattr(
        Prompt, "_write_to_cache", lambda self, **k: writes.append(k)
    )
    api.return_value.send_request.side_effect = [
        (response_data(), None),
        asyncio.CancelledError(),
    ]
    run_poll(Prompt(alias="a"), cache_key, cache_value, **kwargs)

    assert [w["cache_key"] for w in writes] == [cache_key]
    # poll() caches under the response's branch, not the caller's.
    assert writes[0]["branch"] == "server-branch"


###################################
# pull() flow
###################################


def test_pull_cache_hit_with_default_to_cache(api, progress):
    writer = Prompt(alias="a")
    write_entry(writer, "hash")
    prompt = Prompt(alias="a")
    prompt.pull(hash="h1", refresh=None)

    assert prompt.text_template == "Hi {name}"
    assert prompt.hash == "h1"
    assert prompt.version == "00.00.01"
    api.assert_not_called()
    assert progress == []


def test_pull_progress_output(api, progress):
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(refresh=None, default_to_cache=False)
    assert progress[0].text() == (
        "Pulling [rgb(106,0,255)]'a' (hash=latest, branch=main)"
        "[/rgb(106,0,255)] from Confident AI..."
        "[rgb(25,227,160)]Done! (Xs)"
    )


@pytest.mark.parametrize(
    "kwargs, hint",
    [({"label": "l"}, "label=l"), ({"version": "v"}, "version=v")],
)
def test_pull_progress_hint(api, progress, kwargs, hint):
    api.return_value.send_request.return_value = (response_data(), None)
    Prompt(alias="a").pull(refresh=None, default_to_cache=False, **kwargs)
    assert f"'a' ({hint})" in progress[0].text()


@pytest.mark.parametrize(
    "failure",
    [
        {"side_effect": RuntimeError("down")},
        # A malformed response is covered by the same fallback.
        {"return_value": ({"hash": "no-id"}, None)},
    ],
)
def test_pull_falls_back_to_cache(api, progress, failure):
    write_entry(Prompt(alias="a"), "hash")
    api.return_value.send_request.configure_mock(**failure)
    prompt = Prompt(alias="a")
    prompt.pull(hash="h1", refresh=None, default_to_cache=False)

    assert prompt.text_template == "Hi {name}"
    assert prompt.branch == "feat"
    assert progress[0].text().endswith("Loaded from cache! (Xs)")


def test_pull_failure_without_fallback_raises(api, progress):
    write_entry(Prompt(alias="a"), "hash")
    api.return_value.send_request.side_effect = RuntimeError("down")
    with pytest.raises(RuntimeError, match="down"):
        Prompt(alias="a").pull(
            hash="h1",
            refresh=None,
            default_to_cache=False,
            fallback_to_cache=False,
        )


def test_pull_failure_with_empty_cache_raises(api, progress):
    api.return_value.send_request.side_effect = RuntimeError("down")
    with pytest.raises(
        ValueError, match="Unable to fetch prompt and load from cache"
    ):
        Prompt(alias="a").pull(refresh=None)


def test_pull_continues_to_api_when_cached_entry_cannot_be_applied(
    monkeypatch, api, progress
):
    monkeypatch.setattr(
        Prompt, "_read_from_cache", lambda *a, **k: cached_prompt()
    )

    real = prompt_mod.construct_base_model
    calls = []

    def fail_once(schema):
        calls.append(schema)
        if len(calls) == 1:
            raise RuntimeError("bad cached schema")
        return real(schema)

    monkeypatch.setattr(prompt_mod, "construct_base_model", fail_once)
    api.return_value.send_request.return_value = (response_data(), None)
    prompt = Prompt(alias="a")
    prompt.pull(refresh=None, write_to_cache=False)
    assert prompt.text_template == "Server {name}"


@pytest.fixture
def events(monkeypatch, api, progress):
    """Record the order of pull()'s side effects."""
    log = []
    holder = SimpleNamespace(log=log, cached=None)

    def read(self, *args, **kwargs):
        log.append("read")
        return holder.cached

    def schedule(coroutine, loop):
        coroutine.close()
        log.append("schedule")

    def send_request(**kwargs):
        log.append("request")
        return response_data(), None

    def get_loop():
        log.append("loop")
        return object()

    monkeypatch.setattr(Prompt, "_read_from_cache", read)
    monkeypatch.setattr(
        Prompt, "_write_to_cache", lambda self, **k: log.append("write")
    )
    monkeypatch.setattr(prompt_mod, "_get_or_create_polling_loop", get_loop)
    monkeypatch.setattr(
        prompt_mod.asyncio, "run_coroutine_threadsafe", schedule
    )
    api.return_value.send_request.side_effect = send_request
    return holder


def test_pull_order_when_cache_is_empty(events):
    Prompt(alias="a").pull(refresh=5, write_to_cache=False)
    assert events.log == [
        "read",
        "loop",
        "schedule",
        "read",
        "request",
        "write",  # bootstraps the cache even though write_to_cache=False
    ]


def test_pull_with_refresh_leaves_writes_to_polling(events):
    events.cached = cached_prompt()
    Prompt(alias="a").pull(refresh=5, default_to_cache=False)
    assert events.log == ["read", "loop", "schedule", "request"]


def test_pull_starts_polling_before_the_default_cache_read(events):
    events.cached = cached_prompt()
    Prompt(alias="a").pull(refresh=5)
    assert events.log == ["read", "loop", "schedule", "read"]


def test_pull_reads_cache_before_checking_alias(events):
    with pytest.raises(TypeError, match="when no alias is provided"):
        Prompt().pull(refresh=5)
    assert events.log == ["read"]


###################################
# poll() error handling
###################################


def test_poll_keeps_looping_after_an_error(api):
    api.return_value.send_request.side_effect = [
        RuntimeError("down"),
        (response_data(), None),
        asyncio.CancelledError(),
    ]
    prompt = Prompt(alias="a")
    run_poll(prompt, "hash", "latest")
    assert prompt.text_template == "Server {name}"


@pytest.mark.parametrize("kwargs", [{}, {"label": "l"}])
def test_poll_rejects_an_invalid_branch_in_the_response(api, kwargs):
    api.return_value.send_request.side_effect = [
        (response_data(branch=123), None),
        asyncio.CancelledError(),
    ]
    prompt = Prompt(alias="a")
    key, value = ("label", "l") if kwargs else ("hash", "latest")
    run_poll(prompt, key, value, **kwargs)
    assert prompt.text_template is None


def test_pull_ignores_the_branch_in_the_response(api, progress):
    api.return_value.send_request.return_value = (
        response_data(branch=123),
        None,
    )
    prompt = Prompt(alias="a")
    prompt.pull(refresh=None, default_to_cache=False, write_to_cache=False)
    assert prompt.text_template == "Server {name}"
    assert prompt.branch is None


def test_poll_cancel_propagates(api):
    prompt = Prompt(alias="a")
    prompt._refresh_map = {"hash": {"latest": 3600}}

    async def scenario():
        task = asyncio.create_task(prompt.poll())
        await asyncio.sleep(0)
        task.cancel()
        await task

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(scenario())
    api.assert_not_called()


###################################
# Request bodies
###################################


def sent_body(api):
    return api.return_value.send_request.call_args_list[0].kwargs["body"]


def test_create_version_body(api):
    api.return_value.send_request.return_value = ({}, None)
    Prompt(alias="a").create_version(hash="h1")
    assert sent_body(api) == {"hash": "h1"}


def test_create_version_body_pydantic_v1_fallback(monkeypatch, api):
    class V1Model:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def dict(self, **options):
            return {**self.kwargs, **options}

    monkeypatch.setattr(prompt_mod, "PromptCreateVersion", V1Model)
    api.return_value.send_request.return_value = ({}, None)
    Prompt(alias="a").create_version(hash="h1")
    assert sent_body(api) == {
        "hash": "h1",
        "by_alias": True,
        "exclude_none": True,
    }


def test_push_body(api):
    api.return_value.send_request.side_effect = [
        ({"promptId": "pid"}, "link"),
        ({"commits": [{"id": "1", "hash": "h1", "message": "m"}]}, None),
    ]
    Prompt(alias="a", branch="feat").push(text="Hi", _verbose=False)
    assert sent_body(api) == {
        "alias": "a",
        "text": "Hi",
        "interpolationType": "FSTRING",
        "branch": "feat",
    }


def test_branch_bodies(api):
    api.return_value.send_request.return_value = ({}, "link")
    Prompt(alias="a").create_branch("feat", _verbose=False)
    assert sent_body(api) == {"branch": "feat"}

    api.reset_mock()
    Prompt(alias="a", branch="feat").update_branch("new", _verbose=False)
    assert sent_body(api) == {"name": "new"}


###################################
# Signatures
###################################


SIGNATURES = {
    "__init__": "(self, alias=None, text_template=None, messages_template=None, model_settings=None, output_type=None, output_schema=None, interpolation_type=None, confident_api_key=None, branch=None)",
    "_get_commits": "(self, branch=None)",
    "_get_versions": "(self)",
    "_load_from_cache_with_progress": "(self, progress, task_id, start_time, version=None, label=None, hash=None, branch=None)",
    "_read_from_cache": "(self, alias, hash=None, version=None, label=None, branch=None)",
    "_stop_polling": "(self)",
    "_write_to_cache": "(self, cache_key, hash, version=None, label=None, branch=None, text_template=None, messages_template=None, prompt_id=None, type=None, interpolation_type=None, model_settings=None, output_type=None, output_schema=None, tools=None)",
    "create_branch": "(self, branch, _verbose=True)",
    "create_polling_task": "(self, version, label, hash, branch, refresh=60)",
    "create_version": "(self, hash=None, _verbose=True)",
    "delete_branch": "(self, branch=None, _verbose=True)",
    "get_branches": "(self)",
    "interpolate": "(self, **kwargs)",
    "load": "(self, file_path, messages_key=None)",
    "poll": "(self, version=None, label=None, hash=None, branch=None)",
    "pull": "(self, version=None, label=None, hash=None, fallback_to_cache=True, write_to_cache=True, default_to_cache=True, refresh=60, branch=None)",
    "push": "(self, text=None, messages=None, interpolation_type=<PromptInterpolationType.FSTRING: 'FSTRING'>, model_settings=None, output_type=None, output_schema=None, tools=None, _verbose=True, branch=None)",
    "update": "(self, version=None, text=None, messages=None, interpolation_type=<PromptInterpolationType.FSTRING: 'FSTRING'>, model_settings=None, output_type=None, output_schema=None, tools=None)",
    "update_branch": "(self, name, branch=None, _verbose=True)",
}


def without_annotations(function):
    # Annotation reprs differ between Python versions, names and defaults don't.
    signature = inspect.signature(function)
    return str(
        signature.replace(
            parameters=[
                p.replace(annotation=inspect.Parameter.empty)
                for p in signature.parameters.values()
            ],
            return_annotation=inspect.Signature.empty,
        )
    )


def test_method_signatures():
    public = {
        name
        for name, member in vars(Prompt).items()
        if inspect.isfunction(member) and not name.startswith("_")
    }
    assert public <= set(SIGNATURES), "new public method on Prompt"
    assert {
        name: without_annotations(vars(Prompt)[name]) for name in SIGNATURES
    } == SIGNATURES
    assert inspect.iscoroutinefunction(Prompt.poll)
    assert inspect.iscoroutinefunction(Prompt.create_polling_task)
    for name in ("hash", "version"):
        prop = vars(Prompt)[name]
        assert isinstance(prop, property) and prop.fset is not None


def test_names_importable_from_module():
    for name in (
        "Prompt",
        "CachedPrompt",
        "CustomEncoder",
        "CACHE_FILE_NAME",
        "VERSION_CACHE_KEY",
        "HASH_CACHE_KEY",
        "BRANCH_CACHE_KEY",
        "LABEL_CACHE_KEY",
        "portalocker",
        "_get_or_create_polling_loop",
        "Api",
    ):
        assert hasattr(prompt_mod, name), name
