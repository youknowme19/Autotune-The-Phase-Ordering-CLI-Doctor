"""Integration tests for Holm-Bonferroni gating and true A/B/B/A interleaved pairing."""

from unittest.mock import patch

from autotune.benchmark.paired import holm_bonferroni_adjust, run_interleaved_paired_benchmark
from autotune.sandbox.executor import SandboxExecutionResult
from autotune.services.doctor import classify_candidate_outcome


def test_holm_bonferroni_rejects_candidate_significant_only_before_correction():
    raw_p = 0.02  # Significant unadjusted (< 0.05)
    family_size = 5
    adj_p = holm_bonferroni_adjust([raw_p] + [1.0] * (family_size - 1))[0]
    assert adj_p == 0.10

    unadjusted_outcome = classify_candidate_outcome(
        correctness_pass=True, confirmed_speedup=1.15, p_value=raw_p, candidate_cv_pct=3.0
    )
    adjusted_outcome = classify_candidate_outcome(
        correctness_pass=True, confirmed_speedup=1.15, p_value=adj_p, candidate_cv_pct=3.0
    )
    assert unadjusted_outcome == "PERFORMANCE_IMPROVED"
    assert adjusted_outcome == "PERFORMANCE_INCONCLUSIVE"


def test_interleaved_benchmark_executes_true_abba_and_excludes_warmups():
    calls = []

    def fake_execute(self, binary_path, workload_path=None, binary_args=None):
        calls.append(binary_path)
        return SandboxExecutionResult(success=True, stdout="OK", stderr="", exit_code=0)

    with patch("autotune.benchmark.paired.SandboxExecutor.execute", fake_execute):
        res = run_interleaved_paired_benchmark("BASE", "CAND", pairs=2, warmup_runs=1)

    # First 2 calls are warmup (BASE, CAND); next 4 calls MUST be A, B, B, A
    assert calls == ["BASE", "CAND", "BASE", "CAND", "CAND", "BASE"]
    assert res.pairs == 2
    assert len(res.baseline_samples_ns) == 2
    assert len(res.candidate_samples_ns) == 2
