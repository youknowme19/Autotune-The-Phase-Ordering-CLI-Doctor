"""Comprehensive statistical validation tests for paired Student-t, Holm-Bonferroni, and edge cases."""

import math
import pytest

from autotune.benchmark.paired import (
    compute_paired_stats,
    holm_bonferroni_adjust,
    student_t_two_sided_p_value,
)


@pytest.mark.parametrize(
    "df,t_crit",
    [
        (1, 12.706205),
        (4, 2.776445),
        (5, 2.570582),
        (10, 2.228139),
        (20, 2.085963),
        (30, 2.042272),
    ],
)
def test_student_t_two_sided_p_value_against_reference_table(df, t_crit):
    p = student_t_two_sided_p_value(t_crit, df=df)
    assert abs(p - 0.05) < 5e-4, f"Expected ~0.05 for df={df}, t={t_crit}, got {p}"


def test_holm_bonferroni_adjust_significant_ties_and_boundaries():
    assert holm_bonferroni_adjust([]) == []
    adj = holm_bonferroni_adjust([0.04, 0.01, 0.03, 0.20])
    # Sorted: 0.01*4=0.04, 0.03*3=0.09, 0.04*2=0.09 (monotonic), 0.20*1=0.20
    assert adj == pytest.approx([0.09, 0.04, 0.09, 0.20])

    # Ties & boundaries
    tied = holm_bonferroni_adjust([0.0, 0.02, 0.02, 1.0])
    assert tied[0] == 0.0
    assert tied[1] == pytest.approx(0.06)
    assert tied[2] == pytest.approx(0.06)
    assert tied[3] == 1.0

    # NaN / inf handled safely
    bad = holm_bonferroni_adjust([float("nan"), float("inf"), 0.01])
    assert bad[0] == 1.0
    assert bad[1] == 1.0
    assert bad[2] == pytest.approx(0.03)


def test_zero_variance_identical_samples_no_false_win():
    same = [50_000_000] * 10
    res = compute_paired_stats(same, same, warmup_runs=3, power_source="AC")
    assert res.paired_speedup == 1.0
    assert res.paired_mean_diff_ms == 0.0
    assert res.paired_median_diff_ms == 0.0
    assert res.paired_p_value == 1.0
    assert res.diff_ci95_ms == [0.0, 0.0]


def test_empty_and_invalid_observations_never_produce_false_win():
    empty = compute_paired_stats([], [], power_source="AC")
    assert empty.pairs == 0
    assert empty.paired_p_value == 1.0

    neg = compute_paired_stats([100, -5], [50, 50], power_source="AC")
    assert neg.pairs == 0
    assert neg.paired_p_value == 1.0
    assert any("Invalid" in w for w in neg.warnings)


def test_median_paired_difference_uses_true_pair_diffs():
    # Pair diffs (ms): [10, 10, 10, 10, 100] -> median diff MUST be 10.0, mean diff MUST be 28.0
    b = [110_000_000, 120_000_000, 130_000_000, 140_000_000, 250_000_000]
    c = [100_000_000, 110_000_000, 120_000_000, 130_000_000, 150_000_000]
    res = compute_paired_stats(b, c, power_source="AC")
    assert res.paired_median_diff_ms == pytest.approx(10.0)
    assert res.paired_mean_diff_ms == pytest.approx(28.0)
