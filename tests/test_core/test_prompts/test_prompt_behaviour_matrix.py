"""
Differential tests: Prompt behaviour across every combination of its inputs,
compared with a recording of the behaviour before the prompt refactor.

`golden_prompt_behaviour.json` was recorded by running this file on commit
d21b698, the parent of the refactor. Running it on any later commit and getting
the same recording shows that no combination behaves differently. The
recording covers:

  pull       every combination of version, label, hash and branch
  poll       the same, with the cache key poll() itself derives
  polling    what create_polling_task() registers and whether poll() can then
             find it
  cache      which entry a lookup returns, and where a write files its entry
  push       text, messages, interpolation type and branch, from the arguments
             and from the instance
  pull flow  cache and API outcomes with every flag combination

Two cases differ on purpose, because main fixed branch-only polling after
d21b698 (create_polling_task() now registers under the branch, as poll() looks
it up). They are listed in INTENDED_CHANGES below instead of being re-recorded,
so the recording stays a record of the old behaviour.

To re-record (only ever on the commit whose behaviour should be the reference):

    PROMPT_GOLDEN_UPDATE=1 python -m pytest \
        tests/test_core/test_prompts/test_prompt_behaviour_matrix.py
"""

import asyncio
import itertools
import json
import os
import re
from pathlib import Path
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
    Tool,
)
from deepeval.prompt.prompt import Prompt

GOLDEN = Path(__file__).with_name("golden_prompt_behaviour.json")
UPDATE = os.environ.get("PROMPT_GOLDEN_UPDATE") == "1"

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
MESSAGES = [PromptMessage(role="system", content="Hi {name}")]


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
    instances = []

    def __init__(self, *args, **kwargs):
        self.tasks = []
        QuietProgress.instances.append(self)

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
    QuietProgress.instances = []
    monkeypatch.setattr(prompt_mod, "Progress", QuietProgress)
    return QuietProgress.instances


###################################
# Recording helpers
###################################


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


def name_of(value):
    return getattr(value, "name", value)


def plain(value):
    if hasattr(value, "model_dump"):
        return value.model_dump(by_alias=True, exclude_none=True, mode="json")
    if isinstance(value, list):
        return [plain(item) for item in value]
    return name_of(value)


def snapshot(prompt):
    """The parts of a Prompt a caller can observe, as plain JSON values."""
    schema = prompt.output_schema
    if isinstance(schema, type):
        schema = sorted(schema.model_json_schema().get("properties", {}))
    return {
        "alias": prompt.alias,
        "text": prompt.text_template,
        "messages": plain(prompt.messages_template),
        "type": name_of(prompt.type),
        "interpolation": name_of(prompt.interpolation_type),
        "settings": plain(prompt.model_settings),
        "output_type": name_of(prompt.output_type),
        "output_schema": schema,
        "tools": plain(prompt.tools),
        "version": prompt._version,
        "label": prompt.label,
        "hash": prompt._hash,
        "prompt_id": prompt._prompt_id,
        "branch": prompt.branch,
    }


def request_of(call):
    kwargs = dict(call.kwargs)
    return {
        key: (plain(value) if key == "body" else name_of(value))
        for key, value in kwargs.items()
    }


def disk(cache_file):
    return json.loads(cache_file.read_text()) if cache_file.exists() else None


def clear(cache_file):
    if cache_file.exists():
        cache_file.unlink()


def outcome(function):
    """Run function, returning how it ended instead of raising."""
    try:
        function()
    except BaseException as error:  # CancelledError is not an Exception
        return {"raised": type(error).__name__, "message": str(error)[:120]}
    return {"raised": None}


def label_of(combo):
    return ",".join(f"{k}={v}" for k, v in combo.items() if v) or "none"


COMBOS = [
    dict(version=v, label=l, hash=h, branch=b)
    for v, l, h, b in itertools.product(
        (None, "v"), (None, "l"), (None, "h"), (None, "b")
    )
]


