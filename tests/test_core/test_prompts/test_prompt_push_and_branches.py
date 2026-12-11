"""
Offline tests for Prompt.push(), create_version(), update(), the branch
methods and the hash/version properties.

Nothing here talks to Confident AI: every request goes through a mocked Api.
They pin behaviour as it is today, including quirks that look unintended, and
are written to pass on the commit before the prompt refactor as well as after.
"""

import warnings
from unittest.mock import patch

import pytest
from pydantic import BaseModel

import deepeval.prompt.prompt as prompt_mod
from deepeval.prompt.api import (
    ModelSettings,
    OutputType,
    PromptInterpolationType,
    PromptMessage,
    PromptType,
    Tool,
)
from deepeval.prompt.prompt import Prompt

Endpoints = prompt_mod.Endpoints
HttpMethods = prompt_mod.HttpMethods


class Answer(BaseModel):
    text: str


SETTINGS = ModelSettings(name="gpt", temperature=0.5)
OTHER_SETTINGS = ModelSettings(name="claude", temperature=0.1)
MESSAGES = [PromptMessage(role="system", content="Hi {name}")]
COMMIT = {"id": "1", "hash": "commit-hash", "message": "m"}


@pytest.fixture
def api():
    with patch("deepeval.prompt.prompt.Api") as mock_api:
        yield mock_api


def requests(api):
    return api.return_value.send_request.call_args_list


def push_responses(api, *, link="link", commits=(COMMIT,)):
    api.return_value.send_request.side_effect = [
        ({"promptId": "pid"}, link),
        ({"commits": list(commits)}, None),
    ]


###################################
# push(): what is sent
###################################


def test_push_sends_the_post_then_reads_commits_without_a_branch(api):
    """The commit lookup after a push ignores the branch that was pushed to."""
    push_responses(api)
    Prompt(alias="a", confident_api_key="key").push(
        text="Hi", branch="feat", _verbose=False
    )
    api.assert_called_with(api_key="key")
    post, commits = requests(api)
    assert post.kwargs["method"] == HttpMethods.POST
    assert post.kwargs["endpoint"] == Endpoints.PROMPTS_ENDPOINT
    assert post.kwargs["body"]["branch"] == "feat"
    assert commits.kwargs == dict(
        method=HttpMethods.GET,
        endpoint=Endpoints.PROMPTS_COMMITS_ENDPOINT,
        url_params={"alias": "a"},
        params=None,
    )


def test_push_body_carries_every_argument(api):
    push_responses(api)
    Prompt(alias="a").push(
        text="Hi {name}",
        interpolation_type=PromptInterpolationType.MUSTACHE,
        model_settings=SETTINGS,
        output_type=OutputType.SCHEMA,
        output_schema=Answer,
        tools=[
            Tool(
                id="t1",
                name="search",
                description="d",
                mode="STRICT",
                structured_schema=prompt_mod.construct_output_schema(Answer),
            )
        ],
        branch="feat",
        _verbose=False,
    )
    body = requests(api)[0].kwargs["body"]
    assert body["alias"] == "a"
    assert body["text"] == "Hi {name}"
    assert body["interpolationType"] == "MUSTACHE"
    assert body["modelSettings"] == {"name": "gpt", "temperature": 0.5}
    assert body["outputType"] == "SCHEMA"
    assert body["outputSchema"]["fields"][0]["name"] == "text"
    assert body["tools"][0]["name"] == "search"
    assert body["branch"] == "feat"
    assert "messages" not in body


def test_push_messages_body(api):
    push_responses(api)
    Prompt(alias="a").push(messages=MESSAGES, _verbose=False)
    body = requests(api)[0].kwargs["body"]
    assert body["messages"] == [{"role": "system", "content": "Hi {name}"}]
    assert "text" not in body


