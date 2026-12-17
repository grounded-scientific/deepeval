"""Run one HumanEval candidate program in a separate, short-lived process.

Why this module exists
----------------------
HumanEval scores a model by running the code it writes. That code is
untrusted: it comes from a model, and the dataset's test text is pasted into
the same program. This module runs each program in its own child process,
never in the evaluator's process, and reports what happened as one of a small
set of outcomes (see ``CandidateResult.status``).

What each backend protects against (read this before choosing one)
------------------------------------------------------------------
``sandbox="subprocess"`` (default):

* the program runs in a fresh ``python -I`` child process, so it cannot reach
  the evaluator's memory, objects, API clients or loaded modules;
* the child gets an empty environment, so API keys and other secrets in the
  evaluator's environment variables are not inherited;
* the working directory is a fresh temporary directory that is deleted
  afterwards; stdin is closed and no extra file descriptors are inherited;
* a hard wall-clock timeout kills the whole process group (POSIX);
* on POSIX, resource limits are set in the child before the program runs:
  CPU seconds, maximum file size, open files, number of processes, no core
  dumps, and address space where the OS enforces it (Linux does; macOS
  refuses address-space limits, so memory is NOT capped there);
* stdout/stderr are read with a size cap, so a print flood cannot exhaust the
  evaluator's memory.

It is NOT a complete security boundary. The child runs as the same OS user
as the evaluator, so a hostile program can still read any file that user can
read (for example ``~/.aws/credentials`` or ``~/.netrc``), open network
connections, and write files the user can write. On Windows there is no
``resource`` module: only the timeout, the empty environment and the
temporary directory apply. For models you do not trust, use
``sandbox="docker"``.

``sandbox="docker"``: runs the same program in a throw-away container with
no network, a read-only root filesystem, all Linux capabilities dropped,
``no-new-privileges``, a process limit, a memory limit, a non-root user, and
the temporary directory mounted as the only writable path. This is the
recommended backend for untrusted models. It requires a working ``docker``
CLI and an image that contains ``python`` (default ``python:3.12-slim``).

How a program is run
--------------------
The program is written to ``candidate.py`` inside the temporary directory. A
small fixed launcher (``_LAUNCHER`` below, passed with ``-c``) applies the
resource limits, then imports ``candidate`` as an ordinary module and reports
how the import ended. The launcher reads a one-time token from stdin before
importing, and prefixes its report with it, so a program that merely exits
with status 0 (for example by calling ``sys.exit(0)`` before the tests run)
is not mistaken for a pass. This library never calls ``exec``/``eval``/
``compile`` on model output.
"""

from __future__ import annotations

import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Tuple

PASSED = "passed"
ASSERTION_FAILED = "assertion_failed"
TIMEOUT = "timeout"
RUNTIME_ERROR = "runtime_error"
SYNTAX_ERROR = "syntax_error"
HARNESS_ERROR = "harness_error"

STATUSES: Tuple[str, ...] = (
    PASSED,
    ASSERTION_FAILED,
    TIMEOUT,
    RUNTIME_ERROR,
    SYNTAX_ERROR,
    HARNESS_ERROR,
)

SANDBOX_BACKENDS: Tuple[str, ...] = ("subprocess", "docker")

DEFAULT_TIMEOUT = 10.0
DEFAULT_MEMORY_MB = 1024
DEFAULT_MAX_PROCESSES = 64
DEFAULT_MAX_FILE_MB = 16
DEFAULT_MAX_OPEN_FILES = 64
DEFAULT_OUTPUT_LIMIT = 64 * 1024
DEFAULT_DOCKER_IMAGE = "python:3.12-slim"

# Characters kept from the end of stderr/stdout on the result object.
_TAIL_CHARS = 2000

_MODULE_NAME = "candidate"
_PROGRAM_FILE = _MODULE_NAME + ".py"

