"""Execution reliability and safety hardening tests for SandboxExecutor and correctness validators."""

import os
import stat
import sys

from autotune.benchmark.correctness import ExactOutputValidator
from autotune.sandbox.executor import SandboxExecutionResult, SandboxExecutor


def _make_script(tmp_path, name: str, body: str) -> str:
    p = tmp_path / name
    p.write_text(f"#!{sys.executable}\n{body}\n", encoding="utf-8")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


def test_excessive_stdout_is_truncated_without_deadlock(tmp_path):
    script = _make_script(
        tmp_path,
        "flood.py",
        "import sys\nchunk = b'A' * 65536\nfor _ in range(192):\n    sys.stdout.buffer.write(chunk)\nsys.stdout.buffer.flush()\n",
    )
    res = SandboxExecutor(default_timeout_seconds=10.0).execute(script)
    assert res.success is True
    assert "[TRUNCATED: stdout exceeded 10MB limit]" in res.stdout
    assert len(res.stdout) < 11 * 1024 * 1024


def test_timeout_terminates_process_group(tmp_path):
    script = _make_script(
        tmp_path,
        "hang.py",
        "import time\ntime.sleep(30)\n",
    )
    res = SandboxExecutor(default_timeout_seconds=0.5).execute(script)
    assert res.success is False
    assert res.timed_out is True
    assert res.exit_code == -1


def test_signal_crash_is_classified_and_rejected(tmp_path):
    script = _make_script(
        tmp_path,
        "crash.py",
        "import os, signal\nos.kill(os.getpid(), signal.SIGABRT)\n",
    )
    res = SandboxExecutor(default_timeout_seconds=5.0).execute(script)
    assert res.success is False
    assert "SIGABRT" in (res.error_message or "")


def test_incorrect_candidate_output_is_rejected():
    baseline = SandboxExecutionResult(success=True, stdout="42\n", stderr="", exit_code=0)
    candidate = SandboxExecutionResult(success=True, stdout="43\n", stderr="", exit_code=0)
    verdict = ExactOutputValidator().verify(baseline, candidate)
    assert verdict.is_correct is False
    assert verdict.verdict.value == "INCORRECT"


def test_missing_binary_fails_safely(tmp_path):
    missing = os.path.join(str(tmp_path), "does_not_exist.bin")
    res = SandboxExecutor().execute(missing)
    assert res.success is False
    assert res.exit_code == -1
    assert "Binary not found" in (res.error_message or "")


def test_large_stdin_child_never_reads_times_out_cleanly(tmp_path):
    workload = tmp_path / "big_input.txt"
    workload.write_text("X" * (2 * 1024 * 1024), encoding="utf-8")
    script = _make_script(
        tmp_path,
        "ignore_stdin.py",
        "import time\ntime.sleep(10)\n",
    )
    res = SandboxExecutor(default_timeout_seconds=0.5).execute(script, workload_path=str(workload))
    assert res.success is False
    assert res.timed_out is True


def test_simultaneous_stdout_and_stderr_flood_no_deadlock(tmp_path):
    script = _make_script(
        tmp_path,
        "both_flood.py",
        "import sys\nchunk = b'B' * 65536\nfor _ in range(20):\n    sys.stdout.buffer.write(chunk)\n    sys.stderr.buffer.write(chunk)\nsys.stdout.buffer.flush()\nsys.stderr.buffer.flush()\n",
    )
    res = SandboxExecutor(default_timeout_seconds=10.0).execute(script)
    assert res.success is True
    assert len(res.stdout) == 20 * 65536
    assert len(res.stderr) == 20 * 65536


def test_early_child_exit_with_large_stdin(tmp_path):
    workload = tmp_path / "big_input2.txt"
    workload.write_text("Y" * (2 * 1024 * 1024), encoding="utf-8")
    script = _make_script(
        tmp_path,
        "early_exit.py",
        "print('done')\n",
    )
    res = SandboxExecutor(default_timeout_seconds=5.0).execute(script, workload_path=str(workload))
    assert res.success is True
    assert res.stdout.strip() == "done"