def test_push_falls_back_to_the_instance_for_unset_arguments(api):
    push_responses(api)
    prompt = Prompt(
        alias="a",
        text_template="Instance text",
        model_settings=SETTINGS,
        output_type=OutputType.TEXT,
        output_schema=Answer,
        branch="own-branch",
    )
    prompt.push(_verbose=False)
    body = requests(api)[0].kwargs["body"]
    assert body["text"] == "Instance text"
    assert body["modelSettings"] == {"name": "gpt", "temperature": 0.5}
    assert body["outputType"] == "TEXT"
    assert body["outputSchema"]["fields"][0]["name"] == "text"
    assert body["branch"] == "own-branch"


def test_push_arguments_beat_the_instance(api):
    push_responses(api)
    prompt = Prompt(
        alias="a",
        text_template="Instance text",
        model_settings=SETTINGS,
        branch="own-branch",
    )
    prompt.push(
        text="Argument text",
        model_settings=OTHER_SETTINGS,
        branch="arg-branch",
        _verbose=False,
    )
    body = requests(api)[0].kwargs["body"]
    assert body["text"] == "Argument text"
    assert body["modelSettings"] == {"name": "claude", "temperature": 0.1}
    assert body["branch"] == "arg-branch"


def test_push_an_empty_tools_list_replaces_the_instances_tools(api):
    """An explicit empty list clears tools; only None falls back."""
    tool = Tool(
        id="t1",
        name="search",
        description="d",
        mode="STRICT",
        structured_schema=prompt_mod.construct_output_schema(Answer),
    )

    def pushed(**kwargs):
        api.reset_mock()
        push_responses(api)
        prompt = Prompt(alias="a")
        prompt.tools = [tool]
        prompt.push(text="Hi", _verbose=False, **kwargs)
        return requests(api)[0].kwargs["body"].get("tools"), prompt.tools

    assert pushed(tools=[]) == ([], [])
    body_tools, kept = pushed(tools=None)
    assert [t["name"] for t in body_tools] == ["search"]
    assert kept == [tool]


def test_push_default_interpolation_type_overrides_the_instance(api):
    """push() defaults to FSTRING, so the instance's type is used only when
    None is passed explicitly."""

    def pushed_type(**kwargs):
        # A fresh instance each time: a successful push rewrites the instance.
        api.reset_mock()
        push_responses(api)
        Prompt(
            alias="a", interpolation_type=PromptInterpolationType.MUSTACHE
        ).push(text="Hi", _verbose=False, **kwargs)
        return requests(api)[0].kwargs["body"]["interpolationType"]

    assert pushed_type() == "FSTRING"
    assert pushed_type(interpolation_type=None) == "MUSTACHE"


###################################
# push(): state after a successful push
###################################


def test_push_text_updates_the_instance(api):
    push_responses(api)
    prompt = Prompt(alias="a")
    prompt.push(
        text="Hi {name}",
        interpolation_type=PromptInterpolationType.MUSTACHE,
        model_settings=SETTINGS,
        output_type=OutputType.SCHEMA,
        output_schema=Answer,
        _verbose=False,
    )
    assert prompt._prompt_id == "pid"
    assert prompt._hash == "commit-hash"
    assert prompt.hash == "commit-hash"
    assert prompt.text_template == "Hi {name}"
    assert prompt.messages_template is None
    assert prompt.type == PromptType.TEXT
    assert prompt.interpolation_type == PromptInterpolationType.MUSTACHE
    assert prompt.model_settings == SETTINGS
    assert prompt.output_type == OutputType.SCHEMA
    assert prompt.output_schema is Answer


def test_push_messages_updates_the_instance(api):
    push_responses(api)
    prompt = Prompt(alias="a")
    prompt.push(messages=MESSAGES, _verbose=False)
    assert prompt.messages_template == MESSAGES
    assert prompt.text_template is None
    assert prompt.type == PromptType.LIST
    assert prompt.interpolation_type == PromptInterpolationType.FSTRING


