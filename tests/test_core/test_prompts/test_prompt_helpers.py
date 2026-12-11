"""
Tests for deepeval/prompt/helpers.py: the data types and pure functions the
prompt refactor moved out of prompt.py.

These need the refactored code, so they cannot run on the commit before it.
The behaviour they describe is covered on both sides by
test_prompt_behaviour_matrix.py.
"""

import ast
import itertools
from pathlib import Path

import pytest

import deepeval.prompt.helpers as helpers
import deepeval.prompt.prompt as prompt_mod
from deepeval.prompt.helpers import (
    BRANCH_CACHE_KEY,
    HASH_CACHE_KEY,
    LABEL_CACHE_KEY,
    VERSION_CACHE_KEY,
    _cache_lookup,
    _dump_request_body,
    _resolve_cache_key,
)

VALUES = (None, "x")


def test_cache_key_names():
    assert (
        VERSION_CACHE_KEY,
        HASH_CACHE_KEY,
        BRANCH_CACHE_KEY,
        LABEL_CACHE_KEY,
    ) == ("version", "hash", "branch", "label")


###################################
# _resolve_cache_key (where an entry is filed)
###################################


@pytest.mark.parametrize(
    "label, version, hash, branch",
    list(itertools.product(VALUES, repeat=4)),
)
@pytest.mark.parametrize("use_branch", [False, True])
def test_resolve_cache_key_follows_label_version_branch_hash(
    label, version, hash, branch, use_branch
):
    if label:
        expected = ("label", "x")
    elif version:
        expected = ("version", "x")
    elif use_branch and branch:
        expected = ("branch", "x")
    else:
        expected = ("hash", hash or "latest")
    assert (
        _resolve_cache_key(label, version, hash, branch, use_branch=use_branch)
        == expected
    )


def test_resolve_cache_key_ignores_the_branch_unless_asked():
    assert _resolve_cache_key(None, None, None, "b", use_branch=False) == (
        "hash",
        "latest",
    )
    assert _resolve_cache_key(None, None, None, "b", use_branch=True) == (
        "branch",
        "b",
    )


def test_resolve_cache_key_requires_use_branch_by_keyword():
    with pytest.raises(TypeError):
        _resolve_cache_key(None, None, None, None, True)


###################################
# _cache_lookup (where an entry is read from)
###################################


@pytest.mark.parametrize(
    "hash, version, label, branch",
    list(itertools.product(VALUES, repeat=4)),
)
def test_cache_lookup_follows_hash_version_label_branch(
    hash, version, label, branch
):
    if hash:
        expected = ("hash", "hash", "x")
    elif version:
        expected = ("version", "version", "x")
    elif label:
        expected = ("label", "label", "x")
    else:
        expected = ("hash", "branch", branch)
    assert _cache_lookup(hash, version, label, branch) == expected


def test_reads_and_writes_disagree_on_precedence():
    """Writes prefer label over version over hash; reads the reverse. Kept as
    it was, and pinned here so that merging the two is a deliberate change."""
    args = dict(label="l", version="v", hash="h", branch="b")
    assert _resolve_cache_key(**args, use_branch=True)[0] == "label"
    required, _, _ = _cache_lookup("h", "v", "l", "b")
    assert required == "hash"


###################################
# _dump_request_body
###################################


class V2Model:
    def model_dump(self, **options):
        return {"v": 2, **options}


class V1Model:
    def dict(self, **options):
        return {"v": 1, **options}


def test_dump_request_body_uses_pydantic_v2_when_available():
    assert _dump_request_body(V2Model()) == {
        "v": 2,
        "by_alias": True,
        "exclude_none": True,
        "mode": "json",
    }


def test_dump_request_body_falls_back_to_pydantic_v1():
    assert _dump_request_body(V1Model()) == {
        "v": 1,
        "by_alias": True,
        "exclude_none": True,
    }


###################################
# Module structure
###################################


def test_helpers_do_not_import_the_prompt_module():
    """prompt.py imports helpers.py; the reverse would be a cycle."""
    tree = ast.parse(Path(helpers.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
        elif isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
    assert "deepeval.prompt.prompt" not in imported
    assert not any(
        name.startswith("deepeval.prompt.prompt") for name in imported
    )


@pytest.mark.parametrize(
    "name",
    [
        "CachedPrompt",
        "CustomEncoder",
        "VERSION_CACHE_KEY",
        "HASH_CACHE_KEY",
        "BRANCH_CACHE_KEY",
        "LABEL_CACHE_KEY",
        "_resolve_cache_key",
        "_cache_lookup",
        "_dump_request_body",
    ],
)
def test_prompt_module_reexports_the_helper(name):
    assert getattr(prompt_mod, name) is getattr(helpers, name)


def test_moved_classes_are_defined_in_helpers():
    assert helpers.CachedPrompt.__module__ == "deepeval.prompt.helpers"
    assert helpers.CustomEncoder.__module__ == "deepeval.prompt.helpers"
