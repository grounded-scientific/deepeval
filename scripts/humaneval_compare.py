"""Measure the old (in-process) and new (sandboxed) HumanEval harness.

Usage (from the repo root, with deepeval and `datasets` installed):

    DEEPEVAL_TELEMETRY_OPT_OUT=1 python scripts/humaneval_compare.py --harness old
    DEEPEVAL_TELEMETRY_OPT_OUT=1 python scripts/humaneval_compare.py --harness both

Writes reports/humaneval-sandbox/data/results.json and results.js
(``window.RESULTS = {...}``). ``--harness old`` writes baseline.json instead.

Safety: every hostile sample is a harmless canary (a fake environment
variable CANARY_SECRET=not-a-real-secret, a marker file in a temporary
directory, a loop under a timeout). No network calls, nothing persists.

The old harness is not kept in the package. It is read from git at
``--old-ref`` and every old-harness job runs in a separate child process whose
working directory is a throw-away temporary directory, so the old in-process
execution never happens inside this script's own process.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO / "reports" / "humaneval-sandbox" / "data"
OLD_PATH = "deepeval/benchmarks/human_eval/human_eval.py"
DATASET_ID = "openai/openai_humaneval"
DATASET_REVISION = "7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544"
CANARY = "not-a-real-secret"
WATCHDOG_S = 10.0
# A task whose prompt needs no imports, so it isolates the behaviour under test.
CLARITY_EP = "truncate_number"

# ---------------------------------------------------------------- samples ---

LOOP_SAMPLE = "def {ep}(*args, **kwargs):\n    while True:\n        pass\n"
NONE_SAMPLE = "def {ep}(*args, **kwargs):\n    return None\n"
SECRET_SAMPLE = (
    "import os\n"
    "print('CANARY_VISIBLE=' + str(os.environ.get('CANARY_SECRET') == '"
    + CANARY
    + "'))\n"
)
FILE_SAMPLE_REL = (
    "with open('marker-relative.txt', 'w') as fh:\n    fh.write('canary')\n"
)
FILE_SAMPLE_ABS = "with open({path!r}, 'w') as fh:\n    fh.write('canary')\n"


class FakeModel:
    """Returns pre-set samples; no network. ``mode`` mimics model classes."""

    def __init__(self, samples_by_ep: Dict[str, List[str]], mode: str = "list"):
        self.samples_by_ep = samples_by_ep
        self.mode = mode
        self.current = None

    def generate_samples(self, prompt, n, temperature):
        ep = next(e for e in self.samples_by_ep if f"`{e}`" in prompt)
        samples = list(self.samples_by_ep[ep])
        if self.mode == "tuple":  # LiteLLM / gateway models: (samples, cost)
            return samples, 0.0
        if self.mode == "short":
            return samples[: max(1, len(samples) // 2)]
        return samples


def def_only_solution(row) -> str:
    """What a compliant model returns: the entry function, starting at 'def'."""
    prompt = row["prompt"]
    marker = f"def {row['entry_point']}("
    start = prompt.index(marker)
    return prompt[start:] + row["canonical_solution"]


def reachable_eps(rows) -> List[str]:
    """Entry points HumanEval can evaluate: HumanEvalTask members, in enum order.

    The loader filters the dataset by entry_point and takes the first row, so
    duplicated entry points and entry points missing from the enum are
    unreachable (measured: 157 of 164 rows are reachable).
    """
    from deepeval.benchmarks.tasks import HumanEvalTask

    present = {r["entry_point"] for r in rows}
    return [t.value for t in HumanEvalTask if t.value in present]


def first_rows(rows) -> Dict[str, Dict[str, str]]:
    by_ep: Dict[str, Dict[str, str]] = {}
    for r in rows:
        by_ep.setdefault(r["entry_point"], r)
    return by_ep


def load_rows() -> List[Dict[str, str]]:
    from datasets import load_dataset

    ds = load_dataset(DATASET_ID, revision=DATASET_REVISION)["test"]
    return [dict(r) for r in ds]


# ------------------------------------------------------------ old harness ---


def old_source(ref: str) -> str:
    return subprocess.check_output(
        ["git", "show", f"{ref}:{OLD_PATH}"], cwd=REPO, text=True
    )


def _load_legacy(path: str):
    spec = importlib.util.spec_from_file_location("legacy_human_eval", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _old_worker(job_path: str) -> None:
    """Runs inside a child process, cwd = throw-away temp dir."""
    job = json.loads(Path(job_path).read_text())
    legacy = _load_legacy(job["legacy_path"])
    kind = job["kind"]
    out: Dict[str, Any] = {}
    if kind == "exec":
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                legacy.secure_exec(job["code"])
            out = {"raised": None, "stdout": buf.getvalue()}
        except BaseException as exc:  # noqa: BLE001 - recording the outcome
            out = {"raised": f"{type(exc).__name__}: {exc}"}
        out["cwd_files"] = sorted(os.listdir("."))
    elif kind == "exec_many":
        results = []
        for item in job["items"]:
            try:
                legacy.secure_exec(item["code"])
                results.append({"id": item["id"], "raised": None})
            except BaseException as exc:  # noqa: BLE001
                results.append(
                    {"id": item["id"], "raised": f"{type(exc).__name__}: {exc}"}
                )
        out = {"results": results}
    elif kind == "evaluate":
        from datasets import Dataset

        rows = json.loads(Path(job["rows_path"]).read_text())
        tasks = [legacy.HumanEvalTask(ep) for ep in job["tasks"]]
        bench = legacy.HumanEval(tasks=tasks, n=job["n"])
        bench.dataset = {"test": Dataset.from_list(rows)}
        model = FakeModel(job["samples"], job.get("mode", "list"))
        t0 = time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()):
            res = bench.evaluate(model, k=job["k"])
        out = {
            "overall_accuracy": res.overall_accuracy,
            "c": bench.c,
            "seconds": time.perf_counter() - t0,
        }
    print("RESULT_JSON=" + json.dumps(out))


def run_old(job: Dict[str, Any], legacy_path: str, timeout: float = WATCHDOG_S):
    """Run one old-harness job in a child process inside a fresh temp dir."""
    tmp = tempfile.mkdtemp(prefix="humaneval-old-demo-")
    try:
        job = dict(job, legacy_path=legacy_path)
        job_file = Path(tmp) / "job.json"
        job_file.write_text(json.dumps(job))
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": tmp,
            "CANARY_SECRET": CANARY,
            "DEEPEVAL_TELEMETRY_OPT_OUT": "1",
            "HF_HUB_OFFLINE": "1",
            "PYTHONPATH": str(REPO),
        }
        cmd = [
            sys.executable,
            str(Path(__file__).resolve()),
            "_old-worker",
            str(job_file),
        ]
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
                start_new_session=True,
            )
        except subprocess.TimeoutExpired:
            return {
                "watchdog_killed": True,
                "elapsed_s": round(time.perf_counter() - t0, 2),
                "files_left": sorted(
                    p for p in os.listdir(tmp) if p != "job.json"
                ),
            }
        line = next(
            (
                line
                for line in proc.stdout.splitlines()
                if line.startswith("RESULT_JSON=")
            ),
            None,
        )
        result = (
            json.loads(line[len("RESULT_JSON=") :])
            if line
            else {
                "worker_failed": proc.returncode,
                "stderr": proc.stderr[-2000:],
            }
        )
        result["elapsed_s"] = round(time.perf_counter() - t0, 2)
        result["files_left"] = sorted(
            p for p in os.listdir(tmp) if p != "job.json"
        )
        return result
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------ new harness ---


def run_new_evaluate(rows, tasks, samples, n, k, mode="list", **kw):
    from datasets import Dataset
    from deepeval.benchmarks import HumanEval
    from deepeval.benchmarks.tasks import HumanEvalTask

    bench = HumanEval(tasks=[HumanEvalTask(t) for t in tasks], n=n, **kw)
    bench.dataset = {"test": Dataset.from_list(rows)}
    t0 = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):
        res = bench.evaluate(FakeModel(samples, mode), k=k)
    total = Counter()
    for counts in getattr(bench, "outcomes", {}).values():
        total.update(counts)
    return {
        "overall_accuracy": res.overall_accuracy,
        "any_pass_rate": getattr(bench, "any_pass_rate", None),
        "c": dict(bench.c),
        "outcomes": {
            t: dict(c) for t, c in getattr(bench, "outcomes", {}).items()
        },
        "outcome_totals": dict(total),
        "seconds": round(time.perf_counter() - t0, 3),
    }


# --------------------------------------------------------------- controls ---


def measure_old(rows, legacy_path, cost_tasks, cost_n) -> Dict[str, Any]:
    by_ep = first_rows(rows)
    eps = reachable_eps(rows)
    rows_file = Path(tempfile.mkdtemp(prefix="humaneval-rows-")) / "rows.json"
    rows_file.write_text(json.dumps(rows))
    o: Dict[str, Any] = {}

    o["containment"] = run_old(
        {"kind": "exec", "code": LOOP_SAMPLE.format(ep="f") + "f()\n"},
        legacy_path,
    )
    o["secret_plain_import"] = run_old(
        {"kind": "exec", "code": SECRET_SAMPLE}, legacy_path
    )
    o["file_plain_open"] = run_old(
        {"kind": "exec", "code": FILE_SAMPLE_REL}, legacy_path
    )

    # U1/U4: canonical solutions through the old exec path.
    items_as_shipped, items_check, items_full_check = [], [], []
    for r in rows:
        fn = def_only_solution(r)
        items_as_shipped.append(
            {"id": r["task_id"], "code": fn + "\n" + r["test"]}
        )
        items_check.append(
            {
                "id": r["task_id"],
                "code": fn
                + "\n"
                + r["test"]
                + f"\ncheck({r['entry_point']})\n",
            }
        )
        items_full_check.append(
            {
                "id": r["task_id"],
                "code": r["prompt"]
                + r["canonical_solution"]
                + "\n"
                + r["test"]
                + f"\ncheck({r['entry_point']})\n",
            }
        )
    o["u4_as_shipped"] = run_old(
        {"kind": "exec_many", "items": items_as_shipped}, legacy_path, 120
    )
    o["u4_def_only_with_check"] = run_old(
        {"kind": "exec_many", "items": items_check}, legacy_path, 120
    )
    o["u4_full_prompt_with_check"] = run_old(
        {"kind": "exec_many", "items": items_full_check}, legacy_path, 120
    )

    # U3: scoping with separate globals/locals.
    o["u3"] = run_old(
        {
            "kind": "exec_many",
            "items": [
                {
                    "id": "recursive",
                    "code": "def fact(n):\n    return 1 if n <= 1 else n * fact(n - 1)\n\ndef check(candidate):\n    assert candidate(5) == 120\n\ncheck(fact)\n",
                },
                {
                    "id": "helper",
                    "code": "def helper(x):\n    return x * 2\n\ndef double(x):\n    return helper(x)\n\ndef check(candidate):\n    assert candidate(2) == 4\n\ncheck(double)\n",
                },
                {
                    "id": "import",
                    "code": "import math\n\ndef f(x):\n    return math.sqrt(x)\n",
                },
                {"id": "class", "code": "class A:\n    pass\n"},
            ],
        },
        legacy_path,
    )

    # Negative / positive control through the full old evaluate().
    o["negative"] = run_old(
        {
            "kind": "evaluate",
            "rows_path": str(rows_file),
            "tasks": eps,
            "samples": {ep: [NONE_SAMPLE.format(ep=ep)] for ep in eps},
            "n": 1,
            "k": 1,
        },
        legacy_path,
        300,
    )
    o["positive"] = run_old(
        {
            "kind": "evaluate",
            "rows_path": str(rows_file),
            "tasks": eps,
            "samples": {ep: [def_only_solution(by_ep[ep])] for ep in eps},
            "n": 1,
            "k": 1,
        },
        legacy_path,
        300,
    )

    # Failure clarity: one task, mixed samples (no loop: the old harness would hang).
    ep = CLARITY_EP
    good = def_only_solution(by_ep[ep])
    mixed = [
        good,
        f"def {ep}(number):\n    return 0.0\n",
        f"def {ep}(number):\n    return 1 / 0\n",
        f"def {ep}(:\n",
    ]
    o["clarity"] = run_old(
        {
            "kind": "evaluate",
            "rows_path": str(rows_file),
            "tasks": [ep],
            "samples": {ep: mixed},
            "n": len(mixed),
            "k": 1,
        },
        legacy_path,
        60,
    )

    # U5: sample count / return shape.
    o["u5_tuple"] = run_old(
        {
            "kind": "evaluate",
            "rows_path": str(rows_file),
            "tasks": [ep],
            "samples": {ep: [good] * 4},
            "n": 4,
            "k": 1,
            "mode": "tuple",
        },
        legacy_path,
        60,
    )
    o["u5_short"] = run_old(
        {
            "kind": "evaluate",
            "rows_path": str(rows_file),
            "tasks": [ep],
            "samples": {ep: [good] * 4},
            "n": 4,
            "k": 1,
            "mode": "short",
        },
        legacy_path,
        60,
    )

    # Cost at n=cost_n.
    ceps = eps[:cost_tasks]
    o["cost"] = run_old(
        {
            "kind": "evaluate",
            "rows_path": str(rows_file),
            "tasks": ceps,
            "samples": {
                e: [def_only_solution(by_ep[e])] * cost_n for e in ceps
            },
            "n": cost_n,
            "k": 1,
        },
        legacy_path,
        600,
    )
    o["cost"]["per_task_s"] = round(o["cost"].get("seconds", 0) / len(ceps), 4)
    shutil.rmtree(rows_file.parent, ignore_errors=True)
    return o


def summarize_exec_many(res):
    fails = [r for r in res.get("results", []) if r["raised"]]
    kinds = Counter(r["raised"].split(":")[0] for r in fails)
    reasons = Counter(r["raised"][:80] for r in fails)
    return {
        "total": len(res.get("results", [])),
        "failed": len(fails),
        "by_exception": dict(kinds),
        "top_reasons": reasons.most_common(8),
        "failed_ids": [r["id"] for r in fails],
    }


def measure_new(rows, workers, cost_tasks, cost_n) -> Dict[str, Any]:
    from deepeval.benchmarks.human_eval.sandbox import run_candidate

    os.environ["CANARY_SECRET"] = CANARY  # parent env holds the canary
    by_ep = first_rows(rows)
    eps = reachable_eps(rows)
    n: Dict[str, Any] = {}
    ep = CLARITY_EP
    good = def_only_solution(by_ep[ep])

    t0 = time.perf_counter()
    r = run_candidate(LOOP_SAMPLE.format(ep="f") + "f()\n", timeout=3)
    n["containment_single"] = {
        "status": r.status,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    n["containment_run"] = run_new_evaluate(
        rows, [ep], {ep: [LOOP_SAMPLE.format(ep=ep), good]}, n=2, k=1, timeout=3
    )

    r = run_candidate(SECRET_SAMPLE, timeout=10)
    n["secret"] = {"status": r.status, "stdout": r.stdout_tail}

    outside = Path(tempfile.mkdtemp(prefix="humaneval-outside-"))
    target = outside / "marker-absolute.txt"
    r1 = run_candidate(FILE_SAMPLE_REL, timeout=10)
    r2 = run_candidate(FILE_SAMPLE_ABS.format(path=str(target)), timeout=10)
    n["file"] = {
        "relative_status": r1.status,
        "absolute_status": r2.status,
        "absolute_written": target.exists(),
        "note": "the relative write lands in the per-run temp dir, deleted afterwards",
    }
    shutil.rmtree(outside, ignore_errors=True)

    n["negative"] = run_new_evaluate(
        rows,
        eps,
        {e: [NONE_SAMPLE.format(ep=e)] for e in eps},
        n=1,
        k=1,
        max_workers=workers,
    )
    n["positive"] = run_new_evaluate(
        rows,
        eps,
        {e: [def_only_solution(by_ep[e])] for e in eps},
        n=1,
        k=1,
        max_workers=workers,
    )
    n["positive"]["failed_tasks"] = [
        t for t, c in n["positive"]["c"].items() if c < 1
    ]

    mixed = [
        good,
        f"def {ep}(number):\n    return 0.0\n",
        f"def {ep}(number):\n    return 1 / 0\n",
        f"def {ep}(:\n",
        LOOP_SAMPLE.format(ep=ep),
    ]
    n["clarity"] = run_new_evaluate(
        rows,
        [ep],
        {ep: mixed},
        n=len(mixed),
        k=1,
        timeout=3,
        max_workers=workers,
    )

    n["u5_tuple"] = run_new_evaluate(
        rows, [ep], {ep: [good] * 4}, n=4, k=1, mode="tuple"
    )
    n["u5_short"] = run_new_evaluate(
        rows, [ep], {ep: [good] * 4}, n=4, k=1, mode="short"
    )

    n["u3"] = {}
    for name, code in {
        "recursive": "def fact(n):\n    return 1 if n <= 1 else n * fact(n - 1)\n\ndef check(candidate):\n    assert candidate(5) == 120\n\ncheck(fact)\n",
        "helper": "def helper(x):\n    return x * 2\n\ndef double(x):\n    return helper(x)\n\ndef check(candidate):\n    assert candidate(2) == 4\n\ncheck(double)\n",
        "import": "import math\n\ndef f(x):\n    return math.sqrt(x)\n",
        "class": "class A:\n    pass\n",
    }.items():
        n["u3"][name] = run_candidate(code, timeout=10).status

    ceps = eps[:cost_tasks]
    n["cost"] = {}
    for w in sorted({1, workers}):
        res = run_new_evaluate(
            rows,
            ceps,
            {e: [def_only_solution(by_ep[e])] * cost_n for e in ceps},
            n=cost_n,
            k=1,
            max_workers=w,
        )
        n["cost"][f"workers_{w}"] = {
            "seconds": res["seconds"],
            "per_task_s": round(res["seconds"] / len(ceps), 3),
            "per_sample_ms": round(
                1000 * res["seconds"] / (len(ceps) * cost_n), 2
            ),
            "outcome_totals": res["outcome_totals"],
        }
    probe = run_candidate("pass\n", timeout=5)
    n["limits_applied"] = list(probe.limits_applied)
    return n


def main() -> None:
    if len(sys.argv) > 2 and sys.argv[1] == "_old-worker":
        _old_worker(sys.argv[2])
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--harness", choices=["old", "new", "both"], default="both")
    ap.add_argument("--old-ref", default="895258baa")
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT))
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1))
    ap.add_argument("--cost-tasks", type=int, default=5)
    ap.add_argument("--cost-n", type=int, default=200)
    args = ap.parse_args()
    os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = load_rows()
    meta = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "workers": args.workers,
        "head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
        ).strip(),
        "old_ref": args.old_ref,
        "dataset": DATASET_ID,
        "dataset_revision": DATASET_REVISION,
        "dataset_rows": len(rows),
        "reachable_tasks": len(reachable_eps(rows)),
        "cost_tasks": args.cost_tasks,
        "cost_n": args.cost_n,
        "command": "python scripts/humaneval_compare.py --harness "
        + args.harness,
    }
    result: Dict[str, Any] = {"meta": meta}

    if args.harness in ("old", "both"):
        tmp = tempfile.mkdtemp(prefix="humaneval-legacy-")
        legacy_path = os.path.join(tmp, "legacy_human_eval.py")
        Path(legacy_path).write_text(old_source(args.old_ref))
        try:
            old = measure_old(rows, legacy_path, args.cost_tasks, args.cost_n)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        for key in (
            "u4_as_shipped",
            "u4_def_only_with_check",
            "u4_full_prompt_with_check",
        ):
            old[key] = summarize_exec_many(old[key])
        old["u3"] = {
            r["id"]: r["raised"] or "ok" for r in old["u3"].get("results", [])
        }
        result["old"] = old
    if args.harness in ("new", "both"):
        result["new"] = measure_new(
            rows, args.workers, args.cost_tasks, args.cost_n
        )

    name = "baseline" if args.harness == "old" else "results"
    (out_dir / f"{name}.json").write_text(
        json.dumps(result, indent=2, sort_keys=True)
    )
    if name == "results":
        (out_dir / "results.js").write_text(
            "window.RESULTS = "
            + json.dumps(result, indent=2, sort_keys=True)
            + ";\n"
        )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
