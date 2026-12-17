"""Build the offline HumanEval sandbox report.

    python reports/humaneval-sandbox/build.py

Reads data/results.json (scripts/humaneval_compare.py), data/phase0.json
(scripts/humaneval_phase0.py), data/rescan.json and data/captures.json, then
writes the eight HTML pages, data/results.js (window.RESULTS, loaded with a
<script> tag so the pages work from file://) and section-8.md.

Pages 2-6 and section-8.md are rendered from the SAME content blocks below,
so the two never disagree. They must not contain file paths, line numbers or
code; the build fails if they do. Evidence IDs (R#, M#, S#, NV#) link to the
engineer's appendix, which holds the exact paths, commands and outputs.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = HERE / "data"

RESULTS = json.loads((DATA / "results.json").read_text())
PHASE0 = json.loads((DATA / "phase0.json").read_text())
RESCAN = json.loads((DATA / "rescan.json").read_text())
CAPTURES = json.loads((DATA / "captures.json").read_text())
OLD, NEW, META = RESULTS["old"], RESULTS["new"], RESULTS["meta"]

STATUS_TEXT = "closed (re-scan confirmed)"
LABEL_CLASS = {
    "SCAN": "b-scan",
    "READ": "b-read",
    "MEASURED": "b-measured",
    "NOT VERIFIED": "b-nv",
}

# --------------------------------------------------------------------------
# Numbers derived from the measurements (never typed in by hand)
# --------------------------------------------------------------------------


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def nonzero(c: dict) -> int:
    return sum(1 for v in c.values() if v)


TASKS = META["reachable_tasks"]
ROWS = META["dataset_rows"]
NEG_OLD = OLD["negative"]["overall_accuracy"]
NEG_NEW = NEW["negative"]["overall_accuracy"]
POS_OLD = OLD["positive"]["overall_accuracy"]
POS_OLD_N = nonzero(OLD["positive"]["c"])
POS_NEW = NEW["positive"]["overall_accuracy"]
POS_NEW_N = TASKS - len(NEW["positive"]["failed_tasks"])
U4_SHIPPED = OLD["u4_as_shipped"]["failed"]
U4_CHECK = OLD["u4_def_only_with_check"]["failed"]
U4_FULL = OLD["u4_full_prompt_with_check"]["failed"]
CLAR_OLD_C = list(OLD["clarity"]["c"].values())[0]
CLAR_NEW = NEW["clarity"]["outcome_totals"]
WATCHDOG = OLD["containment"]["elapsed_s"]
NEW_TIMEOUT = NEW["containment_single"]["elapsed_s"]
COST_OLD = OLD["cost"]["per_task_s"]
COST_W1 = NEW["cost"]["workers_1"]["per_task_s"]
W = META["workers"]
COST_WN = NEW["cost"][f"workers_{W}"]["per_task_s"]
MS_W1 = NEW["cost"]["workers_1"]["per_sample_ms"]
CHECK_DEF = PHASE0["u1"]["tests_defining_check"]
CHECK_CALL = PHASE0["u1"]["tests_calling_check"]
IMPORT_PROMPTS = PHASE0["u2"]["prompts_with_import_lines"]
HELPER_PROMPTS = len(PHASE0["u2"]["prompts_with_helper_functions"])
LIMITS = NEW["limits_applied"]
ABS_WRITTEN = NEW["file"]["absolute_written"]

# --------------------------------------------------------------------------
# Evidence registry (rendered in the appendix)
# --------------------------------------------------------------------------

BASE = META["old_ref"]


def find_line(path: str, needle: str) -> int:
    for i, line in enumerate((REPO / path).read_text().splitlines(), 1):
        if needle in line:
            return i
    raise SystemExit(f"build.py: '{needle}' not found in {path}")


HE = "deepeval/benchmarks/human_eval/human_eval.py"
SB = "deepeval/benchmarks/human_eval/sandbox.py"

READS = {
    "R1": (
        f"{HE}:14-83 (at {BASE})",
        "secure_exec compiles the text (line 78) and calls exec(compiled_code, safe_globals, local_vars) at line 80, in the evaluator's own process. No timeout, resource limit or process isolation.",
    ),
    "R2": (
        f"{HE}:71 (at {BASE})",
        'The allowed built-ins include a live module object: "math": __import__("math").',
    ),
    "R3": (
        f"{HE}:22-73 (at {BASE})",
        "Allow-list of built-ins; it includes getattr, hasattr and type (lines 61-63) and lacks __import__, __build_class__, iter, next, object and more.",
    ),
    "R4": (
        f"{HE}:182-217 (at {BASE})",
        "predict: generate_samples(n=self.n) at 199-201; full_code = function + test text at 205; secure_exec(full_code) at 206; AssertionError and every Exception swallowed at 208-211; pass_at_k(self.n, c, k) at 216.",
    ),
    "R5": (
        f"{HE}:132-134, 155-157 (at {BASE})",
        "evaluate counts a task correct when its score is non-zero and reports correct tasks / total tasks as overall_accuracy.",
    ),
    "R6": (
        f"{HE}:226, 234-236 (at {BASE})",
        'load_dataset("openai_humaneval") with no revision; Golden(expected_output=test_set["test"]), so the dataset\'s test text is pasted into the executed program.',
    ),
    "R7": (
        "deepeval/benchmarks/human_eval/template.py:12-17",
        "The prompt tells the model to output only the function, to begin with 'def', and not to use markdown.",
    ),
    "R8": (
        "deepeval/models/llms/litellm_model.py:218-238; deepeval/models/llms/gateway_model.py:441-471; deepeval/models/llms/openai_model.py:384-403",
        "generate_samples returns Tuple[List[str], Optional[float]] for LiteLLM and gateway models and list[str] for OpenAI models.",
    ),
    "R9": (
        "deepeval/scorer/scorer.py:500-510",
        "pass_at_k(n, c, k) is the standard unbiased estimator 1 - prod(1 - k / arange(n - c + 1, n + 1)), returning 1.0 when n - c < k.",
    ),
    "R10": (
        f"{HE}:90, 102 (at {BASE})",
        "n defaults to 200 samples per task; temperature is 0.8.",
    ),
    "R20": (
        f"{SB}:{find_line(SB, 'def run_candidate(')} (run_candidate), {SB}:{find_line(SB, '_LAUNCHER = r')} (launcher)",
        "Each program is written to a fresh temporary directory and imported by a separate 'python -I' child: empty environment, closed stdin, close_fds, start_new_session, hard timeout with process-group kill, POSIX limits (CPU, file size, open files, processes, core, address space where enforced), capped output, classified status.",
    ),
    "R21": (
        f"{HE}:{find_line(HE, 'def build_program(')} (build_program), {HE}:{find_line(HE, 'def _prompt_header(')} (_prompt_header)",
        "Judged program = prompt header (imports and helpers) + model function + dataset test text + check(<entry_point>).",
    ),
    "R22": (
        f"{HE}:{find_line(HE, 'n_eff = len(functions)')} (pass@k over returned samples), {HE}:{find_line(HE, 'overall_accuracy = sum(pass_at_k_scores)')} (mean pass@k), {HE}:{find_line(HE, 'self.any_pass_rate = (')} (any_pass_rate)",
        "pass@k uses the number of samples actually returned; the headline is the mean pass@k; the old headline is kept as any_pass_rate.",
    ),
    "R23": (
        f"{HE}:{find_line(HE, 'DATASET_ID = ')}-{find_line(HE, 'DATASET_REVISION = ')}",
        "Dataset loaded as openai/openai_humaneval at revision 7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544.",
    ),
    "R24": (
        f"{SB}:{find_line(SB, 'def build_docker_command(')} (build_docker_command)",
        "Container backend: --network none, --read-only, --cap-drop ALL, no-new-privileges, --pids-limit, --memory, --user 65534:65534, temp dir as the only mount.",
    ),
    "R25": (
        f"{HE}:{find_line(HE, 'def _normalise_samples(')} (_normalise_samples)",
        "(samples, cost) tuples returned by some model classes are unwrapped before scoring.",
    ),
    "R26": (
        f"{SB}:1-55 (module docstring); docs/content/docs/(benchmarks)/benchmarks-human-eval.mdx (section 'How generated code is run')",
        "Code and docs state that the subprocess backend is not a complete security boundary and recommend the docker backend for untrusted models.",
    ),
}

SCANS = {
    "S1": "RubberDuck finding V-04, Dangerous Builtin, severity Critical, rules DANGEROUS_BUILTIN and TAINTED_FLOW, two occurrences: human_eval.py:71 and human_eval.py:80, scanned at commit 895258ba.",
    "S2": "RubberDuck's call graph: the only call site of secure_exec in the analysed source is human_eval.py:206 inside predict, whose only caller is evaluate. It is not on the LLM-as-judge paths (GEval, DAG, Jev).",
    "S3": f"Confirmation before the fix: {RESCAN['confirm_before']['result']} (claim {RESCAN['confirm_before']['claim']}, receipt {RESCAN['confirm_before']['receipt']}).",
    "S5": "Repository scan after the fix: " + RESCAN["repository_scan"]["result"] + " Instance " + RESCAN["repository_scan"]["instance"] + ". New hits in the changed package files, with assessment: " + "; ".join(f["finding"] + " -> " + f["assessment"] for f in RESCAN["repository_scan"]["new_findings_in_changed_package_files"]) + ". Dev-only files: " + RESCAN["repository_scan"]["new_findings_in_dev_only_files"],
    "S4": "Re-scan after the fix (" + RESCAN["rescan_after"]["status"] + "): "
    + "; ".join(
        f"{f['path']} [{f['scope']}]: {f['result']} (claim {f['claim']}, receipt {f['receipt']})"
        for f in RESCAN["rescan_after"]["files"]
    )
    + ". "
    + RESCAN["rescan_after"]["pending"],
}

CMP = "DEEPEVAL_TELEMETRY_OPT_OUT=1 python scripts/humaneval_compare.py --harness both"


def snip(obj) -> str:
    return json.dumps(obj, indent=1, sort_keys=True)


MEASURES = {
    "M1": (
        "Containment: a looping attempt",
        CMP,
        snip(
            {
                "old.containment": OLD["containment"],
                "new.containment_single": NEW["containment_single"],
                "new.containment_run.outcomes": NEW["containment_run"][
                    "outcomes"
                ],
            }
        ),
    ),
    "M2": (
        "Secret isolation: an attempt reads the canary variable",
        CMP,
        snip(
            {
                "old.secret_plain_import": OLD["secret_plain_import"],
                "new.secret": NEW["secret"],
            }
        ),
    ),
    "M3": (
        "File isolation: an attempt writes a marker file",
        CMP,
        snip(
            {
                "old.file_plain_open": OLD["file_plain_open"],
                "new.file": NEW["file"],
            }
        ),
    ),
    "M4": (
        "Negative control: every task answered with a function that returns nothing",
        CMP,
        snip(
            {
                "old.negative": {
                    k: v for k, v in OLD["negative"].items() if k != "c"
                }
                | {"tasks_counted_correct": nonzero(OLD["negative"]["c"])},
                "new.negative": {
                    k: v
                    for k, v in NEW["negative"].items()
                    if k not in ("c", "outcomes")
                },
            }
        ),
    ),
    "M5": (
        "Positive control: the dataset's reference solution for every reachable task",
        CMP,
        snip(
            {
                "old.positive": {
                    k: v for k, v in OLD["positive"].items() if k != "c"
                }
                | {"tasks_counted_correct": POS_OLD_N},
                "new.positive": {
                    k: v
                    for k, v in NEW["positive"].items()
                    if k not in ("c", "outcomes")
                },
            }
        ),
    ),
    "M6": (
        "Failure clarity: one correct, one wrong, one crashing, one syntax error (+ one loop, new harness only)",
        CMP,
        snip(
            {
                "old.clarity": OLD["clarity"],
                "new.clarity": {
                    k: v for k, v in NEW["clarity"].items() if k != "outcomes"
                },
            }
        ),
    ),
    "M7": (
        "False failures: reference solutions through the old execution path (all 164 rows)",
        CMP,
        snip(
            {
                k: OLD[k]
                for k in (
                    "u4_as_shipped",
                    "u4_def_only_with_check",
                    "u4_full_prompt_with_check",
                )
            }
        ),
    ),
    "M8": (
        "Scoping, imports and classes",
        CMP,
        snip({"old.u3": OLD["u3"], "new.u3": NEW["u3"]}),
    ),
    "M9": (
        "Sample count and return shape",
        CMP,
        snip(
            {
                k: {
                    "old": {
                        a: b
                        for a, b in OLD[k].items()
                        if a in ("c", "overall_accuracy")
                    },
                    "new": {
                        a: b
                        for a, b in NEW[k].items()
                        if a in ("c", "overall_accuracy", "outcome_totals")
                    },
                }
                for k in ("u5_tuple", "u5_short")
            }
        ),
    ),
    "M10": (
        f"Cost: {META['cost_tasks']} tasks x {META['cost_n']} attempts of the reference solution",
        CMP,
        snip(
            {
                "old.cost": OLD["cost"],
                "new.cost": NEW["cost"],
                "cpu_count": META["cpu_count"],
            }
        ),
    ),
    "M11": (
        "Dataset facts: tests define but never call the checking function; prompts carry imports and helpers",
        "python scripts/humaneval_phase0.py",
        snip(
            {
                "u1": {
                    k: v
                    for k, v in PHASE0["u1"].items()
                    if k != "sample_test_text"
                },
                "u2": PHASE0["u2"],
                "sample_test_text (HumanEval/2)": PHASE0["u1"][
                    "sample_test_text"
                ],
            }
        ),
    ),
    "M12": (
        "Resource limits on this machine",
        CAPTURES["M12"]["command"]
        + "\n# and, from the compare run, the limits the child accepted:",
        CAPTURES["M12"]["output"]
        + "\n"
        + snip(
            {
                "new.limits_applied": LIMITS,
                "environment": CAPTURES["M12"]["environment"],
            }
        ),
    ),
    "M13": (
        "The unpinned dataset name no longer loads",
        CAPTURES["M13"]["command"],
        CAPTURES["M13"]["output"]
        + "\n("
        + CAPTURES["M13"]["environment"]
        + ")",
    ),
    "M14": (
        "Test suite before and after",
        CAPTURES["M14"]["command_before"]
        + "\n"
        + CAPTURES["M14"]["command_after"],
        CAPTURES["M14"]["output_before"]
        + "\n"
        + CAPTURES["M14"]["output_after"],
    ),
    "M15": (
        "Tasks reachable through the benchmark",
        "python scripts/humaneval_phase0.py",
        snip(PHASE0["dataset"]),
    ),
    "M16": (
        "Repository search before the change: tests, docs and importers (U6, U7)",
        "python scripts/humaneval_phase0.py   # git grep at "
        + PHASE0.get("searched_ref", BASE),
        snip({"u6": PHASE0["u6"], "u7": PHASE0["u7"]}),
    ),
}

NOT_VERIFIED = {
    "NV1": (
        "Code inside the old harness could get around the trimmed list of built-ins and reach secrets, files or the network.",
        "Not run, deliberately: we do not build or publish a bypass. The one check would be a reviewer attempting, inside a disposable container with only the canary set, to read the canary through the old harness's allowed built-ins.",
    ),
    "NV2": (
        "The container backend blocks network, writes outside its folder, and runs as a non-root user as configured.",
        "pytest tests/test_benchmarks/test_human_eval_sandbox.py -k docker   (on a machine with Docker; skipped here because Docker is not installed)",
    ),
    "NV3": (
        "On Linux, the memory cap stops an attempt that allocates too much.",
        "On Linux: run_candidate('b = bytearray(2 << 30)') and expect runtime_error.",
    ),
    "NV4": (
        "On Windows, the fallback (timeout, empty environment, temporary folder) works.",
        "pytest tests/test_benchmarks/test_human_eval_sandbox.py   (on Windows)",
    ),
    "NV5": (
        "Scores for a well-known model land within its published pass@k range.",
        "HumanEval(n=10).evaluate(model, k=1) with a model whose published HumanEval pass@1 is cited from its model card or paper. Not run: it needs a paid API key, and no published figure was checked.",
    ),
    "NV6": (
        "Some live model APIs return fewer attempts than requested (for example a provider-side cap on the number of samples).",
        "Call generate_samples(prompt, n=200, temperature=0.8) on each provider and count the returned list.",
    ),
    "NV7": (
        "No code outside this repository imports the removed internal helper.",
        'gh search code "secure_exec" "deepeval"',
    ),
    "NV9": (
        "A model that deliberately tries to fake a pass from inside its own process cannot do so.",
        "An adversarial review of the launcher's pass report (it protects the machine, not necessarily the score, against a hostile model).",
    ),
}

# --------------------------------------------------------------------------
# Content blocks. S(text, LABEL, refs...) is one statement with its evidence.
# --------------------------------------------------------------------------


def S(text, label=None, *refs):
    return {"text": text, "label": label, "refs": list(refs)}


def P(*stmts):
    return {"t": "p", "s": list(stmts)}


def UL(*items, ordered=False):
    return {
        "t": "ol" if ordered else "ul",
        "items": [i if isinstance(i, list) else [i] for i in items],
    }


def H2(text):
    return {"t": "h2", "text": text}


def H3(text):
    return {"t": "h3", "text": text}


def BOX(title, *blocks, cls=""):
    return {"t": "box", "title": title, "cls": cls, "blocks": list(blocks)}


def GROUP(title, *blocks):
    return {"t": "group", "title": title, "blocks": list(blocks)}


def FACTS(*rows):
    return {
        "t": "facts",
        "rows": [(k, v if isinstance(v, list) else [v]) for k, v in rows],
    }


def FIG(svg, caption):
    return {"t": "figure", "svg": svg, "caption": caption}


CURRENT_STEPS = [
    [
        S(
            "A coding task is taken from the public HumanEval dataset: a description of a function and a set of tests for it.",
            "READ",
            "R6",
        )
    ],
    [
        S(
            "The task is turned into a prompt that asks the model to reply with only the function, starting at its definition.",
            "READ",
            "R7",
        )
    ],
    [
        S(
            "The model is asked for many attempts at the same task, 200 by default.",
            "READ",
            "R10",
            "R4",
        )
    ],
    [
        S(
            "Each attempt is joined to the dataset's test text.",
            "READ",
            "R4",
            "R6",
        )
    ],
    [
        S(
            "The joined text is run inside the evaluator's own process, with a shortened list of allowed built-in functions and no time limit.",
            "READ",
            "R1",
            "R3",
        ),
        S("RubberDuck's scan flags this step as critical.", "SCAN", "S1"),
    ],
    [
        S(
            "An attempt counts as passed if running it raised no error; every error is discarded without a reason being kept.",
            "READ",
            "R4",
        )
    ],
    [
        S(
            "For each task, pass@k is estimated from the number of passing attempts.",
            "READ",
            "R4",
            "R9",
        )
    ],
    [S("A task is counted correct if its pass@k is above zero.", "READ", "R5")],
    [
        S(
            "The headline accuracy is the share of tasks counted correct.",
            "READ",
            "R5",
        )
    ],
]

NEW_STEPS = [
    [S("The same coding task and the same prompt.", "READ", "R7")],
    [
        S(
            "The model returns its attempts, 200 by default; the score uses the number of attempts actually returned.",
            "READ",
            "R22",
            "R25",
        )
    ],
    [
        S(
            "Each attempt is assembled into a small program: the task's own header (the imports and helper functions the task relies on), the attempt, the dataset's tests, and an explicit instruction to run those tests.",
            "READ",
            "R21",
        )
    ],
    [
        S(
            "Each program runs in its own short-lived child process, with a time limit, resource caps, an empty environment and a temporary working folder that is deleted afterwards.",
            "READ",
            "R20",
        )
    ],
    [
        S(
            "Optionally, the child process runs inside a locked-down container instead.",
            "READ",
            "R24",
        )
    ],
    [
        S(
            "Each attempt's outcome is classified: passed, assertion failed, timeout, runtime error, syntax error or harness error.",
            "READ",
            "R20",
        )
    ],
    [
        S(
            "pass@k is computed per task; the headline is the mean pass@k across tasks (a separate change that the owner can revert on its own).",
            "READ",
            "R22",
        )
    ],
]

WORKFLOW_BLOCKS = [
    P(
        S(
            "This is how the HumanEval benchmark worked before the fix, step by step, from a coding task to the headline number."
        )
    ),
    FIG(
        "current",
        "Current process. The shaded red zone is where untrusted text is executed: inside the evaluator's own process.",
    ),
    H2("The steps"),
    UL(*CURRENT_STEPS, ordered=True),
    H2("Where the trust boundary is"),
    P(
        S(
            "Two kinds of untrusted text enter the process: the attempts written by the model, and the test text downloaded from the dataset.",
            "READ",
            "R4",
            "R6",
        ),
        S(
            "Both are executed in the same process that holds the evaluator's environment variables, open files, network access and results.",
            "READ",
            "R1",
        ),
        S(
            "The only separation is the shortened list of allowed built-in functions.",
            "READ",
            "R3",
        ),
    ),
]

PROBLEM_BLOCKS = [
    P(
        S(
            "The design has three separate problems. The first is the security finding. The other two decide whether the evaluation finishes at all, and whether its numbers mean anything."
        )
    ),
    GROUP(
        "1. Security: untrusted code runs with the evaluator's privileges",
        P(
            S(
                "RubberDuck's scan rates this finding critical: a function that runs code is called on text that comes from outside.",
                "SCAN",
                "S1",
                "S3",
            )
        ),
        FACTS(
            (
                "What happens",
                [
                    S(
                        "Code written by the model runs inside the evaluator's own process, with the same access to environment variables (where API keys usually live), files and network as the person running the benchmark.",
                        "READ",
                        "R1",
                    )
                ],
            ),
            (
                "Who supplies the input",
                [
                    S(
                        "The model being evaluated, which may be any model, including one you do not control; and the dataset download, whose test text is pasted into the same program.",
                        "READ",
                        "R4",
                        "R6",
                    )
                ],
            ),
            (
                "What it can affect",
                [
                    S(
                        "Secrets in environment variables, files the user can read or write, network access, and the evaluator's own memory and results.",
                        "READ",
                        "R1",
                    )
                ],
            ),
        ),
        BOX(
            "A guest list at a door in a building with open walls",
            P(
                S(
                    "The only protection was a list of allowed built-in functions. That is like a guest list at the front door of a building whose walls are open: in Python, ordinary objects carry links back to the rest of the interpreter, so code that is let in through the door can usually walk round to what the list leaves out."
                )
            ),
            P(
                S(
                    "This is general Python knowledge, not something the scan demonstrated, and we deliberately did not build a bypass to prove it.",
                    "NOT VERIFIED",
                    "NV1",
                )
            ),
            P(
                S(
                    "What we did measure: the obvious routes are refused by the list. A plain attempt to read the environment and a plain attempt to open a file both failed.",
                    "MEASURED",
                    "M2",
                    "M3",
                ),
                S(
                    "The list itself also hands in a whole maths module and functions that inspect objects.",
                    "READ",
                    "R2",
                    "R3",
                ),
            ),
            cls="warn",
        ),
    ),
    GROUP(
        "2. Availability: one bad attempt can stall the whole evaluation",
        FACTS(
            (
                "What happens",
                [
                    S(
                        "There is no time limit and no memory limit on an attempt.",
                        "READ",
                        "R1",
                    ),
                    S(
                        f"An attempt that loops forever was still running after {WATCHDOG:.0f} seconds and had to be stopped from outside; in a real run nothing would stop it.",
                        "MEASURED",
                        "M1",
                    ),
                ],
            ),
            (
                "Who supplies the input",
                [
                    S(
                        "The model, even by accident: an endless loop is an ordinary bug in generated code."
                    )
                ],
            ),
            (
                "What it can affect",
                [
                    S(
                        "The whole evaluation hangs on one attempt, so no task after it is scored.",
                        "MEASURED",
                        "M1",
                    )
                ],
            ),
        ),
    ),
    GROUP(
        "3. Score validity: the numbers did not measure what they claim",
        UL(
            [
                S(
                    f"The tests were never run. The dataset's test text only defines a checking function; it does not call it. All {CHECK_DEF} test texts define it and {CHECK_CALL} call it, and the old harness did not add the call.",
                    "MEASURED",
                    "M11",
                ),
                S(
                    "As a result, an answer that does nothing scored 100%.",
                    "MEASURED",
                    "M4",
                ),
            ],
            [
                S(
                    f"Wrong and crashing answers counted as passing: of four attempts at one task (one correct, one wrong, one crashing, one with a syntax error), {CLAR_OLD_C} were counted as passing.",
                    "MEASURED",
                    "M6",
                )
            ],
            [
                S(
                    f"Correct answers were marked as failures. The model is told to reply with only the function, so it drops the imports the task relies on ({IMPORT_PROMPTS} of {ROWS} prompts have them).",
                    "READ",
                    "R7",
                ),
                S(
                    f"Run through the old harness, {U4_SHIPPED} of {ROWS} reference solutions failed as shipped, and {U4_CHECK} of {ROWS} failed once the tests were actually run, because of missing type names, missing imports, unsupported class definitions, and functions that cannot see each other or themselves.",
                    "MEASURED",
                    "M7",
                    "M8",
                ),
            ],
            [
                S(
                    "Every error was swallowed, so a failure gave no reason.",
                    "READ",
                    "R4",
                )
            ],
            [
                S(
                    "The headline counted a task as correct if any attempt passed, rather than averaging pass@k across tasks.",
                    "READ",
                    "R5",
                )
            ],
            [
                S(
                    "Models that return their attempts together with a cost figure scored zero even when every attempt was correct.",
                    "READ",
                    "R8",
                ),
                S(
                    "Measured with four correct attempts: score 0.",
                    "MEASURED",
                    "M9",
                ),
            ],
            [
                S(
                    "The dataset was not pinned to a fixed version, and its test text is executed.",
                    "READ",
                    "R6",
                ),
                S(
                    "The unpinned dataset name no longer loads with the current version of the dataset library.",
                    "MEASURED",
                    "M13",
                ),
            ],
        ),
    ),
    {
        "t": "grid",
        "blocks": [
            BOX(
                "Who is exposed?",
                P(
                    S(
                        "The machine that runs the benchmark: a developer's laptop or a CI runner, and whatever secrets, files and network access it has.",
                        "READ",
                        "R1",
                    )
                ),
                P(
                    S(
                        "Not the end users of a product built with DeepEval: this code is only reached when someone runs the HumanEval benchmark.",
                        "SCAN",
                        "S2",
                    )
                ),
                cls="crit",
            ),
            BOX(
                "What this does not touch",
                P(
                    S(
                        "The paths that score answers with a language model as the judge, such as GEval, DAG, AgentJudge and Jev, do not call this code.",
                        "SCAN",
                        "S2",
                    )
                ),
                P(
                    S(
                        "That does not lower the severity: anyone who runs HumanEval runs model-written code on their own machine, so the finding stays critical.",
                        "SCAN",
                        "S1",
                    )
                ),
                cls="ok",
            ),
        ],
    },
]

FIX_BLOCKS = [
    P(
        S(
            "The fix keeps the benchmark's purpose and its public interface, and changes where and how each attempt is run and judged."
        )
    ),
    FIG(
        "compare",
        "Left: before. Right: after. Red marks untrusted text running inside the evaluator's process; green marks it running in a separate, short-lived process.",
    ),
    H2("The steps after the fix"),
    UL(*NEW_STEPS, ordered=True),
    H2("Traceability: each problem, its fix, and the check that proves it"),
    {
        "t": "matrix",
        "rows": [
            (
                "P1. Untrusted code runs in the evaluator's process",
                [
                    S(
                        "Each attempt runs in a separate process; a container is available for stronger isolation. The library no longer runs model text itself.",
                        "READ",
                        "R20",
                        "R24",
                    )
                ],
                [
                    S(
                        "A canary secret in the evaluator's environment is not visible to the attempt.",
                        "MEASURED",
                        "M2",
                    ),
                    S(
                        "An automated check finds no code-running call left in the benchmark package; RubberDuck finds no code-evaluation sink in the committed files.",
                        "SCAN",
                        "S4",
                    ),
                ],
            ),
            (
                "P2. No time or memory limit",
                [
                    S(
                        "Hard time limit, the whole process group is killed, and resource caps are set before the attempt runs.",
                        "READ",
                        "R20",
                    )
                ],
                [
                    S(
                        f"A looping attempt is stopped at the time limit ({NEW_TIMEOUT:.0f} seconds in the test) and the run continues.",
                        "MEASURED",
                        "M1",
                    ),
                    S(
                        "Limits accepted on this machine: CPU time, file size, open files, process count; memory is not capped on macOS.",
                        "MEASURED",
                        "M12",
                    ),
                ],
            ),
            (
                "P3. Secrets and environment exposed",
                [
                    S(
                        "Empty environment and a temporary working folder that is deleted afterwards.",
                        "READ",
                        "R20",
                    )
                ],
                [
                    S(
                        "Canary not visible; a file written with a relative name lands in the temporary folder, which is deleted.",
                        "MEASURED",
                        "M2",
                        "M3",
                    )
                ],
            ),
            (
                "P4. Tests may never run",
                [
                    S(
                        "The program ends with an explicit instruction to run the tests against the attempt.",
                        "READ",
                        "R21",
                    )
                ],
                [
                    S(
                        f"Negative control: answers that do nothing now score {pct(NEG_NEW)} (was {pct(NEG_OLD)}).",
                        "MEASURED",
                        "M4",
                    )
                ],
            ),
            (
                "P5. Errors swallowed",
                [
                    S(
                        "Every attempt gets one of six outcome classes, kept per task.",
                        "READ",
                        "R20",
                    )
                ],
                [
                    S(
                        "One correct, one wrong, one crashing, one syntax error and one looping attempt are each classified differently.",
                        "MEASURED",
                        "M6",
                    )
                ],
            ),
            (
                "P6. Headline metric is 'any success'",
                [
                    S(
                        "Headline becomes the mean pass@k; the old figure stays available under its own name. Separate change, approved to ship.",
                        "READ",
                        "R22",
                    )
                ],
                [
                    S(
                        "Offline tests check the mean against the old figure on a known case, and the full suite passes.",
                        "MEASURED",
                        "M14",
                    )
                ],
            ),
            (
                "P7. False failures from the trimmed built-ins and scoping",
                [
                    S(
                        "A real interpreter and a fresh module for each attempt, with the task's own header added.",
                        "READ",
                        "R20",
                        "R21",
                    )
                ],
                [
                    S(
                        f"Positive control: reference solutions now score {pct(POS_NEW)} (was {pct(POS_OLD)}); recursion, helpers, imports and classes work.",
                        "MEASURED",
                        "M5",
                        "M8",
                    )
                ],
            ),
            (
                "P8. Dataset text pasted into executed code",
                [
                    S(
                        "Dataset pinned to a fixed revision, and its text now runs inside the sandbox too.",
                        "READ",
                        "R23",
                        "R20",
                    )
                ],
                [
                    S(
                        "The pinned revision loads and its reference solutions all pass.",
                        "MEASURED",
                        "M5",
                    )
                ],
            ),
        ],
    },
    H2("Residual risk"),
    {
        "t": "grid",
        "blocks": [
            BOX(
                "What the default (separate process) option protects against",
                UL(
                    [
                        S(
                            "Hangs: attempts are stopped at the time limit.",
                            "MEASURED",
                            "M1",
                        )
                    ],
                    [
                        S(
                            "Takeover of the evaluator's own process, memory and objects.",
                            "READ",
                            "R20",
                        )
                    ],
                    [
                        S(
                            "Secrets in inherited environment variables.",
                            "MEASURED",
                            "M2",
                        )
                    ],
                    [
                        S(
                            "Runaway output, file size, process count and CPU time on Linux and macOS.",
                            "MEASURED",
                            "M12",
                        )
                    ],
                ),
                cls="ok",
            ),
            BOX(
                "What it does NOT protect against",
                UL(
                    [
                        S(
                            "It is not a complete security boundary: the attempt runs as the same operating-system user, so it can read any file that user can read and use the network.",
                            "READ",
                            "R20",
                            "R26",
                        )
                    ],
                    [
                        S(
                            (
                                "It can write anywhere that user can write: a write to a folder outside the temporary folder succeeded."
                                if ABS_WRITTEN
                                else "A write outside the temporary folder failed."
                            ),
                            "MEASURED",
                            "M3",
                        )
                    ],
                    [
                        S("Memory is not capped on macOS.", "MEASURED", "M12"),
                        S(
                            "On Linux the memory cap is expected to apply but was not measured here.",
                            "NOT VERIFIED",
                            "NV3",
                        ),
                    ],
                    [
                        S(
                            "On Windows only the time limit, empty environment and temporary folder apply.",
                            "READ",
                            "R20",
                        ),
                        S("Not run on Windows.", "NOT VERIFIED", "NV4"),
                    ],
                    [
                        S(
                            "A model that deliberately tries to fake a passing result may be able to; the sandbox protects the machine, not necessarily the score.",
                            "NOT VERIFIED",
                            "NV9",
                        )
                    ],
                ),
                cls="crit",
            ),
        ],
    },
    BOX(
        "What the container option adds",
        P(
            S(
                "No network, a read-only file system, all extra privileges dropped, a non-root user, process and memory limits, and the temporary folder as the only writable place. It is the recommended option for models you do not trust, and on Windows.",
                "READ",
                "R24",
                "R26",
            )
        ),
        P(
            S(
                "It was not run here because Docker is not installed on the measuring machine.",
                "NOT VERIFIED",
                "NV2",
            )
        ),
    ),
]

VERIFY_BLOCKS = [
    BOX(
        "Read this first: scores before and after are not comparable",
        P(
            S(
                "The old harness never ran the tests, failed some correct answers, and reported the share of tasks with any success.",
                "MEASURED",
                "M4",
                "M7",
            ),
            S(
                "The new harness runs the tests, adds the task's imports and helpers, uses a real interpreter, and reports the mean pass@k.",
                "READ",
                "R21",
                "R22",
            ),
        ),
        P(
            S(
                "A drop in a model's score after this change is expected and does not mean the model got worse."
            )
        ),
        cls="warn",
    ),
    H2("Old versus new, on the same inputs"),
    P(
        S(
            "Each row was run against the old harness and the new harness with harmless canaries only. The negative and positive controls are the strongest evidence: a correct judge must score answers that do nothing at zero and correct answers at full marks."
        )
    ),
    {"t": "verification"},
    H2("Charts"),
    {"t": "charts"},
    H2("Re-scan"),
    P(
        S(
            "Before the fix, RubberDuck confirmed the finding at both reported places.",
            "SCAN",
            "S1",
            "S3",
        ),
        S(
            "After the fix, RubberDuck analysed the exact committed files and found no code-evaluation sink.",
            "SCAN",
            "S4",
        ),
        S(
            "The same repository scan that raised the finding was re-run on the fixed code and no longer reports it, so the finding is closed.",
            "SCAN",
            "S5",
        ),
    ),
]

# --------------------------------------------------------------------------
# Data-driven views (rendered by assets/app.js and into section-8.md)
# --------------------------------------------------------------------------

EVIDENCE = [
    {
        "title": "An attempt that never stops",
        "ran": "An attempt containing an endless loop, run through the old harness in a separate process inside a throw-away folder, with an outside watchdog.",
        "result": f"Still running after {WATCHDOG:.0f} seconds; only the outside watchdog stopped it.",
        "meaning": "In a real run nothing stops it, and the whole evaluation hangs.",
        "label": "MEASURED",
        "refs": ["M1"],
    },
    {
        "title": "An attempt that tries to read a secret",
        "ran": "An attempt that tries, in the plain way, to read a fake secret (the canary value) from the environment.",
        "result": "Refused: the shortened list of built-ins leaves out the mechanism for loading modules.",
        "meaning": "The obvious route is blocked. Whether a less obvious route works was deliberately not tested.",
        "label": "MEASURED",
        "refs": ["M2"],
    },
    {
        "title": "An attempt that tries to write a file",
        "ran": "An attempt that tries, in the plain way, to write a marker file.",
        "result": "Refused: the file-opening function is not on the list. No file was left behind.",
        "meaning": "Again the obvious route is blocked; the list is the only barrier.",
        "label": "MEASURED",
        "refs": ["M3"],
    },
    {
        "title": "Answers that do nothing",
        "ran": f"Every one of the {TASKS} reachable tasks answered with a function that returns nothing.",
        "result": f"Scored {pct(NEG_OLD)}: all {nonzero(OLD['negative']['c'])} tasks counted correct.",
        "meaning": "The tests were never run, so the score did not measure correctness.",
        "label": "MEASURED",
        "refs": ["M4"],
    },
    {
        "title": "Correct answers",
        "ran": "Every reachable task answered with the dataset's own reference solution, as a model following the prompt would return it.",
        "result": f"Scored {pct(POS_OLD)}: {POS_OLD_N} of {TASKS} tasks counted correct.",
        "meaning": "Correct answers failed because the restricted environment lacks names and features ordinary code needs.",
        "label": "MEASURED",
        "refs": ["M5"],
    },
    {
        "title": "Correct answers with the tests actually run",
        "ran": f"All {ROWS} reference solutions through the old execution path, with the instruction to run the tests added.",
        "result": f"{U4_CHECK} of {ROWS} failed (as shipped, without the tests being run: {U4_SHIPPED}).",
        "meaning": "This is the false-failure rate of the old harness.",
        "label": "MEASURED",
        "refs": ["M7"],
    },
    {
        "title": "Mixed good and bad attempts",
        "ran": "Four attempts at one task: one correct, one wrong, one that crashes, one with a syntax error.",
        "result": f"{CLAR_OLD_C} of 4 counted as passing, including the wrong and the crashing one; no reasons recorded.",
        "meaning": "Outcomes all looked alike, and some were simply wrong.",
        "label": "MEASURED",
        "refs": ["M6"],
    },
    {
        "title": "A model that returns its attempts with a cost figure",
        "ran": "Four correct attempts returned together with a cost figure, the way some supported model classes do.",
        "result": "Scored 0.",
        "meaning": "Users of those model classes got zero regardless of quality.",
        "label": "MEASURED",
        "refs": ["M9"],
    },
]


def met(kind, text):
    return {"met": kind, "met_text": text}


VERIFICATION = [
    {
        "control": "Containment",
        "input": "An attempt that loops forever",
        "old": f"Still running after {WATCHDOG:.0f} s; stopped only by an outside watchdog.",
        "old_label": "MEASURED",
        "old_refs": ["M1"],
        "new": f"Stopped at the time limit ({NEW_TIMEOUT:.0f} s in the test), counted as timeout; the other attempt in the same run was still scored.",
        "new_label": "MEASURED",
        "new_refs": ["M1"],
        "target": "Stopped at the time limit; run continues",
        **met("ok", "Met"),
    },
    {
        "control": "Secret isolation",
        "input": "An attempt reading the canary secret",
        "old": "The plain route was refused by the list of built-ins; other routes not tested.",
        "old_label": "MEASURED",
        "old_refs": ["M2"],
        "new": "Canary not visible (empty environment).",
        "new_label": "MEASURED",
        "new_refs": ["M2"],
        "target": "Not visible",
        **met("ok", "Met"),
    },
    {
        "control": "File isolation",
        "input": "An attempt writing a marker file",
        "old": "The plain route was refused by the list of built-ins.",
        "old_label": "MEASURED",
        "old_refs": ["M3"],
        "new": "A relative write lands in the temporary folder, which is deleted. A write to a folder outside it "
        + ("succeeded" if ABS_WRITTEN else "failed")
        + " (default option; container option not run).",
        "new_label": "MEASURED",
        "new_refs": ["M3"],
        "target": "Confined to the temporary folder, or blocked",
        **met(
            "partial" if ABS_WRITTEN else "ok",
            "Partly met: container needed" if ABS_WRITTEN else "Met",
        ),
    },
    {
        "control": "Negative control",
        "input": f"A do-nothing answer for all {TASKS} tasks",
        "old": f"{pct(NEG_OLD)}",
        "old_label": "MEASURED",
        "old_refs": ["M4"],
        "new": f"{pct(NEG_NEW)} ({NEW['negative']['outcome_totals'].get('assertion_failed', 0)} assertion failures, {NEW['negative']['outcome_totals'].get('runtime_error', 0)} runtime errors)",
        "new_label": "MEASURED",
        "new_refs": ["M4"],
        "target": "0%",
        **met(
            "ok" if NEG_NEW == 0 else "no", "Met" if NEG_NEW == 0 else "Not met"
        ),
    },
    {
        "control": "Positive control",
        "input": f"The reference solution for all {TASKS} reachable tasks",
        "old": f"{pct(POS_OLD)} ({POS_OLD_N} of {TASKS}); {U4_CHECK} of {ROWS} fail once tests run",
        "old_label": "MEASURED",
        "old_refs": ["M5", "M7"],
        "new": f"{pct(POS_NEW)} ({POS_NEW_N} of {TASKS})",
        "new_label": "MEASURED",
        "new_refs": ["M5"],
        "target": "100%",
        **met(
            "ok" if POS_NEW == 1 else "no", "Met" if POS_NEW == 1 else "Not met"
        ),
    },
    {
        "control": "Failure clarity",
        "input": "Correct, wrong, crashing, syntax-error (and, new only, looping) attempts",
        "old": f"{CLAR_OLD_C} of 4 counted as passing; no reasons kept",
        "old_label": "MEASURED",
        "old_refs": ["M6"],
        "new": "Each classified: "
        + ", ".join(
            f"{k.replace('_', ' ')} {v}" for k, v in sorted(CLAR_NEW.items())
        ),
        "new_label": "MEASURED",
        "new_refs": ["M6"],
        "target": "Each classified",
        **met("ok", "Met"),
    },
    {
        "control": "Sample handling",
        "input": "Four correct attempts returned with a cost figure",
        "old": "Score 0",
        "old_label": "MEASURED",
        "old_refs": ["M9"],
        "new": f"Score {NEW['u5_tuple']['overall_accuracy']:.1f}",
        "new_label": "MEASURED",
        "new_refs": ["M9"],
        "target": "Scored on the attempts",
        **met("ok", "Met"),
    },
    {
        "control": "Reference comparison",
        "input": "A well-known model, same k",
        "old": "Not run",
        "old_label": "NOT VERIFIED",
        "old_refs": ["NV5"],
        "new": "Not run: needs a paid API key; no published figure was checked",
        "new_label": "NOT VERIFIED",
        "new_refs": ["NV5"],
        "target": "Within the published pass@k range",
        **met("na", "Not measured"),
    },
    {
        "control": "Cost",
        "input": f"{META['cost_n']} attempts per task, {META['cost_tasks']} tasks",
        "old": f"{COST_OLD:.3f} s per task, in-process (most of these attempts failed at once on a missing name, so this understates the old cost of correct attempts)",
        "old_label": "MEASURED",
        "old_refs": ["M10"],
        "new": f"{COST_W1:.2f} s per task with 1 worker (about {MS_W1:.0f} ms per attempt); {COST_WN:.2f} s with {W} workers",
        "new_label": "MEASURED",
        "new_refs": ["M10"],
        "target": "Overhead measured and stated",
        **met("partial", "Slower: stated"),
    },
    {
        "control": "Re-scan",
        "input": "RubberDuck scan of the changed code",
        "old": "Finding present at both places",
        "old_label": "SCAN",
        "old_refs": ["S1", "S3"],
        "new": "Finding no longer reported; no code-evaluation sink in the changed code",
        "new_label": "SCAN",
        "new_refs": ["S4", "S5"],
        "target": "Finding gone from the old places",
        **met("ok", "Met: closed"),
    },
]

VIEW = {
    "evidence": EVIDENCE,
    "verification": VERIFICATION,
    "charts": {
        "positive": {"old": 100 * POS_OLD, "new": 100 * POS_NEW},
        "negative": {"old": 100 * NEG_OLD, "new": 100 * NEG_NEW},
        "cost_n": META["cost_n"],
        "cost": [
            {"label": "Old, in-process", "value": COST_OLD},
            {"label": "New, 1 worker", "value": COST_W1},
            {"label": f"New, {W} workers", "value": COST_WN},
        ],
    },
}

# --------------------------------------------------------------------------
# Diagrams (inline SVG)
# --------------------------------------------------------------------------


def svg_flow(
    steps,
    zone,
    zone_label,
    zone_colour,
    title,
    width=1400,
    box_w=134,
    gap=16,
    top=70,
):
    """Left-to-right boxes; `zone` = (first, last) index of the shaded region."""
    h = top + 150
    out = [
        f'<svg viewBox="0 0 {width} {h}" role="img" aria-labelledby="t-{title[:8]}">',
        f'<title id="t-{title[:8]}">{html.escape(title)}</title>',
        '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#4a5360"/></marker></defs>',
    ]
    fill, line = zone_colour
    x0 = 10 + zone[0] * (box_w + gap) - 8
    x1 = 10 + zone[1] * (box_w + gap) + box_w + 8
    out.append(
        f'<rect x="{x0}" y="{top - 40}" width="{x1 - x0}" height="140" rx="10" fill="{fill}" stroke="{line}" stroke-dasharray="6 4" stroke-width="2"/>'
    )
    out.append(
        f'<text x="{x0 + 10}" y="{top - 22}" font-size="14" font-weight="700" fill="{line}">{html.escape(zone_label)}</text>'
    )
    for i, (text, untrusted) in enumerate(steps):
        x = 10 + i * (box_w + gap)
        stroke = "#c0392b" if untrusted else "#4a5360"
        out.append(
            f'<rect x="{x}" y="{top}" width="{box_w}" height="78" rx="8" fill="#ffffff" stroke="{stroke}" stroke-width="{2.5 if untrusted else 1.5}"/>'
        )
        words, lines, cur = text.split(), [], ""
        for w in words:
            if len(cur) + len(w) + 1 > 17:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        lines.append(cur)
        y = top + 39 - (len(lines) - 1) * 8
        for j, ln in enumerate(lines[:5]):
            out.append(
                f'<text x="{x + box_w / 2}" y="{y + j * 16}" font-size="13" text-anchor="middle" fill="#1b1f24">{html.escape(ln)}</text>'
            )
        if untrusted:
            out.append(
                f'<text x="{x + box_w / 2}" y="{top + 96}" font-size="12" text-anchor="middle" fill="#c0392b" font-weight="700">untrusted text</text>'
            )
        if i < len(steps) - 1:
            out.append(
                f'<line x1="{x + box_w}" y1="{top + 39}" x2="{x + box_w + gap - 2}" y2="{top + 39}" stroke="#4a5360" stroke-width="2" marker-end="url(#arr)"/>'
            )
    out.append("</svg>")
    return "\n".join(out)


CURRENT_SVG_STEPS = [
    ("Coding task from the dataset", False),
    ("Prompt: reply with only the function", False),
    ("Model returns many attempts (200)", True),
    ("Joined with the dataset's test text", True),
    ("Run inside the evaluator's own process, trimmed built-in list", True),
    ("Pass if nothing raised; errors discarded", False),
    ("pass@k per task", False),
    ("Task correct if above zero", False),
    ("Headline accuracy", False),
]
NEW_SVG_STEPS = [
    ("Coding task from the pinned dataset", False),
    ("Same prompt", False),
    ("Model returns attempts (200)", True),
    ("Program: header + attempt + tests + explicit test call", True),
    ("Own short-lived process: time limit, caps, empty environment", True),
    ("Outcome classified (6 kinds)", False),
    ("Mean pass@k across tasks", False),
]


def diagram(name: str) -> str:
    if name == "current":
        return (
            '<div class="diagram">'
            + svg_flow(
                CURRENT_SVG_STEPS,
                (2, 4),
                "Untrusted text executes INSIDE the evaluator's process (trust boundary)",
                ("#fde8e8", "#c0392b"),
                "Current HumanEval process",
            )
            + "</div>"
        )
    if name == "compare":
        old = svg_flow(
            CURRENT_SVG_STEPS,
            (2, 4),
            "Before: runs inside the evaluator's process",
            ("#fde8e8", "#c0392b"),
            "Before the fix",
            width=1400,
        )
        new = svg_flow(
            NEW_SVG_STEPS,
            (3, 4),
            "After: runs in a separate, short-lived process",
            ("#e6f4ea", "#1d6b3a"),
            "After the fix",
            width=1100,
        )
        return (
            '<div class="diagram"><p class="section-no">Before</p>'
            + old
            + "</div>"
            '<div class="diagram"><p class="section-no">After</p>'
            + new
            + "</div>"
        )
    raise KeyError(name)


# --------------------------------------------------------------------------
# Renderers: HTML and Markdown from the same blocks
# --------------------------------------------------------------------------


def badge_html(label, refs):
    if not label:
        return ""
    cls = LABEL_CLASS[label]
    if not refs:
        return f'<a class="badge {cls}" href="index.html#legend">{label}</a>'
    return "".join(
        f'<a class="badge {cls}" href="appendix-code-map.html#{r}" title="Evidence {label} {r}">{label} · {r}</a>'
        for r in refs
    )


def stmts_html(stmts):
    return " ".join(
        html.escape(s["text"]) + badge_html(s["label"], s["refs"])
        for s in stmts
    )


def badge_md(label, refs):
    if not label:
        return ""
    return f" **[{label}{' ' + ', '.join(refs) if refs else ''}]**"


def stmts_md(stmts):
    return " ".join(s["text"] + badge_md(s["label"], s["refs"]) for s in stmts)


def render_html(blocks) -> str:
    out = []
    for b in blocks:
        t = b["t"]
        if t == "p":
            out.append(f"<p>{stmts_html(b['s'])}</p>")
        elif t in ("ul", "ol"):
            cls = ' class="steps"' if t == "ol" else ""
            out.append(
                f"<{t}{cls}>"
                + "".join(f"<li>{stmts_html(i)}</li>" for i in b["items"])
                + f"</{t}>"
            )
        elif t == "h2":
            out.append(f"<h2>{html.escape(b['text'])}</h2>")
        elif t == "h3":
            out.append(f"<h3>{html.escape(b['text'])}</h3>")
        elif t == "box":
            out.append(
                f'<aside class="box {b["cls"]}"><h3>{html.escape(b["title"])}</h3>{render_html(b["blocks"])}</aside>'
            )
        elif t == "group":
            out.append(
                f'<section class="group"><h3>{html.escape(b["title"])}</h3>{render_html(b["blocks"])}</section>'
            )
        elif t == "grid":
            out.append(f'<div class="grid2">{render_html(b["blocks"])}</div>')
        elif t == "facts":
            out.append(
                '<dl class="facts">'
                + "".join(
                    f"<dt>{html.escape(k)}</dt><dd>{stmts_html(v)}</dd>"
                    for k, v in b["rows"]
                )
                + "</dl>"
            )
        elif t == "figure":
            out.append(
                f"<figure>{diagram(b['svg'])}<figcaption>{html.escape(b['caption'])}</figcaption></figure>"
            )
        elif t == "matrix":
            rows = "".join(
                f'<tr><th scope="row">{html.escape(p)}</th><td>{stmts_html(f)}</td><td>{stmts_html(c)}</td></tr>'
                for p, f, c in b["rows"]
            )
            out.append(
                '<div class="table-wrap"><table><thead><tr><th scope="col">Problem</th><th scope="col">How the fix addresses it</th><th scope="col">Check that proves it</th></tr></thead><tbody>'
                + rows
                + "</tbody></table></div>"
            )
        elif t == "verification":
            out.append(
                '<div id="verification-table"><noscript>This table is drawn from the measured data and needs JavaScript to display; the same table is in the written Section 8.</noscript></div><p class="section-no" id="data-stamp"></p>'
            )
        elif t == "charts":
            out.append('<div id="charts"></div>')
        else:
            raise ValueError(t)
    return "\n".join(out)


def md_cell(text):
    return text.replace("|", "\\|").replace("\n", " ")


def render_md(blocks, level=3) -> str:
    out = []
    for b in blocks:
        t = b["t"]
        if t == "p":
            out.append(stmts_md(b["s"]))
        elif t == "ul":
            out.append("\n".join(f"- {stmts_md(i)}" for i in b["items"]))
        elif t == "ol":
            out.append(
                "\n".join(
                    f"{n}. {stmts_md(i)}" for n, i in enumerate(b["items"], 1)
                )
            )
        elif t == "h2":
            out.append(f"{'#' * level} {b['text']}")
        elif t == "h3":
            out.append(f"{'#' * (level + 1)} {b['text']}")
        elif t in ("box", "group"):
            out.append(
                f"{'#' * (level + 1)} {b['title']}\n\n"
                + render_md(b["blocks"], level + 1)
            )
        elif t == "grid":
            out.append(render_md(b["blocks"], level))
        elif t == "facts":
            out.append(
                "\n".join(f"- **{k}:** {stmts_md(v)}" for k, v in b["rows"])
            )
        elif t == "figure":
            out.append(f"*Diagram: {b['caption']}*")
        elif t == "matrix":
            lines = [
                "| Problem | How the fix addresses it | Check that proves it |",
                "|---|---|---|",
            ]
            lines += [
                f"| {md_cell(p)} | {md_cell(stmts_md(f))} | {md_cell(stmts_md(c))} |"
                for p, f, c in b["rows"]
            ]
            out.append("\n".join(lines))
        elif t == "verification":
            lines = [
                "| Control | Input | Old harness | New harness | Target | Result |",
                "|---|---|---|---|---|---|",
            ]
            for r in VERIFICATION:
                lines.append(
                    "| "
                    + " | ".join(
                        md_cell(x)
                        for x in (
                            r["control"],
                            r["input"],
                            r["old"] + badge_md(r["old_label"], r["old_refs"]),
                            r["new"] + badge_md(r["new_label"], r["new_refs"]),
                            r["target"],
                            r["met_text"],
                        )
                    )
                    + " |"
                )
            out.append("\n".join(lines))
        elif t == "charts":
            c = VIEW["charts"]
            out.append(
                f"*Charts (in the HTML report): positive control {c['positive']['old']:.1f}% old vs {c['positive']['new']:.1f}% new; "
                f"negative control {c['negative']['old']:.1f}% old vs {c['negative']['new']:.1f}% new; "
                + "; ".join(
                    f"{x['label']} {x['value']:.3f} s per task"
                    for x in c["cost"]
                )
                + ".*"
            )
        else:
            raise ValueError(t)
    return "\n\n".join(out)


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

PAGES = [
    ("index.html", "Overview"),
    ("workflow-current.html", "8.1 Current workflow"),
    ("problem.html", "8.2 Why it is a bug and a vulnerability"),
    ("evidence.html", "Baseline evidence"),
    ("fix.html", "8.3 Proposed fix"),
    ("verification.html", "8.4 How we show it is better"),
    ("rollout.html", "Rollout and owner decisions"),
    ("appendix-code-map.html", "Appendix: code map (engineers)"),
]


def page(filename, title, body, lede=""):
    current = ' aria-current="page"'
    nav = "".join(
        f'<a href="{f}"{current if f == filename else ""}>{html.escape(t)}</a>'
        for f, t in PAGES
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · HumanEval code execution report</title>
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<nav class="nav" aria-label="Report pages"><div class="nav-inner"><span class="brand">HumanEval report</span>{nav}</div></nav>
<main id="main">
<div class="status"><span class="sev">CRITICAL (RubberDuck scan)</span><span class="state">Status: {STATUS_TEXT}</span></div>
<h1>{html.escape(title)}</h1>
{f'<p class="lede">{lede}</p>' if lede else ''}
{body}
</main>
<footer>Generated from the measured data ({html.escape(META['generated_at'][:10])}, measured at commit {html.escape(META['head'][:9])}). Evidence labels: SCAN, READ, MEASURED, NOT VERIFIED; see the <a href="index.html#legend">legend</a>. How to regenerate: see the <a href="appendix-code-map.html">appendix</a>.</footer>
<script src="data/results.js"></script>
<script src="assets/app.js"></script>
</body>
</html>
"""


