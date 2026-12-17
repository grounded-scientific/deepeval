import os
import warnings
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional, Dict

from deepeval.dataset import Golden
from deepeval.benchmarks.base_benchmark import (
    DeepEvalBaseBenchmark,
    DeepEvalBaseBenchmarkResult,
)
from deepeval.models import DeepEvalBaseLLM
from deepeval.benchmarks.human_eval.task import HumanEvalTask
from deepeval.benchmarks.human_eval.template import HumanEvalTemplate
from deepeval.benchmarks.human_eval.sandbox import (
    DEFAULT_TIMEOUT,
    SANDBOX_BACKENDS,
    CandidateResult,
    run_candidate,
)
from deepeval.telemetry import capture_benchmark_run


# Pinned revision of the HuggingFace dataset. The dataset's test text is
# pasted into the program that is run, so it is treated as untrusted input:
# pinning stops a changed upstream dataset from silently changing what runs.
DATASET_ID = "openai/openai_humaneval"
DATASET_REVISION = "7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544"

_MAX_WORKERS_CAP = 32


def _prompt_header(prompt: str, entry_point: str) -> str:
    """Return the part of the dataset prompt that precedes the entry function.

    This holds the imports (e.g. ``from typing import List``) and any helper
    functions the task relies on. The model is told to output only the
    function, so without this header annotations such as ``List[int]`` fail
    with ``NameError`` before any test runs.
    """
    marker = f"def {entry_point}("
    idx = prompt.find(marker)
    if idx == -1:
        return "\n".join(
            line
            for line in prompt.splitlines()
            if line.startswith(("import ", "from "))
        )
    return prompt[:idx]


def build_program(
    prompt: str, completion: str, test: str, entry_point: str
) -> str:
    """Assemble the program that is judged for one sample.

    header from the prompt + the model's function + the dataset's test text +
    an explicit ``check(<entry_point>)`` call. The dataset's test text only
    defines ``check``; without the call no test would run.
    """
    completion = completion if isinstance(completion, str) else ""
    return (
        _prompt_header(prompt, entry_point).rstrip()
        + "\n\n"
        + completion
        + "\n\n"
        + test
        + f"\n\ncheck({entry_point})\n"
    )


def _normalise_samples(samples) -> list:
    """Accept both return shapes of ``generate_samples``.

    Some model classes return a list of strings, others ``(list, cost)``.
    """
    if (
        isinstance(samples, tuple)
        and len(samples) == 2
        and isinstance(samples[0], (list, tuple))
        and (samples[1] is None or isinstance(samples[1], (int, float)))
    ):
        samples = samples[0]
    return list(samples or [])


