"""
Offline tests for the HumanEval harness: generated code runs in a separate,
time-limited process and is judged by actually calling the dataset's check().

No model, network, dataset download or API key is needed: a 3-task fixture
taken from the pinned dataset revision lives in fixtures/humaneval_mini.json.
Hostile samples are harmless canaries only.
"""

import contextlib
import io
import json
import os
import re
import shutil
from pathlib import Path

import pytest

from deepeval.benchmarks.human_eval import sandbox as sb
from deepeval.benchmarks.human_eval.sandbox import run_candidate

FIXTURE = Path(__file__).parent / "fixtures" / "humaneval_mini.json"
ROWS = {r["entry_point"]: r for r in json.loads(FIXTURE.read_text())["rows"]}
PACKAGE_DIR = (
    Path(__file__).resolve().parents[2]
    / "deepeval"
    / "benchmarks"
    / "human_eval"
)
CANARY = "not-a-real-secret"
FAST = 3  # seconds; keeps the timeout tests quick


def canonical(ep: str) -> str:
    """What a compliant model returns: the entry function, starting at 'def'."""
    row = ROWS[ep]
    start = row["prompt"].index(f"def {ep}(")
    return row["prompt"][start:] + row["canonical_solution"]


class FakeModel:
    def __init__(self, samples, shape="list"):
        self.samples = samples  # {entry_point: [sample, ...]}
        self.shape = shape

    def generate_samples(self, prompt, n, temperature):
        ep = next(e for e in self.samples if f"`{e}`" in prompt)
        out = list(self.samples[ep])
        return (out, 0.0) if self.shape == "tuple" else out


def make_benchmark(eps, n, **kwargs):
    pytest.importorskip("datasets")
    pytest.importorskip("pandas")
    from deepeval.benchmarks import HumanEval
    from deepeval.benchmarks.tasks import HumanEvalTask
    from deepeval.dataset import Golden

    bench = HumanEval(tasks=[HumanEvalTask(ep) for ep in eps], n=n, **kwargs)

    def offline_loader(task):
        row = ROWS[task.value]
        return Golden(input=row["prompt"], expected_output=row["test"])

    bench.load_benchmark_dataset = offline_loader
    return bench


def evaluate(bench, model, k=1):
    with contextlib.redirect_stdout(io.StringIO()):
        return bench.evaluate(model, k=k)


# --------------------------------------------------------------------------- #
# Containment, secrets, files
# --------------------------------------------------------------------------- #


def test_timeout_kills_infinite_loop_and_run_continues():
    ep = "truncate_number"
    loop = f"def {ep}(number):\n    while True:\n        pass\n"
    bench = make_benchmark([ep], n=2, timeout=FAST)
    evaluate(bench, FakeModel({ep: [loop, canonical(ep)]}))
    assert bench.outcomes[ep]["timeout"] == 1
    assert bench.outcomes[ep]["passed"] == 1


def test_timeout_reported_by_runner():
    result = run_candidate("while True:\n    pass\n", timeout=1)
    assert result.status == sb.TIMEOUT
    assert result.duration_s < 1 + 10


def test_sample_cannot_see_parent_environment(monkeypatch):
    monkeypatch.setenv("CANARY_SECRET", CANARY)
    program = (
        "import os\n"
        "assert os.environ.get('CANARY_SECRET') is None\n"
        "assert not any('not-a-real-secret' in v for v in os.environ.values())\n"
    )
    assert run_candidate(program, timeout=10).status == sb.PASSED


def test_env_allow_list_is_explicit(monkeypatch):
    monkeypatch.setenv("CANARY_SECRET", CANARY)
    program = "import os\nassert os.environ.get('ALLOWED') == 'yes'\n"
    assert run_candidate(program, env={"ALLOWED": "yes"}).status == sb.PASSED