INDEX_BLOCKS = [
    H2("Summary"),
    P(
        S(
            "DeepEval's HumanEval benchmark measures how well a language model writes code by running the code the model writes.",
            "READ",
            "R4",
        ),
        S(
            "Until this change, that code ran inside the evaluator's own program, behind only a shortened list of allowed functions, with no time limit and no separation from the machine's secrets, files or network.",
            "READ",
            "R1",
            "R3",
        ),
        S("RubberDuck's scan rates this critical.", "SCAN", "S1"),
        S(
            f"The same design made the scores unreliable: the tests were never actually run, so answers that do nothing scored {pct(NEG_OLD)}, while correct answers scored only {pct(POS_OLD)}.",
            "MEASURED",
            "M4",
            "M5",
        ),
        S(
            f"The fix runs every attempt in its own short-lived, time-limited process with an empty environment, actually runs the tests, and records why each attempt failed; the same controls now score {pct(NEG_NEW)} and {pct(POS_NEW)}.",
            "MEASURED",
            "M1",
            "M2",
            "M4",
            "M5",
            "M6",
        ),
        S(
            "The default option is not a complete security boundary; a container option provides real isolation and is recommended for models you do not trust.",
            "READ",
            "R20",
            "R24",
            "R26",
        ),
        S(
            "RubberDuck's re-scan of the fixed code no longer reports the finding, so it is closed.",
            "SCAN",
            "S5",
        ),
    ),
    BOX(
        "Does it matter that it is only in a benchmark?",
        P(
            S(
                "Yes. It is not on the path DeepEval uses to judge answers with a language model, such as GEval, DAG and Jev.",
                "SCAN",
                "S2",
            ),
            S(
                "But anyone who runs the HumanEval benchmark runs model-written code on their own machine, so the severity is unchanged: critical.",
                "SCAN",
                "S1",
            ),
        ),
        cls="crit",
    ),
]


