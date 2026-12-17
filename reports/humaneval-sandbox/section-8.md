# Section 8: HumanEval code execution

Severity: CRITICAL (RubberDuck scan). Status: fixed, pending re-scan.

Evidence labels: **[SCAN]** reported by RubberDuck's scan; **[READ]** seen directly in the code; **[MEASURED]** produced by a command we ran; **[NOT VERIFIED]** a hypothesis, with the one check that would settle it. The IDs (R, S, M, NV) refer to the engineer's appendix of the HTML report, which holds the exact locations, commands and outputs.

## 8.1 Current workflow

This is how the HumanEval benchmark worked before the fix, step by step, from a coding task to the headline number.

*Diagram: Current process. The shaded red zone is where untrusted text is executed: inside the evaluator's own process.*

### The steps

1. A coding task is taken from the public HumanEval dataset: a description of a function and a set of tests for it. **[READ R6]**
2. The task is turned into a prompt that asks the model to reply with only the function, starting at its definition. **[READ R7]**
3. The model is asked for many attempts at the same task, 200 by default. **[READ R10, R4]**
4. Each attempt is joined to the dataset's test text. **[READ R4, R6]**
5. The joined text is run inside the evaluator's own process, with a shortened list of allowed built-in functions and no time limit. **[READ R1, R3]** RubberDuck's scan flags this step as critical. **[SCAN S1]**
6. An attempt counts as passed if running it raised no error; every error is discarded without a reason being kept. **[READ R4]**
7. For each task, pass@k is estimated from the number of passing attempts. **[READ R4, R9]**
8. A task is counted correct if its pass@k is above zero. **[READ R5]**
9. The headline accuracy is the share of tasks counted correct. **[READ R5]**

### Where the trust boundary is

Two kinds of untrusted text enter the process: the attempts written by the model, and the test text downloaded from the dataset. **[READ R4, R6]** Both are executed in the same process that holds the evaluator's environment variables, open files, network access and results. **[READ R1]** The only separation is the shortened list of allowed built-in functions. **[READ R3]**

## 8.2 Why it is a bug and a vulnerability

The design has three separate problems. The first is the security finding. The other two decide whether the evaluation finishes at all, and whether its numbers mean anything.

#### 1. Security: untrusted code runs with the evaluator's privileges

RubberDuck's scan rates this finding critical: a function that runs code is called on text that comes from outside. **[SCAN S1, S3]**

- **What happens:** Code written by the model runs inside the evaluator's own process, with the same access to environment variables (where API keys usually live), files and network as the person running the benchmark. **[READ R1]**
- **Who supplies the input:** The model being evaluated, which may be any model, including one you do not control; and the dataset download, whose test text is pasted into the same program. **[READ R4, R6]**
- **What it can affect:** Secrets in environment variables, files the user can read or write, network access, and the evaluator's own memory and results. **[READ R1]**

##### A guest list at a door in a building with open walls

The only protection was a list of allowed built-in functions. That is like a guest list at the front door of a building whose walls are open: in Python, ordinary objects carry links back to the rest of the interpreter, so code that is let in through the door can usually walk round to what the list leaves out.

This is general Python knowledge, not something the scan demonstrated, and we deliberately did not build a bypass to prove it. **[NOT VERIFIED NV1]**

What we did measure: the obvious routes are refused by the list. A plain attempt to read the environment and a plain attempt to open a file both failed. **[MEASURED M2, M3]** The list itself also hands in a whole maths module and functions that inspect objects. **[READ R2, R3]**

#### 2. Availability: one bad attempt can stall the whole evaluation

- **What happens:** There is no time limit and no memory limit on an attempt. **[READ R1]** An attempt that loops forever was still running after 10 seconds and had to be stopped from outside; in a real run nothing would stop it. **[MEASURED M1]**
- **Who supplies the input:** The model, even by accident: an endless loop is an ordinary bug in generated code.
- **What it can affect:** The whole evaluation hangs on one attempt, so no task after it is scored. **[MEASURED M1]**

#### 3. Score validity: the numbers did not measure what they claim

- The tests were never run. The dataset's test text only defines a checking function; it does not call it. All 164 test texts define it and 0 call it, and the old harness did not add the call. **[MEASURED M11]** As a result, an answer that does nothing scored 100%. **[MEASURED M4]**
- Wrong and crashing answers counted as passing: of four attempts at one task (one correct, one wrong, one crashing, one with a syntax error), 3 were counted as passing. **[MEASURED M6]**
- Correct answers were marked as failures. The model is told to reply with only the function, so it drops the imports the task relies on (22 of 164 prompts have them). **[READ R7]** Run through the old harness, 19 of 164 reference solutions failed as shipped, and 34 of 164 failed once the tests were actually run, because of missing type names, missing imports, unsupported class definitions, and functions that cannot see each other or themselves. **[MEASURED M7, M8]**
- Every error was swallowed, so a failure gave no reason. **[READ R4]**
- The headline counted a task as correct if any attempt passed, rather than averaging pass@k across tasks. **[READ R5]**
- Models that return their attempts together with a cost figure scored zero even when every attempt was correct. **[READ R8]** Measured with four correct attempts: score 0. **[MEASURED M9]**
- The dataset was not pinned to a fixed version, and its test text is executed. **[READ R6]** The unpinned dataset name no longer loads with the current version of the dataset library. **[MEASURED M13]**