def test_push_keeps_instance_values_that_were_not_passed(api):
    push_responses(api)
    prompt = Prompt(
        alias="a",
        model_settings=SETTINGS,
        output_type=OutputType.TEXT,
        output_schema=Answer,
    )
    prompt.push(text="Hi", _verbose=False)
    assert prompt.model_settings == SETTINGS
    assert prompt.output_type == OutputType.TEXT
    assert prompt.output_schema is Answer


def test_push_does_not_change_the_branch_of_the_instance(api):
    push_responses(api)
    prompt = Prompt(alias="a", branch="own")
    prompt.push(text="Hi", branch="other", _verbose=False)
    assert prompt.branch == "own"


###################################
# push(): nothing is applied
###################################


def untouched(prompt):
    return (
        prompt._prompt_id,
        prompt._hash,
        prompt.text_template,
        prompt.messages_template,
        prompt.type,
    )


def test_push_without_a_link_leaves_the_instance_alone(api, capsys):
    push_responses(api, link=None)
    prompt = Prompt(alias="a")
    prompt.push(text="Hi")
    assert untouched(prompt) == (None, None, None, None, None)
    assert "successfully pushed" not in capsys.readouterr().out


def test_push_without_commits_leaves_the_instance_alone(api, capsys):
    push_responses(api, commits=())
    prompt = Prompt(alias="a")
    prompt.push(text="Hi")
    assert untouched(prompt) == (None, None, None, None, None)
    assert "successfully pushed" not in capsys.readouterr().out


###################################
# push(): output and validation
###################################


def test_push_prints_the_link_only_when_verbose(api, capsys):
    push_responses(api, link="https://example.test/p")
    Prompt(alias="a").push(text="Hi")
    printed = capsys.readouterr().out
    assert "Prompt successfully pushed to Confident AI" in printed
    assert "https://example.test/p" in printed

    push_responses(api, link="https://example.test/p")
    Prompt(alias="a").push(text="Hi", _verbose=False)
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("alias", [None, "", "   "])
def test_push_requires_an_alias(api, alias):
    with pytest.raises(ValueError, match="alias is not set or is empty"):
        Prompt(alias=alias).push(text="Hi")
    api.assert_not_called()


def test_push_requires_text_or_messages(api):
    with pytest.raises(
        ValueError, match="Either text or messages must be provided"
    ):
        Prompt(alias="a").push()
    api.assert_not_called()


@pytest.mark.parametrize(
    "instance, kwargs",
    [
        ({}, {"text": "Hi", "messages": MESSAGES}),
        ({"text_template": "Instance"}, {"messages": MESSAGES}),
        ({"messages_template": MESSAGES}, {"text": "Hi"}),
    ],
)
def test_push_rejects_text_and_messages_together(api, instance, kwargs):
    with pytest.raises(
        ValueError, match="Only one of text or messages can be provided"
    ):
        Prompt(alias="a", **instance).push(**kwargs)
    api.assert_not_called()


def test_push_api_failure_propagates_and_changes_nothing(api):
    api.return_value.send_request.side_effect = RuntimeError("down")
    prompt = Prompt(alias="a")
    with pytest.raises(RuntimeError, match="down"):
        prompt.push(text="Hi", _verbose=False)
    assert untouched(prompt) == (None, None, None, None, None)


###################################
# update() is a deprecated wrapper
###################################


def test_update_warns_and_delegates_to_push(monkeypatch):
    calls = []
    monkeypatch.setattr(
        Prompt, "push", lambda self, **kwargs: calls.append(kwargs) or "done"
    )
    with pytest.warns(DeprecationWarning, match="update\\(\\) method"):
        result = Prompt(alias="a").update(
            version="ignored",
            text="Hi",
            model_settings=SETTINGS,
        )
    assert result == "done"
    assert calls == [
        dict(
            text="Hi",
            messages=None,
            interpolation_type=PromptInterpolationType.FSTRING,
            model_settings=SETTINGS,
            output_type=None,
            output_schema=None,
            tools=None,
            _verbose=True,
        )
    ]


###################################
# create_version()
###################################


