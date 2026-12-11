"""
Data types and pure helpers used by deepeval.prompt.prompt.

The public names are re-exported from deepeval.prompt.prompt. Import them from
there.
"""

import json
from enum import Enum
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel

from deepeval.prompt.api import (
    ModelSettings,
    OutputSchema,
    OutputType,
    PromptInterpolationType,
    PromptMessage,
    PromptType,
    Tool,
)
from deepeval.utils import make_model_config

VERSION_CACHE_KEY = "version"
HASH_CACHE_KEY = "hash"
BRANCH_CACHE_KEY = "branch"
LABEL_CACHE_KEY = "label"


class CustomEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Enum):
            return obj.value
        elif isinstance(obj, BaseModel):
            return obj.model_dump(by_alias=True, exclude_none=True)
        return json.JSONEncoder.default(self, obj)


class CachedPrompt(BaseModel):
    model_config = make_model_config(use_enum_values=True)

    alias: str
    hash: str
    version: Optional[str]
    label: Optional[str] = None
    branch: Optional[str] = None
    template: Optional[str]
    messages_template: Optional[List[PromptMessage]]
    prompt_id: str
    type: PromptType
    interpolation_type: PromptInterpolationType
    model_settings: Optional[ModelSettings]
    output_type: Optional[OutputType]
    output_schema: Optional[OutputSchema]
    tools: Optional[List[Tool]] = None


def _dump_request_body(model: BaseModel) -> Dict:
    try:
        return model.model_dump(by_alias=True, exclude_none=True, mode="json")
    except AttributeError:
        # Pydantic version below 2.0
        return model.dict(by_alias=True, exclude_none=True)


def _resolve_cache_key(
    label: Optional[str],
    version: Optional[str],
    hash: Optional[str],
    branch: Optional[str],
    *,
    use_branch: bool,
) -> Tuple[str, str]:
    """
    Return the (cache_key, cache_value) a prompt is written, or polled, under.
    Polling files prompts under their branch (use_branch=True), and so must
    the task registered for it; pull() does not (use_branch=False).
    """
    if label:
        return LABEL_CACHE_KEY, label
    if version:
        return VERSION_CACHE_KEY, version
    if use_branch and branch:
        return BRANCH_CACHE_KEY, branch
    return HASH_CACHE_KEY, hash or "latest"


def _cache_lookup(
    hash: Optional[str],
    version: Optional[str],
    label: Optional[str],
    branch: Optional[str],
) -> Tuple[str, str, Optional[str]]:
    """
    Return (required_section, section, key) for reading a cached prompt.
    Reads prefer hash over version over label, unlike _resolve_cache_key.
    """
    if hash:
        return HASH_CACHE_KEY, HASH_CACHE_KEY, hash
    if version:
        return VERSION_CACHE_KEY, VERSION_CACHE_KEY, version
    if label:
        return LABEL_CACHE_KEY, LABEL_CACHE_KEY, label
    # Branch lookups require the *hash* section to exist. This looks like a
    # bug, and is kept so that behaviour does not change.
    return HASH_CACHE_KEY, BRANCH_CACHE_KEY, branch