# The launcher runs inside the child process. It is a fixed string that never
# contains model output; the model's program is only ever imported from disk.
# argv: <workdir> <cpu_seconds> <memory_bytes> <file_bytes> <open_files> <procs>
_LAUNCHER = r"""
import importlib
import os
import sys
import traceback
_token = sys.stdin.readline().strip()
sys.stdin.close()
_workdir = sys.argv[1]
_cpu, _mem, _fsize, _nofile, _nproc = (int(v) for v in sys.argv[2:7])
_applied = []
try:
    import resource
except ImportError:
    resource = None
if resource is not None:
    for _name, _value in (
        ("RLIMIT_CORE", 0),
        ("RLIMIT_CPU", _cpu),
        ("RLIMIT_FSIZE", _fsize),
        ("RLIMIT_NOFILE", _nofile),
        ("RLIMIT_NPROC", _nproc),
        ("RLIMIT_AS", _mem),
    ):
        _res = getattr(resource, _name, None)
        if _res is None or _value <= 0:
            continue
        try:
            _soft, _hard = resource.getrlimit(_res)
            if _hard != resource.RLIM_INFINITY and _hard < _value:
                _value = _hard
            resource.setrlimit(_res, (_value, _value))
            _applied.append(_name)
        except (ValueError, OSError):
            pass
os.write(1, ("\n%s:limits:%s\n" % (_token, ",".join(_applied))).encode())
sys.dont_write_bytecode = True
sys.path.insert(0, _workdir)
_status = "passed"
try:
    importlib.import_module("candidate")
except AssertionError:
    _status = "assertion_failed"
    traceback.print_exc()
except SyntaxError:
    _status = "syntax_error"
    traceback.print_exc()
except BaseException:
    _status = "runtime_error"
    traceback.print_exc()
try:
    sys.stdout.flush()
    sys.stderr.flush()
except BaseException:
    pass
try:
    os.write(1, ("\n%s:status:%s\n" % (_token, _status)).encode())
finally:
    os._exit(0)
"""


@dataclass(frozen=True)
class CandidateResult:
    """Outcome of running one candidate program.

    ``status`` is one of ``STATUSES``. ``stderr_tail``/``stdout_tail`` hold at
    most the last ~2000 characters of each stream (launcher markers removed).
    ``limits_applied`` lists the POSIX resource limits the OS accepted.
    """

    status: str
    stderr_tail: str = ""
    stdout_tail: str = ""
    returncode: Optional[int] = None
    duration_s: float = 0.0
    backend: str = "subprocess"
    limits_applied: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def passed(self) -> bool:
        return self.status == PASSED


class _CappedReader(threading.Thread):
    """Drain a pipe, keeping the first ``head`` bytes and the last ``limit``."""

    _HEAD = 4096

    def __init__(self, stream, limit: int):
        super().__init__(daemon=True)
        self._stream = stream
        self._limit = max(1024, limit)
        self._head = bytearray()
        self._buf = bytearray()
        self.truncated = False

    def run(self) -> None:
        try:
            while True:
                chunk = self._stream.read(8192)
                if not chunk:
                    break
                room = self._HEAD - len(self._head)
                if room > 0:
                    self._head += chunk[:room]
                    chunk = chunk[room:]
                self._buf += chunk
                if len(self._buf) > self._limit:
                    del self._buf[: len(self._buf) - self._limit]
                    self.truncated = True
        except (OSError, ValueError):
            pass

    def text(self) -> str:
        sep = b"\n[... output truncated ...]\n" if self.truncated else b""
        return (self._head + sep + self._buf).decode("utf-8", errors="replace")


def _child_env(extra: Optional[Mapping[str, str]]) -> Dict[str, str]:
    env: Dict[str, str] = {}
    if os.name == "nt":
        # Python cannot start on Windows without SYSTEMROOT.
        for key in ("SYSTEMROOT", "SystemRoot"):
            if key in os.environ:
                env[key] = os.environ[key]
    if extra:
        env.update(extra)
    return env