class HumanEval(DeepEvalBaseBenchmark):
    def __init__(
        self,
        tasks: List[HumanEvalTask] = None,
        n: int = 200,
        verbose_mode: bool = False,
        *,
        timeout: float = DEFAULT_TIMEOUT,
        max_workers: Optional[int] = None,
        sandbox: str = "subprocess",
        **kwargs,
    ):
        """
        Args:
            tasks, n, verbose_mode: unchanged.
            timeout: wall-clock seconds each sample may run before it is
                killed and counted as ``timeout``.
            max_workers: samples run in parallel (default
                ``min(8, cpu_count)``, capped at 32).
            sandbox: ``"subprocess"`` (default) runs each sample in its own
                short-lived Python process with an empty environment, a
                temporary working directory, a timeout and (on POSIX)
                resource limits. It is NOT a complete security boundary: the
                process runs as your OS user and can read files you can read.
                ``"docker"`` runs each sample in a locked-down container and
                is recommended for models you do not trust.
        """
        from deepeval.scorer import Scorer
        import pandas as pd

        super().__init__(**kwargs)
        self.tasks: List[HumanEvalTask] = (
            list(HumanEvalTask) if tasks is None else tasks
        )
        self.scorer = Scorer()
        self.temperature = 0.8
        self.n = n
        self.c = {}
        self.functions = {}
        self.predictions: Optional[pd.DataFrame] = None
        self.task_scores: Optional[pd.DataFrame] = None
        self.overall_score: Optional[float] = None
        # Share of tasks with a non-zero pass@k. This was reported as
        # overall_accuracy before the headline became the mean pass@k; it is
        # kept here for comparison and is NOT comparable with overall_score.
        self.any_pass_rate: Optional[float] = None
        self.verbose_mode: bool = verbose_mode
        if sandbox not in SANDBOX_BACKENDS:
            raise ValueError(
                f"sandbox must be one of {SANDBOX_BACKENDS}, got {sandbox!r}"
            )
        if timeout is None or timeout <= 0:
            raise ValueError("timeout must be a positive number of seconds")
        self.timeout = float(timeout)
        self.sandbox = sandbox
        default_workers = min(8, os.cpu_count() or 1)
        self.max_workers = max(
            1, min(_MAX_WORKERS_CAP, max_workers or default_workers)
        )
        # Per task: how many samples ended in each status
        # (passed, assertion_failed, timeout, runtime_error, syntax_error,
        # harness_error), and the per-sample results.
        self.outcomes: Dict[str, Counter] = {}
        self.sample_results: Dict[str, List[CandidateResult]] = {}

    def evaluate(
        self, model: DeepEvalBaseLLM, *args, k: int = 1, **kwargs
    ) -> DeepEvalBaseBenchmarkResult:
        import pandas as pd

        with capture_benchmark_run("HumanEval", len(self.tasks)):
            assert self.n >= k
            overall_correct_predictions = 0
            overall_total_predictions = 0
            predictions_row = []
            scores_row = []
            pass_at_k_scores = []

            for task in self.tasks:
                golden: Golden = self.load_benchmark_dataset(task)
                task_correct = 0
                overall_total_predictions += 1

                # Calculate task accuracy
                prediction, score = self.predict(
                    model, task, golden, k
                ).values()
                pass_at_k_scores.append(float(score))
                if score:
                    task_correct = 1
                    overall_correct_predictions += 1
                predictions_row.append(
                    (
                        task.value,
                        golden.input,
                        prediction,
                        task_correct,
                        golden.expected_output,
                        score,
                    )
                )
                if self.verbose_mode:
                    self.print_verbose_logs(
                        task.value, golden.input, prediction, score
                    )
                print(
                    f"HumanEval Task Accuracy (task={task.value}): {task_correct}"
                )
                scores_row.append((task.value, task_correct, float(score)))

            # Headline: mean pass@k across tasks (the standard HumanEval
            # metric). The old headline, the share of tasks with any
            # success, stays available as any_pass_rate.
            self.any_pass_rate = (
                overall_correct_predictions / overall_total_predictions
            )
            overall_accuracy = sum(pass_at_k_scores) / len(pass_at_k_scores)
            print(f"Overall HumanEval pass@{k}: {overall_accuracy}")
            print(
                f"Share of tasks with any passing sample: {self.any_pass_rate}"
            )

            # Create a DataFrame from task_results_data
            # Columns: 'Task', 'Input', 'Prediction', 'Score'
            self.predictions = pd.DataFrame(
                predictions_row,
                columns=[
                    "Task",
                    "Input",
                    "Prediction",
                    "Correct",
                    "Expected Output",
                    "Score",
                ],
            )
            self.task_scores = pd.DataFrame(
                scores_row, columns=["Task", "Score", f"pass@{k}"]
            )
            self.overall_score = overall_accuracy

            return DeepEvalBaseBenchmarkResult(
                overall_accuracy=overall_accuracy
            )

    def predict(
        self,
        model: DeepEvalBaseLLM,
        task: HumanEvalTask,
        golden: Golden,
        k: int,
    ) -> Dict:

        # functional correctness
        c = self.c.get(task.value, None)
        functions = self.functions.get(task.value, None)
        if c is None:
            # Define prompt template
            prompt: dict = HumanEvalTemplate.generate_output(
                input=golden.input,
                task=task,
            )
            functions = _normalise_samples(
                model.generate_samples(
                    prompt=prompt, n=self.n, temperature=self.temperature
                )
            )
            if len(functions) != self.n:
                warnings.warn(
                    f"HumanEval task {task.value}: model returned "
                    f"{len(functions)} samples, expected n={self.n}; pass@k "
                    "uses the number actually returned.",
                    stacklevel=2,
                )
            results = self._run_samples(task, golden, functions)
            c = sum(1 for r in results if r.passed)
            self.c[task.value] = c
            self.functions[task.value] = functions
            self.outcomes[task.value] = Counter(r.status for r in results)
            self.sample_results[task.value] = results

        # Define Metric: pass@k over the samples actually evaluated.
        n_eff = len(functions)
        if n_eff == 0:
            score = 0.0
        else:
            score = self.scorer.pass_at_k(n_eff, c, min(k, n_eff))
        return {"prediction": functions, "score": score}

    def _run_samples(
        self, task: HumanEvalTask, golden: Golden, functions: List[str]
    ) -> List[CandidateResult]:
        programs = [
            build_program(
                golden.input, function, golden.expected_output, task.value
            )
            for function in functions
        ]
        if not programs:
            return []

        def run(program: str) -> CandidateResult:
            return run_candidate(
                program, timeout=self.timeout, sandbox=self.sandbox
            )

        workers = min(self.max_workers, len(programs))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            return list(pool.map(run, programs))

    def load_benchmark_dataset(self, task: HumanEvalTask) -> List[Golden]:
        from datasets import load_dataset

        # Cache
        if self.dataset:
            dataset = self.dataset
        else:
            dataset = load_dataset(DATASET_ID, revision=DATASET_REVISION)
            self.dataset = dataset

        # Filter tasks
        test_set = dataset["test"].filter(
            lambda data: data["entry_point"] == task.value
        )[0]
        # Construct test set
        golden = Golden(
            input=test_set["prompt"], expected_output=test_set["test"]
        )
        return golden

    def print_verbose_logs(
        self, task_value: str, input: str, prediction: str, score: int
    ) -> str:
        steps = [
            f"Input:\n{input}",
            f"Score: {score}\nPrediction: {prediction}",
        ]
        verbose_logs = ""
        for i in range(len(steps) - 1):
            verbose_logs += steps[i]

            # don't add new line for penultimate step
            if i < len(steps) - 2:
                verbose_logs += " \n \n"

        if self.verbose_mode:
            print("*" * 50)
            print(f"Task = {task_value}")
            print("*" * 50)
            print("")
            print(verbose_logs + f"\n \n{steps[-1]}")
            print("")
            print("=" * 70)

        return verbose_logs