def test_create_version_applies_version_and_hash(api, capsys):
    api.return_value.send_request.return_value = (
        {"version": "00.00.02", "hash": "h2"},
        None,
    )
    prompt = Prompt(alias="a", confident_api_key="key")
    assert prompt.create_version(hash="h1") == "00.00.02"
    assert (prompt._version, prompt._hash) == ("00.00.02", "h2")
    assert prompt.version == "00.00.02"
    call = requests(api)[0]
    assert call.kwargs["method"] == HttpMethods.POST
    assert call.kwargs["endpoint"] == Endpoints.PROMPTS_VERSIONS_ENDPOINT
    assert call.kwargs["url_params"] == {"alias": "a"}
    assert call.kwargs["body"] == {"hash": "h1"}
    assert "00.00.02" in capsys.readouterr().out


def test_create_version_without_a_hash_sends_an_empty_body(api):
    api.return_value.send_request.return_value = ({}, None)
    Prompt(alias="a").create_version(_verbose=False)
    assert requests(api)[0].kwargs["body"] == {}


@pytest.mark.parametrize("data", [{}, {"version": "00.00.02"}, {"hash": "h2"}])
def test_create_version_with_an_incomplete_response_changes_nothing(
    api, capsys, data
):
    api.return_value.send_request.return_value = (data, None)
    prompt = Prompt(alias="a")
    assert prompt.create_version() == data.get("version")
    assert (prompt._version, prompt._hash) == (None, None)
    assert capsys.readouterr().out == ""


def test_create_version_requires_an_alias(api):
    with pytest.raises(ValueError, match="alias is not set"):
        Prompt().create_version()
    api.assert_not_called()


###################################
# Branch methods
###################################


def test_get_branches(api):
    api.return_value.send_request.return_value = (
        {"branches": [{"id": "1", "name": "main"}, {"id": "2", "name": "f"}]},
        None,
    )
    branches = Prompt(alias="a").get_branches()
    assert [(b.id, b.name) for b in branches] == [("1", "main"), ("2", "f")]
    assert requests(api)[0].kwargs == dict(
        method=HttpMethods.GET,
        endpoint=Endpoints.PROMPTS_BRANCHES_ENDPOINT,
        url_params={"alias": "a"},
    )


def test_create_branch_tracks_the_new_branch(api, capsys):
    api.return_value.send_request.return_value = ({}, "https://x.test/b")
    prompt = Prompt(alias="a", branch="old")
    prompt.create_branch("feat")
    assert prompt.branch == "feat"
    call = requests(api)[0]
    assert call.kwargs["method"] == HttpMethods.POST
    assert call.kwargs["endpoint"] == Endpoints.PROMPTS_BRANCHES_ENDPOINT
    assert call.kwargs["body"] == {"branch": "feat"}
    assert "'feat' successfully created" in capsys.readouterr().out


def test_update_branch_renames_the_tracked_branch(api, capsys):
    api.return_value.send_request.return_value = ({}, None)
    prompt = Prompt(alias="a", branch="feat")
    prompt.update_branch("renamed")
    assert prompt.branch == "renamed"
    call = requests(api)[0]
    assert call.kwargs["method"] == HttpMethods.PUT
    assert call.kwargs["endpoint"] == Endpoints.PROMPTS_BRANCH_ENDPOINT
    assert call.kwargs["url_params"] == {"alias": "a", "name": "feat"}
    assert call.kwargs["body"] == {"name": "renamed"}
    assert "renamed branch 'feat' to 'renamed'" in capsys.readouterr().out


def test_update_branch_of_another_branch_keeps_tracking(api):
    api.return_value.send_request.return_value = ({}, None)
    prompt = Prompt(alias="a", branch="own")
    prompt.update_branch("renamed", branch="other", _verbose=False)
    assert prompt.branch == "own"
    assert requests(api)[0].kwargs["url_params"]["name"] == "other"