def _launcher_args(
    workdir: str,
    timeout: float,
    memory_mb: int,
    max_file_mb: int,
    max_open_files: int,
    max_processes: int,
) -> List[str]:
    cpu_seconds = max(1, int(timeout) + 1)
    return [
        workdir,
        str(cpu_seconds),
        str(int(memory_mb) * 1024 * 1024 if memory_mb else 0),
        str(int(max_file_mb) * 1024 * 1024 if max_file_mb else 0),
        str(int(max_open_files or 0)),
        str(int(max_processes or 0)),
    ]


def build_docker_command(
    workdir: str,
    container_name: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    memory_mb: int = DEFAULT_MEMORY_MB,
    max_processes: int = DEFAULT_MAX_PROCESSES,
    max_file_mb: int = DEFAULT_MAX_FILE_MB,
    max_open_files: int = DEFAULT_MAX_OPEN_FILES,
    image: str = DEFAULT_DOCKER_IMAGE,
    docker_executable: str = "docker",
) -> List[str]:
    """Return the ``docker run`` argv used by the container backend."""
    mount = "/sandbox"
    return [
        docker_executable,
        "run",
        "--rm",
        "-i",
        "--name",
        container_name,
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        str(max_processes),
        "--memory",
        f"{int(memory_mb)}m",
        "--memory-swap",
        f"{int(memory_mb)}m",
        "--cpus",
        "1",
        "--user",
        "65534:65534",
        "-v",
        f"{workdir}:{mount}:rw",
        "--workdir",
        mount,
        image,
        "python",
        "-I",
        "-c",
        _LAUNCHER,
        *_launcher_args(
            mount, timeout, memory_mb, max_file_mb, max_open_files, 0
        ),
    ]


def _parse_output(
    token: str, stdout: str
) -> Tuple[Optional[str], Tuple[str, ...], str]:
    status: Optional[str] = None
    limits: Tuple[str, ...] = ()
    kept: List[str] = []
    for line in stdout.splitlines():
        if line.startswith(token + ":status:"):
            value = line[len(token) + 8 :]
            status = value if value in STATUSES else None
        elif line.startswith(token + ":limits:"):
            value = line[len(token) + 8 :]
            limits = tuple(v for v in value.split(",") if v)
        else:
            kept.append(line)
    return status, limits, "\n".join(kept).strip("\n")


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except OSError:
            pass


