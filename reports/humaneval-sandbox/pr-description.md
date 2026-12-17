## Summary

Fixes RubberDuck finding V-04 (DANGEROUS_BUILTIN + TAINTED_FLOW, **critical**): HumanEval ran model-written code with `exec` inside the evaluator's own process. Status: **closed: RubberDuck re-scan confirmed** (details under Evidence).

```diff
 HumanEval.evaluate
   predict
     model.generate_samples(n=200)
-    for sample: secure_exec(sample + test_text)      # exec() in-process, trimmed builtins,
-                                                     # no timeout, errors swallowed
+    _normalise_samples()                             # (samples, cost) tuples unwrapped
+    _run_samples()  ThreadPoolExecutor(max_workers)
+      build_program(prompt header + sample + test_text + "check(<entry_point>)")
+      sandbox.run_candidate(program, timeout, sandbox="subprocess" | "docker")
+        python -I child, env={}, fresh temp cwd, close_fds, new session,
+        rlimits (CPU, FSIZE, NOFILE, NPROC, AS where enforced), capped output,
+        timeout -> killpg; status: passed | assertion_failed | timeout |
+        runtime_error | syntax_error | harness_error
+    self.outcomes[task] = Counter(status)
-  pass_at_k(self.n, c, k)
+  pass_at_k(len(samples), c, min(k, len(samples)))
-overall_accuracy = tasks with any pass / tasks
+overall_accuracy = mean pass@k            # separate commit; old value -> any_pass_rate
```

Commits, in order, so each can be reviewed or reverted on its own:

1. `fix(human_eval)`: the sandbox, the explicit `check()` call, prompt headers, classified outcomes, sample-shape handling, pinned dataset (`openai/openai_humaneval@7dce6050…`), docs. `secure_exec` removed (no importers in the repo).
2. `feat(human_eval)!`: headline becomes the mean pass@k (**owner approved**). Kept as its own commit so it can still be reverted alone.
3. `test(human_eval)`: offline tests (3-task fixture, no network).
4. `docs(report)`: `reports/humaneval-sandbox/` (offline HTML report, `section-8.md`), `scripts/humaneval_compare.py`, `scripts/humaneval_phase0.py`.