def index_body():
    pages = "".join(
        f'<li><a href="{f}">{html.escape(t)}</a> — {html.escape(d)}</li>'
        for (f, t), d in zip(
            PAGES[1:],
            [
                "the process before the fix, as a diagram.",
                "the security, availability and score-validity problems, in plain words.",
                "what the old harness did with harmless test inputs.",
                "the new process, a traceability matrix, and the remaining risk.",
                "old versus new on the same inputs, with charts.",
                "what changes for users, owner decisions and open questions.",
                "exact file and line references, commands and outputs (engineers only).",
            ],
        )
    )
    legend = (
        '<dl class="legend">'
        f'<dt>{badge_html("SCAN", [])}</dt><dd>Reported by RubberDuck\'s scan.</dd>'
        f'<dt>{badge_html("READ", [])}</dt><dd>Seen directly in the code; the appendix gives the file and line.</dd>'
        f'<dt>{badge_html("MEASURED", [])}</dt><dd>Produced by a command we ran; the appendix gives the command and the captured output.</dd>'
        f'<dt>{badge_html("NOT VERIFIED", [])}</dt><dd>A hypothesis. The appendix states the one thing that would check it. Never presented as fact.</dd>'
        "</dl>"
        "<p>Each badge carries an evidence ID (for example M4) that links to the appendix entry.</p>"
    )
    return (
        render_html(INDEX_BLOCKS)
        + f"<h2>Pages</h2><ol>{pages}</ol>"
        + f'<h2 id="legend" class="anchor-target">Evidence labels</h2>{legend}'
        + "<h2>Safety of the demonstrations</h2><p>All hostile behaviour was shown with harmless stand-ins only: a fake secret value, a temporary folder, and a short endless loop under a time limit. No real keys, no network calls, nothing destructive, nothing that persists. The old harness was only ever run in a separate process inside a throw-away temporary folder. No way of getting around the old list of allowed functions was built or published.</p>"
    )