def given(combo):
    return {key: value for key, value in combo.items() if value}


###################################
# The recordings
###################################


def record_pull(api, progress, cache_file):
    result = {}
    for combo in COMBOS:
        clear(cache_file)
        progress.clear()
        api.reset_mock()
        api.return_value.send_request.return_value = (response_data(), None)
        prompt = Prompt(alias="a", branch="own", confident_api_key="key")
        ended = outcome(
            lambda: prompt.pull(
                refresh=None,
                default_to_cache=False,
                write_to_cache=True,
                **given(combo),
            )
        )
        result[label_of(combo)] = {
            **ended,
            "api_key": api.call_args.kwargs if api.call_args else None,
            "requests": [
                request_of(c)
                for c in api.return_value.send_request.call_args_list
            ],
            "cache": disk(cache_file),
            "state": snapshot(prompt),
            "progress": [
                re.sub(r"\(\d+\.\d\ds\)", "(Xs)", p.tasks[0].description)
                for p in progress
            ],
        }
    return result


ALL_REFRESH_KEYS = {
    "label": {"l": 0},
    "version": {"v": 0},
    "branch": {"b": 0},
    "hash": {"h": 0, "latest": 0},
}


def record_poll(api, progress, cache_file):
    result = {}
    for combo in COMBOS:
        clear(cache_file)
        api.reset_mock()
        api.return_value.send_request.side_effect = [
            (response_data(), None),
            asyncio.CancelledError(),
        ]
        prompt = Prompt(alias="a", branch="own", confident_api_key="key")
        prompt._refresh_map = json.loads(json.dumps(ALL_REFRESH_KEYS))
        ended = outcome(lambda: asyncio.run(prompt.poll(**given(combo))))
        result[label_of(combo)] = {
            **ended,
            "requests": [
                request_of(c)
                for c in api.return_value.send_request.call_args_list
            ],
            "cache": disk(cache_file),
            "state": snapshot(prompt),
        }
    return result


def record_polling_tasks(api, progress, cache_file, monkeypatch):
    """Register a polling task the way pull() does, then let poll() run once.
    poll() looks its entry up in the map that create_polling_task() filled."""
    result = {}
    for combo in COMBOS:
        clear(cache_file)
        api.reset_mock()
        api.return_value.send_request.side_effect = [
            (response_data(), None),
            asyncio.CancelledError(),
        ]
        prompt = Prompt(alias="a", branch="own")

        async def scenario():
            ran = []

            async def no_poll(self, *args):
                ran.append(args)

            with patch.object(Prompt, "poll", no_poll):
                await prompt.create_polling_task(
                    combo["version"],
                    combo["label"],
                    combo["hash"],
                    combo["branch"],
                    refresh=7,
                )
                await asyncio.sleep(0)
            return ran

        ran = asyncio.run(scenario())
        registered = {
            key: sorted(values) for key, values in prompt._refresh_map.items()
        }
        # Make the registered intervals instant, then call the real poll()
        for values in prompt._refresh_map.values():
            for key in values:
                values[key] = 0
        ended = outcome(lambda: asyncio.run(prompt.poll(**given(combo))))
        result[label_of(combo)] = {
            "task_args": [list(a) for a in ran],
            "registered": registered,
            "poll": ended,
            "requests": len(api.return_value.send_request.call_args_list),
        }
    return result


def cache_entry(template):
    return {
        "alias": "a",
        "hash": "h",
        "version": "v",
        "label": "l",
        "branch": "b",
        "template": template,
        "messages_template": None,
        "prompt_id": "pid",
        "type": "TEXT",
        "interpolation_type": "FSTRING",
        "model_settings": None,
        "output_type": None,
        "output_schema": None,
        "tools": None,
    }