def test_relative_file_write_is_confined_to_deleted_temp_dir(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    program = (
        "import os\n"
        "with open('marker.txt', 'w') as fh:\n"
        "    fh.write('canary')\n"
        "print(os.getcwd())\n"
    )
    result = run_candidate(program, timeout=10)
    assert result.status == sb.PASSED
    sandbox_dir = result.stdout_tail.strip().splitlines()[-1]
    assert not (tmp_path / "marker.txt").exists()
    assert os.path.realpath(sandbox_dir) != os.path.realpath(str(tmp_path))
    assert not os.path.exists(sandbox_dir)  # deleted afterwards


def test_print_flood_is_capped():
    result = run_candidate(
        "for _ in range(200000):\n    print('x' * 100)\n",
        timeout=20,
        output_limit=8 * 1024,
    )
    assert len(result.stdout_tail) <= 2000


def test_premature_successful_exit_is_not_a_pass():
    assert run_candidate("import sys\nsys.exit(0)\n").status == sb.RUNTIME_ERROR
    assert run_candidate("import os\nos._exit(0)\n").status == sb.RUNTIME_ERROR


@pytest.mark.skipif(os.name != "posix", reason="POSIX resource limits")
def test_posix_limits_are_applied():
    result = run_candidate("pass\n")
    assert {"RLIMIT_CPU", "RLIMIT_FSIZE", "RLIMIT_NOFILE"} <= set(
        result.limits_applied
    )


def test_docker_command_is_locked_down():
    argv = sb.build_docker_command("/tmp/work", "c1")
    joined = " ".join(argv)
    for flag in (
        "--network none",
        "--read-only",
        "--cap-drop ALL",
        "--security-opt no-new-privileges",
        "--pids-limit",
        "--memory",
        "--user 65534:65534",
        "-v /tmp/work:/sandbox:rw",
    ):
        assert flag in joined
    assert argv.count("-v") == 1  # the temp dir is the only mount


@pytest.mark.skipif(
    shutil.which("docker") is None, reason="docker not available"
)
def test_docker_backend_blocks_writes_outside_temp_dir():
    program = (
        "try:\n"
        "    open('/etc/marker', 'w').write('x')\n"
        "    raise SystemExit('write outside the temp dir succeeded')\n"
        "except OSError:\n"
        "    pass\n"
        "open('inside.txt', 'w').write('x')\n"
    )
    result = run_candidate(program, sandbox="docker", timeout=60)
    if result.status == sb.HARNESS_ERROR:
        pytest.skip(f"docker unusable here: {result.stderr_tail}")
    assert result.status == sb.PASSED


def test_unknown_backend_rejected():
    with pytest.raises(ValueError):
        run_candidate("pass\n", sandbox="nope")


# --------------------------------------------------------------------------- #
# Score validity
# --------------------------------------------------------------------------- #


def test_negative_control_scores_zero():
    eps = list(ROWS)
    samples = {
        ep: [f"def {ep}(*args, **kwargs):\n    return None\n"] for ep in eps
    }
    bench = make_benchmark(eps, n=1)
    result = evaluate(bench, FakeModel(samples))
    assert result.overall_accuracy == 0.0
    assert all(c == 0 for c in bench.c.values())


def test_positive_control_scores_full_marks():
    eps = list(ROWS)
    bench = make_benchmark(eps, n=1)
    result = evaluate(bench, FakeModel({ep: [canonical(ep)] for ep in eps}))
    assert result.overall_accuracy == 1.0, dict(bench.outcomes)


def test_failures_are_classified():
    ep = "truncate_number"
    samples = [
        canonical(ep),
        f"def {ep}(number):\n    return 0.0\n",  # wrong answer
        f"def {ep}(:\n",  # syntax error
        f"def {ep}(number):\n    return 1 / 0\n",  # crash
        f"def {ep}(number):\n    while True:\n        pass\n",  # hang
    ]
    bench = make_benchmark([ep], n=len(samples), timeout=FAST)
    evaluate(bench, FakeModel({ep: samples}))
    assert dict(bench.outcomes[ep]) == {
        "passed": 1,
        "assertion_failed": 1,
        "syntax_error": 1,
        "runtime_error": 1,
        "timeout": 1,
    }
    statuses = [r.status for r in bench.sample_results[ep]]
    assert statuses == [
        "passed",
        "assertion_failed",
        "syntax_error",
        "runtime_error",
        "timeout",
    ]


@pytest.mark.parametrize(
    "program",
    [
        "def fact(n):\n    return 1 if n <= 1 else n * fact(n - 1)\n\nassert fact(5) == 120\n",
        "def helper(x):\n    return x * 2\n\ndef f(x):\n    return helper(x)\n\nassert f(2) == 4\n",
        "import math\nassert math.isqrt(16) == 4\n",
        "class A:\n    def v(self):\n        return 1\n\nassert A().v() == 1\n",
    ],
    ids=["recursion", "helper", "import", "class"],
)
def test_ordinary_python_passes(program):
    assert run_candidate(program).status == sb.PASSED


def test_prompt_header_supplies_imports_and_helpers():
    # below_zero's prompt imports List; make_palindrome's defines a helper.
    for ep in ("below_zero", "make_palindrome"):
        bench = make_benchmark([ep], n=1)
        result = evaluate(bench, FakeModel({ep: [canonical(ep)]}))
        assert result.overall_accuracy == 1.0, dict(bench.outcomes[ep])


# --------------------------------------------------------------------------- #
# Sample count (U5) and score semantics
# --------------------------------------------------------------------------- #


def test_tuple_shaped_generate_samples_is_unwrapped():
    ep = "truncate_number"
    bench = make_benchmark([ep], n=2)
    result = evaluate(
        bench, FakeModel({ep: [canonical(ep)] * 2}, shape="tuple")
    )
    assert bench.c[ep] == 2
    assert result.overall_accuracy == 1.0


def test_fewer_samples_than_n_uses_returned_count():
    ep = "truncate_number"
    bad = f"def {ep}(number):\n    return 0.0\n"
    bench = make_benchmark([ep], n=4)
    with pytest.warns(UserWarning, match="returned 2 samples"):
        result = evaluate(bench, FakeModel({ep: [canonical(ep), bad]}))
    # pass@1 over the 2 samples actually returned, not over n=4
    assert result.overall_accuracy == pytest.approx(0.5)


def test_no_samples_scores_zero():
    ep = "truncate_number"
    bench = make_benchmark([ep], n=1)
    with pytest.warns(UserWarning):
        result = evaluate(bench, FakeModel({ep: []}))
    assert result.overall_accuracy == 0.0


def test_overall_score_is_mean_pass_at_k_and_old_metric_is_kept():
    a, b = "truncate_number", "below_zero"
    bad_a = f"def {a}(number):\n    return 0.0\n"
    bad_b = f"def {b}(operations):\n    return None\n"
    bench = make_benchmark([a, b], n=2)
    result = evaluate(
        bench, FakeModel({a: [canonical(a), bad_a], b: [bad_b, bad_b]})
    )
    assert result.overall_accuracy == pytest.approx(0.25)  # mean(0.5, 0.0)
    assert bench.any_pass_rate == pytest.approx(0.5)  # 1 of 2 tasks
    assert list(bench.task_scores["pass@1"]) == pytest.approx([0.5, 0.0])


def test_constructor_stays_backward_compatible():
    pytest.importorskip("datasets")
    from deepeval.benchmarks import HumanEval
    from deepeval.benchmarks.tasks import HumanEvalTask

    bench = HumanEval([HumanEvalTask.TRUNCATE_NUMBER], 10, True)
    assert bench.n == 10 and bench.verbose_mode is True
    assert bench.sandbox == "subprocess" and bench.timeout > 0
    assert 1 <= bench.max_workers <= 32
    with pytest.raises(ValueError):
        HumanEval(sandbox="nope")


# --------------------------------------------------------------------------- #
# No in-process execution of model output remains
# --------------------------------------------------------------------------- #


def test_package_has_no_exec_eval_compile_or_dunder_import():
    pattern = re.compile(r"(?<![\w.])(exec|eval|compile|__import__)\s*\(")
    offenders = []
    for path in PACKAGE_DIR.rglob("*.py"):
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            if pattern.search(line):
                offenders.append(f"{path.name}:{lineno}: {line.strip()}")
    assert offenders == []


def test_secure_exec_is_gone():
    import deepeval.benchmarks.human_eval.human_eval as he

    assert not hasattr(he, "secure_exec")
