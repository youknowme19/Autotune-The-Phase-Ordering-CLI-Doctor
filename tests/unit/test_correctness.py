"""
Unit tests for CorrectnessValidator and fitness gating rejection.
"""

import pytest

from autotune.benchmark.correctness import (
    CorrectnessValidator,
    ExactOutputValidator,
    ExitCodeValidator,
    StdoutValidator,
    ValidationVerdict,
)
from autotune.benchmark.models import BenchmarkResult, BenchmarkEnvironmentMetadata, ExecutionMetrics
from autotune.llvm.compiler import CompilationResult
from autotune.llvm.passes import PassSequence
from autotune.sandbox.executor import SandboxExecutionResult
from autotune.search.fitness import FitnessEvaluator
from autotune.search.individual import Individual


def test_correctness_matching():
    validator = CorrectnessValidator()
    base = SandboxExecutionResult(success=True, stdout="Result: 42\n", exit_code=0)
    cand = SandboxExecutionResult(success=True, stdout="Result: 42\n", exit_code=0)

    res = validator.validate(base, cand)
    assert res.is_correct


def test_correctness_divergence():
    validator = CorrectnessValidator()
    base = SandboxExecutionResult(success=True, stdout="Result: 42\n", exit_code=0)
    cand = SandboxExecutionResult(success=True, stdout="Result: 999\n", exit_code=0)

    res = validator.validate(base, cand)
    assert not res.is_correct
    assert "divergence" in res.reason.lower()


def test_correctness_failed_execution_rejection():
    validator = CorrectnessValidator()
    base = SandboxExecutionResult(success=True, stdout="Result: 42\n", exit_code=0)
    cand = SandboxExecutionResult(
        success=False, stdout="", exit_code=-1, error_message="Segmentation fault"
    )

    res = validator.validate(base, cand)
    assert not res.is_correct

    ind = Individual(sequence=PassSequence(passes=["mem2reg"]))
    comp_res = CompilationResult(success=True)
    evaluated = FitnessEvaluator.evaluate(ind, comp_res, res, None)

    assert not evaluated.is_valid
    assert evaluated.fitness in (float("-inf"), float("inf"))
    assert evaluated.error_message is not None


def test_correctness_diff_assigned_infinite_fitness():
    validator = CorrectnessValidator()
    base = SandboxExecutionResult(success=True, stdout="Expected Output: 100\n", exit_code=0)
    cand = SandboxExecutionResult(success=True, stdout="Incorrect Output: 555\n", exit_code=0)

    res = validator.validate(base, cand)
    assert not res.is_correct

    ind = Individual(sequence=PassSequence(passes=["mem2reg", "gvn"]))
    comp_res = CompilationResult(success=True)
    evaluated = FitnessEvaluator.evaluate(ind, comp_res, res, None)

    assert evaluated.fitness in (float("-inf"), float("inf"))
    assert not evaluated.correctness_success
    assert not evaluated.is_valid


def test_sandbox_executor_signal_error_propagation():
    from unittest.mock import MagicMock, patch
    from autotune.sandbox.executor import SandboxExecutor

    executor = SandboxExecutor()

    mock_proc = MagicMock()
    mock_proc.returncode = -11  # SIGSEGV
    mock_proc.communicate.return_value = ("", "Segmentation fault (core dumped)")

    with patch("subprocess.Popen", return_value=mock_proc), patch("os.path.exists", return_value=True):
        res = executor.execute("/fake/path/binary")
        assert not res.success
        assert res.exit_code == -11
        assert res.error_message is not None
        assert "SIGSEGV" in res.error_message
        assert "Segmentation fault" in res.error_message


def test_sandbox_executor_positive_signal_error_propagation():
    from unittest.mock import MagicMock, patch
    from autotune.sandbox.executor import SandboxExecutor

    executor = SandboxExecutor()

    mock_proc = MagicMock()
    mock_proc.returncode = 133  # 128 + 5 = SIGTRAP
    mock_proc.communicate.return_value = ("", "Trace/breakpoint trap")

    with patch("subprocess.Popen", return_value=mock_proc), patch("os.path.exists", return_value=True):
        res = executor.execute("/fake/path/binary")
        assert not res.success
        assert res.exit_code == 133
        assert res.error_message is not None
        assert "SIGTRAP" in res.error_message
        assert "Trace/breakpoint trap" in res.error_message


@pytest.mark.parametrize("strategy", [ExitCodeValidator, StdoutValidator, ExactOutputValidator])
@pytest.mark.parametrize("candidate_success", [True, False])
@pytest.mark.parametrize("baseline_error", [None, "Baseline timed out"])
def test_failed_baseline_is_inconclusive(strategy, candidate_success, baseline_error):
    baseline = SandboxExecutionResult(
        success=False,
        stdout="partial output",
        stderr="baseline diagnostic",
        exit_code=0 if baseline_error else 1,
        error_message=baseline_error,
        timed_out=baseline_error is not None,
    )
    candidate = SandboxExecutionResult(
        success=candidate_success,
        stdout=baseline.stdout,
        stderr="candidate diagnostic",
        exit_code=0 if candidate_success else -11,
        error_message=None if candidate_success else "Candidate crashed",
    )

    result = CorrectnessValidator(strategy=strategy()).validate(baseline, candidate)
    assert not result.is_correct
    assert not result.is_valid
    assert result.verdict == ValidationVerdict.INCONCLUSIVE
    assert result.reason.startswith("BASELINE_FAILURE:")
    assert "Candidate crashed" not in result.reason
    assert (baseline_error or "exit code 1") in result.reason
    assert result.baseline_exit_code == baseline.exit_code
    assert result.candidate_exit_code == candidate.exit_code
    assert result.baseline_stdout == baseline.stdout
    assert result.candidate_stdout == candidate.stdout
    assert result.baseline_stderr == baseline.stderr
    assert result.candidate_stderr == candidate.stderr


@pytest.mark.parametrize("strategy", [ExitCodeValidator, StdoutValidator, ExactOutputValidator])
def test_successful_baseline_candidate_paths_are_unchanged(strategy):
    validator = CorrectnessValidator(strategy=strategy())
    baseline = SandboxExecutionResult(success=True, stdout="Result: 42", exit_code=0)
    matching = SandboxExecutionResult(success=True, stdout="Result: 42", exit_code=0)
    failed = SandboxExecutionResult(success=False, exit_code=-11, error_message="Candidate crashed")
    mismatch = SandboxExecutionResult(
        success=True, stdout="Result: 99", exit_code=1 if strategy is ExitCodeValidator else 0
    )

    assert validator.validate(baseline, matching).is_valid
    failure_result = validator.validate(baseline, failed)
    assert failure_result.verdict == ValidationVerdict.INCORRECT
    assert failure_result.reason.startswith("Candidate execution failed:")
    mismatch_result = validator.validate(baseline, mismatch)
    assert mismatch_result.verdict == ValidationVerdict.INCORRECT
    assert not mismatch_result.reason.startswith("BASELINE_FAILURE:")