def record_cache(cache_file):
    result = {"read": {}, "write": {}}

    full = {
        "hash": {"h": cache_entry("hash")},
        "version": {"v": cache_entry("version")},
        "label": {"l": cache_entry("label")},
        "branch": {"b": cache_entry("branch")},
    }
    variants = {
        "all sections": full,
        "no hash section": {k: v for k, v in full.items() if k != "hash"},
        "hash section only": {"hash": full["hash"]},
        "branch section only": {"branch": full["branch"]},
        "empty alias": {},
    }
    for name, content in variants.items():
        cache_file.write_text(json.dumps({"a": content}))
        for combo in COMBOS:
            cached = Prompt(alias="a")._read_from_cache("a", **given(combo))
            result["read"][f"{name} | {label_of(combo)}"] = (
                cached.template if cached else None
            )

    values = {
        "hash": ("h", "v", "l", "b"),
        "no version": ("h", None, "l", "b"),
        "no label": ("h", "v", None, "b"),
        "no branch": ("h", "v", "l", None),
    }
    for cache_key, (name, args) in itertools.product(
        ("hash", "version", "label", "branch", "unknown"), values.items()
    ):
        clear(cache_file)
        hash_, version, label, branch = args
        Prompt(alias="a")._write_to_cache(
            cache_key=cache_key,
            hash=hash_,
            version=version,
            label=label,
            branch=branch,
            text_template="t",
            prompt_id="pid",
        )
        result["write"][f"{cache_key} | {name}"] = disk(cache_file)
    return result


def record_push(api):
    result = {}
    instances = {
        "bare": {},
        "text": {"text_template": "instance text"},
        "messages": {"messages_template": MESSAGES},
    }
    for (
        (instance_name, instance),
        text,
        messages,
        interpolation,
        branch,
        instance_branch,
    ) in itertools.product(
        instances.items(),
        (None, "arg text"),
        (None, MESSAGES),
        ("default", None, PromptInterpolationType.MUSTACHE),
        (None, "arg-branch"),
        (None, "own-branch"),
    ):
        api.reset_mock()
        api.return_value.send_request.side_effect = [
            ({"promptId": "pid"}, "link"),
            ({"commits": [{"id": "1", "hash": "c1", "message": "m"}]}, None),
        ]
        prompt = Prompt(
            alias="a",
            model_settings=SETTINGS,
            output_type=OutputType.TEXT,
            branch=instance_branch,
            **instance,
        )
        kwargs = {"text": text, "messages": messages, "branch": branch}
        if interpolation != "default":
            kwargs["interpolation_type"] = interpolation
        ended = outcome(lambda: prompt.push(_verbose=False, **kwargs))
        key = " | ".join(
            str(part)
            for part in (
                instance_name,
                text,
                "messages" if messages else None,
                name_of(interpolation),
                branch,
                instance_branch,
            )
        )
        result[key] = {
            **ended,
            "requests": [
                request_of(c)
                for c in api.return_value.send_request.call_args_list
            ],
            "state": snapshot(prompt),
        }
    return result


def record_pull_flow(api, progress, cache_file):
    result = {}
    for cached, api_works, default, fallback, write in itertools.product(
        (False, True), repeat=5
    ):
        clear(cache_file)
        progress.clear()
        api.reset_mock()
        if cached:
            Prompt(alias="a")._write_to_cache(
                cache_key="hash",
                hash="h",
                version="v",
                label="l",
                branch="cached-branch",
                text_template="Cached {name}",
                prompt_id="cached-pid",
                type="TEXT",
                interpolation_type="FSTRING",
            )
        if api_works:
            api.return_value.send_request.side_effect = None
            api.return_value.send_request.return_value = (response_data(), None)
        else:
            api.return_value.send_request.side_effect = RuntimeError("down")
        prompt = Prompt(alias="a", branch="own")
        before = disk(cache_file)
        ended = outcome(
            lambda: prompt.pull(
                hash="h",
                refresh=None,
                default_to_cache=default,
                fallback_to_cache=fallback,
                write_to_cache=write,
            )
        )
        key = (
            f"cached={cached} api={api_works} default={default} "
            f"fallback={fallback} write={write}"
        )
        result[key] = {
            **ended,
            "api_calls": len(api.return_value.send_request.call_args_list),
            "cache_changed": disk(cache_file) != before,
            "state": snapshot(prompt),
            "progress": [
                re.sub(r"\(\d+\.\d\ds\)", "(Xs)", p.tasks[0].description)
                for p in progress
            ],
        }
    return result