def test_delete_branch_falls_back_to_main_when_tracked(api, capsys):
    api.return_value.send_request.return_value = ({}, None)
    prompt = Prompt(alias="a", branch="feat")
    prompt.delete_branch()
    assert prompt.branch == "main"
    call = requests(api)[0]
    assert call.kwargs["method"] == HttpMethods.DELETE
    assert call.kwargs["url_params"] == {"alias": "a", "name": "feat"}
    assert "deleted branch 'feat'" in capsys.readouterr().out


def test_delete_branch_of_another_branch_keeps_tracking(api):
    api.return_value.send_request.return_value = ({}, None)
    prompt = Prompt(alias="a", branch="own")
    prompt.delete_branch(branch="other", _verbose=False)
    assert prompt.branch == "own"


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda p: p.update_branch("x"), "Cannot update the name of the main"),
        (
            lambda p: p.update_branch("x", branch="main"),
            "Cannot update the name of the main",
        ),
        (lambda p: p.delete_branch(), "Cannot delete the main branch"),
        (
            lambda p: p.delete_branch(branch="main"),
            "Cannot delete the main branch",
        ),
    ],
)
def test_the_main_branch_cannot_be_renamed_or_deleted(api, call, message):
    with pytest.raises(ValueError, match=message):
        call(Prompt(alias="a", branch="main"))
    api.assert_not_called()


@pytest.mark.parametrize(
    "call",
    [
        lambda p: p.get_branches(),
        lambda p: p.create_branch("x"),
        lambda p: p.update_branch("x"),
        lambda p: p.delete_branch("x"),
    ],
)
def test_branch_methods_require_an_alias(api, call):
    with pytest.raises(ValueError, match="alias is not set"):
        call(Prompt())
    api.assert_not_called()


###################################
# hash / version properties and lookups
###################################


def test_hash_property_prefers_the_stored_hash(api):
    prompt = Prompt(alias="a")
    prompt.hash = "stored"
    assert prompt.hash == "stored"
    api.assert_not_called()


@pytest.mark.parametrize("stored", [None, "latest"])
def test_hash_property_asks_for_the_latest_commit(api, stored):
    api.return_value.send_request.return_value = (
        {"commits": [COMMIT, {"id": "2", "hash": "older", "message": "m"}]},
        None,
    )
    prompt = Prompt(alias="a")
    prompt.hash = stored
    assert prompt.hash == "commit-hash"


def test_hash_property_without_commits_is_latest(api):
    api.return_value.send_request.return_value = ({"commits": []}, None)
    assert Prompt(alias="a").hash == "latest"


def test_version_property_hides_latest():
    prompt = Prompt(alias="a")
    assert prompt.version is None
    prompt.version = "latest"
    assert prompt.version is None
    prompt.version = "00.00.03"
    assert prompt.version == "00.00.03"


def test_get_commits_sends_the_branch_only_when_given(api):
    api.return_value.send_request.return_value = ({"commits": []}, None)
    prompt = Prompt(alias="a")
    prompt._get_commits()
    prompt._get_commits(branch="feat")
    assert [c.kwargs["params"] for c in requests(api)] == [
        None,
        {"branch": "feat"},
    ]


def test_get_versions_prefers_text_versions(api):
    api.return_value.send_request.return_value = (
        {
            "textVersions": [{"id": "1", "version": "00.00.01"}],
            "messagesVersions": [{"id": "2", "version": "00.00.09"}],
        },
        None,
    )
    versions = Prompt(alias="a")._get_versions()
    assert [v.version for v in versions] == ["00.00.01"]


@pytest.mark.parametrize(
    "call",
    [lambda p: p._get_versions(), lambda p: p._get_commits()],
)
def test_lookups_require_an_alias(api, call):
    with pytest.raises(ValueError, match="alias is not set"):
        call(Prompt())
    api.assert_not_called()


def test_no_deprecation_warning_for_push(api):
    push_responses(api)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        Prompt(alias="a").push(text="Hi", _verbose=False)