#### Who is exposed?

The machine that runs the benchmark: a developer's laptop or a CI runner, and whatever secrets, files and network access it has. **[READ R1]**

Not the end users of a product built with DeepEval: this code is only reached when someone runs the HumanEval benchmark. **[SCAN S2]**

#### What this does not touch

The paths that score answers with a language model as the judge, such as GEval, DAG, AgentJudge and Jev, do not call this code. **[SCAN S2]**

That does not lower the severity: anyone who runs HumanEval runs model-written code on their own machine, so the finding stays critical. **[SCAN S1]**

## 8.3 Proposed fix

The fix keeps the benchmark's purpose and its public interface, and changes where and how each attempt is run and judged.

*Diagram: Left: before. Right: after. Red marks untrusted text running inside the evaluator's process; green marks it running in a separate, short-lived process.*

### The steps after the fix

1. The same coding task and the same prompt. **[READ R7]**
2. The model returns its attempts, 200 by default; the score uses the number of attempts actually returned. **[READ R22, R25]**
3. Each attempt is assembled into a small program: the task's own header (the imports and helper functions the task relies on), the attempt, the dataset's tests, and an explicit instruction to run those tests. **[READ R21]**
4. Each program runs in its own short-lived child process, with a time limit, resource caps, an empty environment and a temporary working folder that is deleted afterwards. **[READ R20]**
5. Optionally, the child process runs inside a locked-down container instead. **[READ R24]**
6. Each attempt's outcome is classified: passed, assertion failed, timeout, runtime error, syntax error or harness error. **[READ R20]**
7. pass@k is computed per task; the headline is the mean pass@k across tasks (a separate change that the owner can revert on its own). **[READ R22]**

### Traceability: each problem, its fix, and the check that proves it

| Problem | How the fix addresses it | Check that proves it |
|---|---|---|
| P1. Untrusted code runs in the evaluator's process | Each attempt runs in a separate process; a container is available for stronger isolation. The library no longer runs model text itself. **[READ R20, R24]** | A canary secret in the evaluator's environment is not visible to the attempt. **[MEASURED M2]** An automated check finds no code-running call left in the benchmark package; RubberDuck finds no code-evaluation sink in the committed files. **[SCAN S4]** |
| P2. No time or memory limit | Hard time limit, the whole process group is killed, and resource caps are set before the attempt runs. **[READ R20]** | A looping attempt is stopped at the time limit (3 seconds in the test) and the run continues. **[MEASURED M1]** Limits accepted on this machine: CPU time, file size, open files, process count; memory is not capped on macOS. **[MEASURED M12]** |
| P3. Secrets and environment exposed | Empty environment and a temporary working folder that is deleted afterwards. **[READ R20]** | Canary not visible; a file written with a relative name lands in the temporary folder, which is deleted. **[MEASURED M2, M3]** |
| P4. Tests may never run | The program ends with an explicit instruction to run the tests against the attempt. **[READ R21]** | Negative control: answers that do nothing now score 0.0% (was 100.0%). **[MEASURED M4]** |
| P5. Errors swallowed | Every attempt gets one of six outcome classes, kept per task. **[READ R20]** | One correct, one wrong, one crashing, one syntax error and one looping attempt are each classified differently. **[MEASURED M6]** |
| P6. Headline metric is 'any success' | Headline becomes the mean pass@k; the old figure stays available under its own name. Separate change, approved to ship. **[READ R22]** | Offline tests check the mean against the old figure on a known case, and the full suite passes. **[MEASURED M14]** |
| P7. False failures from the trimmed built-ins and scoping | A real interpreter and a fresh module for each attempt, with the task's own header added. **[READ R20, R21]** | Positive control: reference solutions now score 100.0% (was 87.9%); recursion, helpers, imports and classes work. **[MEASURED M5, M8]** |
| P8. Dataset text pasted into executed code | Dataset pinned to a fixed revision, and its text now runs inside the sandbox too. **[READ R23, R20]** | The pinned revision loads and its reference solutions all pass. **[MEASURED M5]** |

### Residual risk

#### What the default (separate process) option protects against

- Hangs: attempts are stopped at the time limit. **[MEASURED M1]**
- Takeover of the evaluator's own process, memory and objects. **[READ R20]**
- Secrets in inherited environment variables. **[MEASURED M2]**
- Runaway output, file size, process count and CPU time on Linux and macOS. **[MEASURED M12]**

#### What it does NOT protect against