###################################
# Comparison
###################################


def dump(recordings):
    """One line per case, so that a changed case is one changed line."""
    lines = []
    for area in sorted(recordings):
        cases = [
            f"  {json.dumps(case)}: {json.dumps(value, sort_keys=True)}"
            for case, value in sorted(recordings[area].items())
        ]
        lines.append(f"{json.dumps(area)}: {{\n" + ",\n".join(cases) + "\n}")
    return "{\n" + ",\n".join(lines) + "\n}\n"


RECORDERS = {
    "pull": lambda ctx: record_pull(ctx.api, ctx.progress, ctx.cache_file),
    "poll": lambda ctx: record_poll(ctx.api, ctx.progress, ctx.cache_file),
    "polling_tasks": lambda ctx: record_polling_tasks(
        ctx.api, ctx.progress, ctx.cache_file, ctx.monkeypatch
    ),
    "cache": lambda ctx: record_cache(ctx.cache_file),
    "push": lambda ctx: record_push(ctx.api),
    "pull_flow": lambda ctx: record_pull_flow(
        ctx.api, ctx.progress, ctx.cache_file
    ),
}


# Behaviour that changed on purpose after the recording was made. Each entry
# must really differ from the recording, so a stale entry fails the test.
BRANCH_POLLING_FIXED = {
    "poll": {"message": "", "raised": "CancelledError"},
    "registered": {"branch": ["b"]},
    "requests": 2,
}
INTENDED_CHANGES = {
    "polling_tasks": {
        "branch=b": {
            **BRANCH_POLLING_FIXED,
            "task_args": [[None, None, None, "b"]],
        },
        "hash=h,branch=b": {
            **BRANCH_POLLING_FIXED,
            "task_args": [[None, None, "h", "b"]],
        },
    }
}


@pytest.fixture(scope="module")
def golden():
    if UPDATE:
        return {}
    assert GOLDEN.exists(), f"missing recording: {GOLDEN.name}"
    return json.loads(GOLDEN.read_text())


@pytest.fixture(scope="module")
def recorded():
    return {}


@pytest.mark.parametrize("area", sorted(RECORDERS))
def test_behaviour_matches_the_recording_from_before_the_refactor(
    area, golden, recorded, api, progress, cache_file, monkeypatch
):
    ctx = SimpleNamespace(
        api=api,
        progress=progress,
        cache_file=cache_file,
        monkeypatch=monkeypatch,
    )
    # A round trip through JSON gives both sides the same types
    now = json.loads(json.dumps(RECORDERS[area](ctx), sort_keys=True))
    recorded[area] = now

    if UPDATE:
        existing = json.loads(GOLDEN.read_text()) if GOLDEN.exists() else {}
        existing[area] = now
        GOLDEN.write_text(dump(existing))
        return

    assert area in golden, f"no recording for {area}"
    expected = dict(golden[area])
    for case, changed in INTENDED_CHANGES.get(area, {}).items():
        assert expected[case] != changed, f"{case!r} no longer differs"
        expected[case] = changed
    assert sorted(now) == sorted(expected), "different set of cases"
    differing = [key for key in expected if now[key] != expected[key]]
    assert not differing, (
        f"{len(differing)} of {len(expected)} cases changed; first: "
        f"{differing[0]!r}\nrecorded: {expected[differing[0]]}\n"
        f"now:      {now[differing[0]]}"
    )