def run_candidate(
    program: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    sandbox: str = "subprocess",
    memory_mb: int = DEFAULT_MEMORY_MB,
    max_processes: int = DEFAULT_MAX_PROCESSES,
    max_file_mb: int = DEFAULT_MAX_FILE_MB,
    max_open_files: int = DEFAULT_MAX_OPEN_FILES,
    output_limit: int = DEFAULT_OUTPUT_LIMIT,
    env: Optional[Mapping[str, str]] = None,
    docker_image: str = DEFAULT_DOCKER_IMAGE,
) -> CandidateResult:
    """Run ``program`` in a separate process and classify the outcome.

    ``program`` is plain Python source: in HumanEval it is the prompt's import
    header, the model's function, the dataset's test text and a final
    ``check(<entry_point>)`` call. It is written to a file in a fresh
    temporary directory and imported by a child interpreter; it is never
    executed in the calling process.

    ``env`` is an explicit allow-list of environment variables for the child;
    by default the child's environment is empty. See the module docstring for
    what each ``sandbox`` backend does and does not protect against.
    """
    if sandbox not in SANDBOX_BACKENDS:
        raise ValueError(
            f"sandbox must be one of {SANDBOX_BACKENDS}, got {sandbox!r}"
        )
    if timeout is None or timeout <= 0:
        raise ValueError("timeout must be a positive number of seconds")

    started = time.monotonic()
    token = secrets.token_hex(16)
    workdir = tempfile.mkdtemp(prefix="deepeval-humaneval-")
    container_name = None
    try:
        with open(
            os.path.join(workdir, _PROGRAM_FILE), "w", encoding="utf-8"
        ) as fh:
            fh.write(program)

        if sandbox == "docker":
            docker = shutil.which("docker")
            if docker is None:
                return CandidateResult(
                    status=HARNESS_ERROR,
                    stderr_tail="sandbox='docker' requested but no docker CLI was found on PATH",
                    duration_s=time.monotonic() - started,
                    backend=sandbox,
                )
            # The container user (65534) must be able to read the program and
            # write in the mounted directory.
            os.chmod(workdir, 0o777)
            os.chmod(os.path.join(workdir, _PROGRAM_FILE), 0o644)
            container_name = f"deepeval-humaneval-{uuid.uuid4().hex[:12]}"
            argv = build_docker_command(
                workdir,
                container_name,
                timeout=timeout,
                memory_mb=memory_mb,
                max_processes=max_processes,
                max_file_mb=max_file_mb,
                max_open_files=max_open_files,
                image=docker_image,
                docker_executable=docker,
            )
            # The docker CLI needs the parent's environment (DOCKER_HOST,
            # PATH, ...); the container itself does not inherit it.
            child_env = None
        else:
            argv = [
                sys.executable,
                "-I",
                "-c",
                _LAUNCHER,
                *_launcher_args(
                    workdir,
                    timeout,
                    memory_mb,
                    max_file_mb,
                    max_open_files,
                    max_processes,
                ),
            ]
            child_env = _child_env(env)

        popen_kwargs = dict(
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=workdir,
            env=child_env,
            close_fds=True,
        )
        if os.name == "posix":
            popen_kwargs["start_new_session"] = True
        else:
            popen_kwargs["creationflags"] = getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0
            )

        try:
            proc = subprocess.Popen(argv, **popen_kwargs)
        except OSError as exc:
            return CandidateResult(
                status=HARNESS_ERROR,
                stderr_tail=f"could not start the sandbox process: {exc}",
                duration_s=time.monotonic() - started,
                backend=sandbox,
            )

        out_reader = _CappedReader(proc.stdout, output_limit)
        err_reader = _CappedReader(proc.stderr, output_limit)
        out_reader.start()
        err_reader.start()
        try:
            proc.stdin.write((token + "\n").encode())
            proc.stdin.close()
        except (BrokenPipeError, OSError):
            pass

        timed_out = False
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc)
            if container_name is not None:
                subprocess.run(
                    [
                        shutil.which("docker") or "docker",
                        "kill",
                        container_name,
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=30,
                )
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        if os.name == "posix" and not timed_out:
            # Reap anything the program left running in its process group.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
        out_reader.join(timeout=2)
        err_reader.join(timeout=2)

        reported, limits, stdout_text = _parse_output(token, out_reader.text())
        stderr_text = err_reader.text()
        if timed_out:
            status = TIMEOUT
        elif reported is not None:
            status = reported
        else:
            # The child ended without the launcher's report: the program
            # called os._exit, was killed by a resource limit, or the
            # sandbox itself failed to start the interpreter.
            status = RUNTIME_ERROR
            rc = proc.returncode
            if rc is not None and rc < 0:
                stderr_text += f"\n[sandbox] child killed by signal {-rc}"
            elif sandbox == "docker" and rc in (125, 126, 127):
                status = HARNESS_ERROR
            else:
                stderr_text += (
                    f"\n[sandbox] child exited with code {rc} before the "
                    "tests finished"
                )
        return CandidateResult(
            status=status,
            stderr_tail=stderr_text[-_TAIL_CHARS:],
            stdout_tail=stdout_text[-_TAIL_CHARS:],
            returncode=proc.returncode,
            duration_s=time.monotonic() - started,
            backend=sandbox,
            limits_applied=limits,
        )
    except OSError as exc:
        return CandidateResult(
            status=HARNESS_ERROR,
            stderr_tail=f"sandbox I/O error: {exc}",
            duration_s=time.monotonic() - started,
            backend=sandbox,
        )
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
