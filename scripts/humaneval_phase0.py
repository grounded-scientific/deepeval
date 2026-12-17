"""Phase 0 checks for the HumanEval report (U1, U2, U6, U7 and dataset facts).

    python scripts/humaneval_phase0.py

Writes reports/humaneval-sandbox/data/phase0.json. U3, U4 and U5 are measured
by scripts/humaneval_compare.py because they need the old harness.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "reports" / "humaneval-sandbox" / "data" / "phase0.json"
DATASET_ID = "openai/openai_humaneval"
DATASET_REVISION = "7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544"
# The questions are about the code BEFORE the fix, so searches run at this ref.
BASE_REF = "895258baa"


def git_grep(pattern: str, *paths: str) -> list:
    proc = subprocess.run(
        ["git", "grep", "-n", "-E", pattern, BASE_REF, "--", *paths],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    prefix = BASE_REF + ":"
    return [
        line[len(prefix) :] if line.startswith(prefix) else line
        for line in proc.stdout.splitlines()
        if line
    ]


def main() -> None:
    from datasets import load_dataset
    from deepeval.benchmarks.tasks import HumanEvalTask

    rows = [
        dict(r)
        for r in load_dataset(DATASET_ID, revision=DATASET_REVISION)["test"]
    ]
    eps = [r["entry_point"] for r in rows]
    enum_values = {t.value for t in HumanEvalTask}
    header_lines = Counter(
        line
        for r in rows
        for line in r["prompt"].splitlines()
        if re.match(r"^(from|import) ", line)
    )
    result = {
        "command": "python scripts/humaneval_phase0.py",
        "searched_ref": BASE_REF,
        "dataset": {
            "id": DATASET_ID,
            "revision": DATASET_REVISION,
            "rows": len(rows),
            "unique_entry_points": len(set(eps)),
            "duplicated_entry_points": sorted(
                e for e, c in Counter(eps).items() if c > 1
            ),
            "enum_members": len(HumanEvalTask),
            "entry_points_missing_from_enum": sorted(set(eps) - enum_values),
        },
        "u1": {
            "tests_defining_check": sum(
                "def check(candidate)" in r["test"] for r in rows
            ),
            "tests_calling_check": sum(
                bool(re.search(r"^\s*check\(", r["test"], re.M)) for r in rows
            ),
            "sample_test_text": rows[2]["test"],
            "repo_calls_appending_check": git_grep(
                r"check\(", "deepeval/benchmarks/human_eval/"
            ),
        },
        "u2": {
            "prompts_with_import_lines": sum(
                bool(re.search(r"^(from|import) ", r["prompt"], re.M))
                for r in rows
            ),
            "import_lines": header_lines.most_common(),
            "prompts_with_helper_functions": [
                r["task_id"]
                for r in rows
                if len(re.findall(r"^def ", r["prompt"], re.M)) > 1
            ],
        },
        "u6": {
            "tests": git_grep(r"HumanEval|human_eval", "tests/"),
            "docs": sorted(
                {
                    hit.split(":")[0]
                    for hit in git_grep(
                        r"HumanEval|human_eval", "docs/content/"
                    )
                }
            ),
        },
        "u7": {
            "importers": git_grep(
                r"human_eval|HumanEval|secure_exec",
                "*.py",
                ":!deepeval/benchmarks/human_eval/",
            ),
            "secure_exec_references": git_grep(r"secure_exec", "*.py"),
        },
        "u5_generate_samples": git_grep(
            r"def generate_samples|-> (list\[str\]|Tuple\[List\[str\])",
            "deepeval/models/",
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