**Walkthrough deck:** [`reports/humaneval-sandbox/explainer.html`](https://github.com/grounded-scientific/deepeval/blob/fix/humaneval-sandbox/reports/humaneval-sandbox/explainer.html) is a 13-slide interactive explainer for reviewers new to the change. Open the file in a browser; it works offline, with no CDN. It covers:

- what HumanEval is;
- the two problems, each followed directly by its fix: code ran in-process, and the tests were never called;
- the sandbox;
- why do-nothing answers scored 100%, shown with the exact program the old grader ran;
- how the program is built now, with `check(entry_point)` appended;
- mean pass@k versus "any attempt passed", with an interactive widget;
- the measured before/after.

Terms marked ⓘ show implementation details on hover. Every number is read from `data/results.js`.

New optional keyword arguments: `timeout=10.0`, `max_workers=None` (min(8, CPUs), cap 32), `sandbox="subprocess"`. `tasks`, `n`, `verbose_mode` and `evaluate(model, k=...)` are unchanged.

**Changelog note: HumanEval scores before and after this change are NOT comparable.** Tests are now actually run, the prompt's imports and helpers are included, samples run in a real interpreter, and (commit 2) the headline is the mean pass@k instead of the share of tasks with any pass.

## Evidence

Same inputs through the old harness (read from git at 895258baa, run in a child process in a throw-away temp dir) and the new one. Harmless canaries only. Produced by `scripts/humaneval_compare.py --harness both`, on macOS arm64, Python 3.12, 157 reachable tasks.

| Control | Before | After |
|---|---|---|
| Negative control: `return None` for every task | **100%** | **0%** (152 assertion_failed, 5 runtime_error) |
| Positive control: dataset reference solutions | **87.9%** (138/157); 34/164 fail once `check()` runs | **100%** (157/157) |
| Sample that loops forever | still running at 10 s; killed by outer watchdog | `timeout` at 3 s; the rest of the run continues |
| Sample reads `CANARY_SECRET` from parent env | plain `import os` refused by the allow-list (bypass not attempted) | not visible |
| 1 correct / 1 wrong / 1 crash / 1 syntax error | 3 of 4 "pass" (the wrong and crashing ones too) | 1 each: passed, assertion_failed, runtime_error, syntax_error (+ timeout) |
| LiteLLM/gateway `(samples, cost)` return, 4 correct | score **0** | score 1.0 |
| Recursion / helper call / `import` / `class` | all fail (NameError, ImportError) | all pass |
| Cost, n=200 | 0.014 s/task in-process | 4.27 s/task with 1 worker, 0.75 s with 8 (~21 ms per sample) |

```text
before: pytest tests/test_benchmarks tests/test_core/test_imports.py   -> 29 passed
after:  pytest tests/test_benchmarks tests/test_core/test_imports.py   -> 54 passed, 1 skipped (docker not installed)
```

RubberDuck re-scan: the same repository scan (`bugs_vulnerabilities` profile) at 4097f330 **no longer reports V-04**. There are 0 DANGEROUS_BUILTIN and 0 TAINTED_FLOW findings in `deepeval/benchmarks/`; the 13 remaining DANGEROUS_BUILTIN hits repo-wide are all in test integration apps. Exact-file analysis of `human_eval.py` and `sandbox.py`: no code-evaluation sink (claims clm_281f7b08354a4893, clm_2dcc7d060a014561). Before the fix: `sink.command_execution 'exec'` at human_eval.py:80 (claim clm_388104ac09524949).

New scan hits in this PR, triaged:

| Hit | Where | Verdict |
|---|---|---|
| UNSAFE_FUNCTION `Popen` / `subprocess.run` | `sandbox.py` | Intended. This is the isolation; the command line is fixed, model text only goes to a file, and RubberDuck's taint analysis finds no source reaching it |
| SILENT_EXCEPTION ×2 | `sandbox.py` kill paths | Intended. The process may already have exited |
| PLACEHOLDER_LITERAL | docstrings | False positive |
| UNRESOLVED_IMPORT `datasets` | `human_eval.py` | Pre-existing (optional dependency, not declared) |
| code_execution into old `secure_exec` | `scripts/humaneval_compare.py` | Deliberate: dev-only baseline measurement, run in a child process in a temp dir with canaries |
| XSS / REGEX_DOS hints | report assets | False positives: escaped HTML and simple regexes over the report's own text |

## Merge Danger

**Door:** two-way

Each commit reverts cleanly. The one thing that cannot be undone is that scores published after this change differ from earlier ones. That is intended, and the changelog note above says so.

**Blast Radius:** HumanEval users

- **Scores change.** Most models will score differently, often lower, because tests now run. The headline semantics change in commit 2.
- **Speed.** Each sample costs about 20 ms for process start-up; with the default 8 workers a 200-sample task takes under 1 s.
- **Isolation limits.** The default `subprocess` backend is **not a complete security boundary**: it runs as the same OS user, so it can read that user's files and use the network. A write outside the temp dir succeeded in testing. macOS does not enforce the memory cap. Windows gets only timeout, empty env and temp dir. Docs and the module docstring recommend `sandbox="docker"` for untrusted models. The Docker backend is **not exercised** in this PR (no Docker on the test machine).
- **Dataset id.** It changes to `openai/openai_humaneval` at a pinned revision; the bare id fails on `datasets` 5.x.
- **Removed helper.** `secure_exec` is removed; it was a module-level helper with no importers in the repo. Importers outside the repo were not checked.

Owner decisions (all decided 2026-12-17): default backend **`subprocess`** (docker stays opt-in, recommended for untrusted models); **ship** the score-semantics commit; **keep** the fixed dataset revision pin. Open: 7 of 164 dataset problems are unreachable through `HumanEvalTask` (6 duplicated entry points + `f`); this PR does not change that.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