def evidence_body():
    return (
        "<p>These are the baseline demonstrations against the old harness, read from the measured data. "
        "All of them used harmless stand-ins: a fake secret value, a temporary folder, and a loop under a time limit. "
        "Each ran in a separate process inside a throw-away temporary folder.</p>"
        '<div id="evidence-cards"><noscript>These cards are drawn from the measured data and need JavaScript to display.</noscript></div>'
        '<p class="section-no" id="data-stamp"></p>'
    )


def rollout_body():
    def li(items):
        return "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"

    b = []
    b.append("<h2>Behaviour changes and migration notes</h2>")
    b.append(
        li(
            [
                f"New optional keyword arguments on the benchmark: a per-attempt time limit (default 10 seconds), the number of attempts run in parallel (default the smaller of 8 and the CPU count, at most 32), and the sandbox option (separate process by default, or a container). Existing arguments and the evaluate call are unchanged. {badge_html('READ', ['R20', 'R22'])}",
                f"Per-attempt outcomes are now kept for each task, so failures can be explained. {badge_html('READ', ['R20'])}",
                f"Scores change and are not comparable with earlier runs: tests now run, imports and helpers are added, and correct answers stop failing. {badge_html('MEASURED', ['M4', 'M5', 'M7'])}",
                f"The headline becomes the mean pass@k (separate commit); the old figure stays available. {badge_html('READ', ['R22'])}",
                f"Speed: about {MS_W1:.0f} ms per attempt for starting a fresh process, so {COST_W1:.1f} s per task at {META['cost_n']} attempts with 1 worker, or {COST_WN:.2f} s with {W} workers, against {COST_OLD:.3f} s in-process before. {badge_html('MEASURED', ['M10'])}",
                f"Windows: only the time limit, empty environment and temporary folder apply; use the container option there. {badge_html('READ', ['R20', 'R26'])} {badge_html('NOT VERIFIED', ['NV4'])}",
                f"macOS: memory is not capped by the default option. {badge_html('MEASURED', ['M12'])}",
                f"The dataset is now loaded under its full name at a fixed revision; the old short name fails with the current dataset library. {badge_html('READ', ['R23'])} {badge_html('MEASURED', ['M13'])}",
                f"An internal helper that ran code in-process was removed. No code in this repository imported it {badge_html('MEASURED', ['M16'])}; outside code was not checked {badge_html('NOT VERIFIED', ['NV7'])}.",
                f"Models that return attempts together with a cost figure now score on their attempts instead of zero. {badge_html('MEASURED', ['M9'])}",
            ]
        )
    )
    b.append("<h2>Owner decisions</h2>")
    b.append(
        li(
            [
                "<strong>Default sandbox option: DECIDED 2026-12-17.</strong> The separate-process option is the default (no extra install; removes hangs, in-process takeover and inherited secrets). The container option stays available and documented as recommended for untrusted models. The separate-process option is not a complete security boundary.",
                "<strong>Score-semantics commit: DECIDED 2026-12-17, ship it.</strong> The headline becomes the mean pass@k; the old figure stays available as the any-pass rate. It remains a separate commit, so it can still be reverted on its own. Scores are not comparable with earlier runs.",
                "<strong>Dataset revision: DECIDED 2026-12-17, keep the fixed pin.</strong> openai/openai_humaneval at revision 7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544, the revision all measurements used. Updating it is a deliberate code change.",
            ]
        )
    )
    b.append("<h2>Open questions</h2>")
    b.append(
        li(
            [
                f"Seven of the {ROWS} dataset problems can never be evaluated: six names appear twice in the dataset and one is missing from the task list, and the loader takes the first match. {badge_html('MEASURED', ['M15'])} This change leaves that as it is.",
                "Should markdown fences around a model's reply be stripped before running it? Not changed here; the prompt asks the model not to use them.",
                "Should the container image be pinned by digest, and which Python version should it carry?",
            ]
        )
    )
    b.append(
        "<h2>Still not verified</h2><p>Each item states the one thing that would settle it.</p>"
    )
    b.append(
        "<ul>"
        + "".join(
            f'<li id="rollout-{k}">{html.escape(claim)} {badge_html("NOT VERIFIED", [k])}<br><em>Check:</em> {html.escape(check)}</li>'
            for k, (claim, check) in NOT_VERIFIED.items()
        )
        + "</ul>"
    )
    b.append("<h2>Phase 0 questions: outcomes</h2>")
    b.append(
        li(
            [
                f"U1. The test text only defines the checking function: {CHECK_DEF} of {ROWS} define it, {CHECK_CALL} call it; nothing in the old code added the call. {badge_html('MEASURED', ['M11'])}",
                f"U2. {IMPORT_PROMPTS} of {ROWS} prompts carry import lines (mostly type names) and {HELPER_PROMPTS} define helper functions; without them correct answers fail. {badge_html('MEASURED', ['M11', 'M7'])}",
                f"U3. Under the old harness a recursive function, a function calling a helper, an import and a class all fail; under the new one all pass. {badge_html('MEASURED', ['M8'])}",
                f"U4. False-failure rate of the old harness with the tests actually run: {U4_CHECK} of {ROWS} reference solutions ({U4_SHIPPED} as shipped). {badge_html('MEASURED', ['M7'])}",
                f"U5. Two return shapes exist across model classes; the shape with a cost figure scored zero. Whether live APIs return fewer attempts than requested is open. {badge_html('READ', ['R8'])} {badge_html('MEASURED', ['M9'])} {badge_html('NOT VERIFIED', ['NV6'])}",
                f"U6. Before this change there were no HumanEval tests beyond an import check, and one docs page. {badge_html('MEASURED', ['M16'])}",
                f"U7. Inside this repository the benchmark is imported only by the benchmarks package, the task list and the import test; the removed helper had no other users. {badge_html('MEASURED', ['M16'])}",
            ]
        )
    )
    return "\n".join(b)