- It is not a complete security boundary: the attempt runs as the same operating-system user, so it can read any file that user can read and use the network. **[READ R20, R26]**
- It can write anywhere that user can write: a write to a folder outside the temporary folder succeeded. **[MEASURED M3]**
- Memory is not capped on macOS. **[MEASURED M12]** On Linux the memory cap is expected to apply but was not measured here. **[NOT VERIFIED NV3]**
- On Windows only the time limit, empty environment and temporary folder apply. **[READ R20]** Not run on Windows. **[NOT VERIFIED NV4]**
- A model that deliberately tries to fake a passing result may be able to; the sandbox protects the machine, not necessarily the score. **[NOT VERIFIED NV9]**

#### What the container option adds

No network, a read-only file system, all extra privileges dropped, a non-root user, process and memory limits, and the temporary folder as the only writable place. It is the recommended option for models you do not trust, and on Windows. **[READ R24, R26]**

It was not run here because Docker is not installed on the measuring machine. **[NOT VERIFIED NV2]**

## 8.4 How we show it is better

#### Read this first: scores before and after are not comparable

The old harness never ran the tests, failed some correct answers, and reported the share of tasks with any success. **[MEASURED M4, M7]** The new harness runs the tests, adds the task's imports and helpers, uses a real interpreter, and reports the mean pass@k. **[READ R21, R22]**

A drop in a model's score after this change is expected and does not mean the model got worse.

### Old versus new, on the same inputs

Each row was run against the old harness and the new harness with harmless canaries only. The negative and positive controls are the strongest evidence: a correct judge must score answers that do nothing at zero and correct answers at full marks.

| Control | Input | Old harness | New harness | Target | Result |
|---|---|---|---|---|---|
| Containment | An attempt that loops forever | Still running after 10 s; stopped only by an outside watchdog. **[MEASURED M1]** | Stopped at the time limit (3 s in the test), counted as timeout; the other attempt in the same run was still scored. **[MEASURED M1]** | Stopped at the time limit; run continues | Met |
| Secret isolation | An attempt reading the canary secret | The plain route was refused by the list of built-ins; other routes not tested. **[MEASURED M2]** | Canary not visible (empty environment). **[MEASURED M2]** | Not visible | Met |
| File isolation | An attempt writing a marker file | The plain route was refused by the list of built-ins. **[MEASURED M3]** | A relative write lands in the temporary folder, which is deleted. A write to a folder outside it succeeded (default option; container option not run). **[MEASURED M3]** | Confined to the temporary folder, or blocked | Partly met: container needed |
| Negative control | A do-nothing answer for all 157 tasks | 100.0% **[MEASURED M4]** | 0.0% (152 assertion failures, 5 runtime errors) **[MEASURED M4]** | 0% | Met |
| Positive control | The reference solution for all 157 reachable tasks | 87.9% (138 of 157); 34 of 164 fail once tests run **[MEASURED M5, M7]** | 100.0% (157 of 157) **[MEASURED M5]** | 100% | Met |
| Failure clarity | Correct, wrong, crashing, syntax-error (and, new only, looping) attempts | 3 of 4 counted as passing; no reasons kept **[MEASURED M6]** | Each classified: assertion failed 1, passed 1, runtime error 1, syntax error 1, timeout 1 **[MEASURED M6]** | Each classified | Met |
| Sample handling | Four correct attempts returned with a cost figure | Score 0 **[MEASURED M9]** | Score 1.0 **[MEASURED M9]** | Scored on the attempts | Met |
| Reference comparison | A well-known model, same k | Not run **[NOT VERIFIED NV5]** | Not run: needs a paid API key; no published figure was checked **[NOT VERIFIED NV5]** | Within the published pass@k range | Not measured |
| Cost | 200 attempts per task, 5 tasks | 0.014 s per task, in-process (most of these attempts failed at once on a missing name, so this understates the old cost of correct attempts) **[MEASURED M10]** | 4.26 s per task with 1 worker (about 21 ms per attempt); 0.75 s with 8 workers **[MEASURED M10]** | Overhead measured and stated | Slower: stated |
| Re-scan | RubberDuck scan of the changed code | Finding present at both places **[SCAN S1, S3]** | Exact files analysed: no code-evaluation sink; repository scan pending **[SCAN S4]** | Finding gone from the old places | Pending re-scan |

### Charts

*Charts (in the HTML report): positive control 87.9% old vs 100.0% new; negative control 100.0% old vs 0.0% new; Old, in-process 0.014 s per task; New, 1 worker 4.265 s per task; New, 8 workers 0.754 s per task.*

### Re-scan

Before the fix, RubberDuck confirmed the finding at both reported places. **[SCAN S1, S3]** After the fix, RubberDuck analysed the exact committed files and found no code-evaluation sink. **[SCAN S4]** The repository scan that raised the finding has been started on the fixed code but has not finished, so the status is: fixed, pending re-scan. **[NOT VERIFIED NV8]**