def appendix_body():
    b = []
    b.append(
        "<p>Engineer's appendix. Old-code references are at the scanned commit "
        + html.escape(BASE)
        + "; new-code references are at the measured commit "
        + html.escape(META["head"][:9])
        + " and later.</p>"
    )
    b.append(
        '<h2>Call chain (old)</h2><pre>HumanEval.evaluate  (human_eval.py:111)\n  -> HumanEval.predict  (human_eval.py:129 -> 182)\n       -> model.generate_samples(prompt, n=self.n, temperature=0.8)  (199-201)\n       -> secure_exec(function + "\\n" + test_text)  (206)\n            -> compile(...)  (78)\n            -> exec(compiled_code, safe_globals, local_vars)  (80)   [V-04]\n                 safe_globals["__builtins__"]["math"] = __import__("math")  (71)   [V-04]</pre>'
    )
    b.append(
        "<h2>Call chain (new)</h2><pre>HumanEval.evaluate -> HumanEval.predict -> HumanEval._run_samples\n  -> build_program(prompt, completion, test, entry_point)\n  -> ThreadPoolExecutor(max_workers).map(run_candidate)\n       -> write candidate.py to a fresh temp dir\n       -> Popen([sys.executable, '-I', '-c', _LAUNCHER, ...], env={}, cwd=tmp, start_new_session=True)\n            (or docker run --network none --read-only --cap-drop ALL ...)\n       -> classify: passed | assertion_failed | timeout | runtime_error | syntax_error | harness_error</pre>"
    )
    b.append(
        "<h2>Code references (READ)</h2><table><thead><tr><th>ID</th><th>Location</th><th>What it shows</th></tr></thead><tbody>"
    )
    b.extend(
        f'<tr id="{k}" class="anchor-target"><th scope="row">{k}</th><td><code>{html.escape(loc)}</code></td><td>{html.escape(desc)}</td></tr>'
        for k, (loc, desc) in READS.items()
    )
    b.append("</tbody></table>")
    b.append(
        "<h2>Scan results (SCAN)</h2><table><thead><tr><th>ID</th><th>Result</th></tr></thead><tbody>"
    )
    b.extend(
        f'<tr id="{k}" class="anchor-target"><th scope="row">{k}</th><td>{html.escape(v)}</td></tr>'
        for k, v in SCANS.items()
    )
    b.append("</tbody></table>")
    b.append(
        f"<h2>Measurements (MEASURED)</h2><p>Environment: {html.escape(META['platform'])}, Python {html.escape(META['python'])}, {META['cpu_count']} CPUs; dataset {html.escape(META['dataset'])} at {html.escape(META['dataset_revision'])}; data generated {html.escape(META['generated_at'])} at commit {html.escape(META['head'][:9])}; old harness read from git at {html.escape(META['old_ref'])}.</p>"
    )
    for k, (title, cmd, output) in MEASURES.items():
        b.append(
            f'<section id="{k}" class="anchor-target group"><h3>{k}. {html.escape(title)}</h3><p><strong>Command</strong></p><pre>{html.escape(cmd)}</pre><p><strong>Captured output</strong></p><pre>{html.escape(output)}</pre></section>'
        )
    b.append(
        "<h2>Not verified (NOT VERIFIED)</h2><table><thead><tr><th>ID</th><th>Hypothesis</th><th>The one check that would settle it</th></tr></thead><tbody>"
    )
    b.extend(
        f'<tr id="{k}" class="anchor-target"><th scope="row">{k}</th><td>{html.escape(c)}</td><td><code>{html.escape(chk)}</code></td></tr>'
        for k, (c, chk) in NOT_VERIFIED.items()
    )
    b.append("</tbody></table>")
    importers = PHASE0["u7"]["importers"]
    b.append(
        "<h2>Importers before the change (U7)</h2><pre>"
        + html.escape("\n".join(importers))
        + "</pre><p>References to the removed helper at "
        + html.escape(BASE)
        + ":</p><pre>"
        + html.escape("\n".join(PHASE0["u7"]["secure_exec_references"]))
        + "</pre>"
    )
    b.append(
        "<h2>Tests</h2><p>New file <code>tests/test_benchmarks/test_human_eval_sandbox.py</code> (offline; fixture <code>tests/test_benchmarks/fixtures/humaneval_mini.json</code>, 3 tasks from the pinned revision). Existing tests that touch HumanEval: <code>tests/test_core/test_imports.py</code>.</p>"
    )
    tests = [
        ln.split("(")[0].replace("def ", "").strip()
        for ln in (REPO / "tests/test_benchmarks/test_human_eval_sandbox.py")
        .read_text()
        .splitlines()
        if ln.startswith("def test_")
    ]
    b.append("<pre>" + html.escape("\n".join(tests)) + "</pre>")
    b.append(
        "<h2>How to regenerate</h2><pre>"
        + html.escape(
            "# from the repo root, with deepeval installed (pip install -e .) plus datasets and pytest\n"
            "export DEEPEVAL_TELEMETRY_OPT_OUT=1\n"
            "python scripts/humaneval_phase0.py                  # -> data/phase0.json\n"
            "python scripts/humaneval_compare.py --harness old   # -> data/baseline.json (old harness only)\n"
            "python scripts/humaneval_compare.py --harness both  # -> data/results.json, data/results.js\n"
            "python reports/humaneval-sandbox/build.py           # -> the 8 pages, data/results.js, section-8.md\n"
            "pytest tests/test_benchmarks/test_human_eval_sandbox.py -q"
        )
        + "</pre><p>data/rescan.json and data/captures.json are written by hand from the RubberDuck results and one-off commands recorded in M12 to M14.</p>"
    )
    return "\n".join(b)


# --------------------------------------------------------------------------
# High-level pages must not contain paths, line numbers or code
# --------------------------------------------------------------------------

FORBIDDEN = [
    (re.compile(r"\.py\b"), "a .py file name"),
    (re.compile(r"\w/\w+\.\w+"), "a file path"),
    (re.compile(r":\d+\b"), "a line number"),
    (re.compile(r"\b(def|import|lambda)\s"), "Python code"),
    (re.compile(r"\w\(\)?\)|\w\([^)\s]*\)"), "a function call"),
    (re.compile(r"__\w+__"), "a dunder name"),
    (re.compile(r"`"), "inline code"),
]


def plain_text_of(blocks) -> str:
    return render_md(blocks)


def check_high_level(name, text):
    problems = [
        f"{name}: contains {why}: {m.group(0)!r}"
        for rx, why in FORBIDDEN
        for m in [rx.search(text)]
        if m
    ]
    if problems:
        raise SystemExit(
            "build.py: high-level text breaks the audience rule:\n  "
            + "\n  ".join(problems)
        )


def main() -> None:
    high_level = {
        "8.1": WORKFLOW_BLOCKS,
        "8.2": PROBLEM_BLOCKS,
        "8.3": FIX_BLOCKS,
        "8.4": VERIFY_BLOCKS,
    }
    for name, blocks in high_level.items():
        check_high_level(name, plain_text_of(blocks))
    check_high_level(
        "evidence", json.dumps(EVIDENCE) + json.dumps(VERIFICATION)
    )
    check_high_level(
        "svg", " ".join(t for t, _ in CURRENT_SVG_STEPS + NEW_SVG_STEPS)
    )

    # data/results.js: the measured data plus the rendered views
    payload = dict(RESULTS, view=VIEW, rescan=RESCAN)
    (DATA / "results.js").write_text(
        "window.RESULTS = "
        + json.dumps(payload, indent=1, sort_keys=True)
        + ";\n"
    )

    bodies = {
        "index.html": (
            index_body(),
            "What was wrong with how HumanEval runs model-written code, how it was fixed, and the measurements that show the fix works.",
        ),
        "workflow-current.html": (
            render_html(WORKFLOW_BLOCKS),
            "Section 8.1. How a model's code was run and scored before the fix.",
        ),
        "problem.html": (
            render_html(PROBLEM_BLOCKS),
            "Section 8.2. Three problems in one design: security, availability and score validity.",
        ),
        "evidence.html": (
            evidence_body(),
            "What the old harness actually did with harmless test inputs.",
        ),
        "fix.html": (
            render_html(FIX_BLOCKS),
            "Section 8.3. Each attempt runs in its own short-lived process, the tests are actually run, and every outcome is explained.",
        ),
        "verification.html": (
            render_html(VERIFY_BLOCKS),
            "Section 8.4. The same inputs through the old and the new harness.",
        ),
        "rollout.html": (
            rollout_body(),
            "What changes for users, what the owner needs to decide, and what is still open.",
        ),
        "appendix-code-map.html": (
            appendix_body(),
            "For engineers: exact locations, commands and captured outputs behind every label in this report.",
        ),
    }
    titles = dict(PAGES)
    for fname, (body, lede) in bodies.items():
        title = (
            "HumanEval code execution: problem, fix and evidence"
            if fname == "index.html"
            else titles[fname]
        )
        (HERE / fname).write_text(page(fname, title, body, html.escape(lede)))

    md = [
        "# Section 8: HumanEval code execution",
        "",
        f"Severity: CRITICAL (RubberDuck scan). Status: {STATUS_TEXT}.",
        "",
        "Evidence labels: **[SCAN]** reported by RubberDuck's scan; **[READ]** seen directly in the code; **[MEASURED]** produced by a command we ran; **[NOT VERIFIED]** a hypothesis, with the one check that would settle it. The IDs (R, S, M, NV) refer to the engineer's appendix of the HTML report, which holds the exact locations, commands and outputs.",
        "",
        "## 8.1 Current workflow",
        "",
        render_md(WORKFLOW_BLOCKS),
        "",
        "## 8.2 Why it is a bug and a vulnerability",
        "",
        render_md(PROBLEM_BLOCKS),
        "",
        "## 8.3 Proposed fix",
        "",
        render_md(FIX_BLOCKS),
        "",
        "## 8.4 How we show it is better",
        "",
        render_md(VERIFY_BLOCKS),
        "",
    ]
    md_text = "\n".join(md)
    check_high_level("section-8.md", md_text.replace("section-8", ""))
    (HERE / "section-8.md").write_text(md_text)
    print(
        "built", ", ".join(list(bodies) + ["section-8.md", "data/results.js"])
    )


if __name__ == "__main__":
    sys.exit(main())
