"""Unit tests for interleaved paired benchmarking and LLVM optimization remarks parsing."""

import os

from autotune.benchmark.paired import compute_paired_stats, detect_power_source
from autotune.llvm.compiler import CompilerDriver
from autotune.llvm.remarks import collect_optimization_remarks, parse_remarks_yaml


def test_compute_paired_stats_improvement_and_battery_warning():
    b = [100_000_000, 102_000_000, 101_000_000, 100_500_000, 101_500_000]
    c = [80_000_000, 81_000_000, 80_500_000, 79_500_000, 80_200_000]
    res = compute_paired_stats(b, c, warmup_runs=3, power_source="BATTERY")
    assert res.pairs == 5
    assert res.paired_speedup > 1.2
    assert res.paired_p_value < 0.01
    assert res.methodology["schedule"] == "interleaved_abba"
    assert res.methodology["dvfs_controlled"] is False
    assert any("BATTERY" in w for w in res.warnings)


def test_detect_power_source_returns_valid_enum():
    assert detect_power_source() in ("AC", "BATTERY", "UNKNOWN")


def test_parse_remarks_yaml_counts_categories():
    sample = """--- !Passed
Pass:            inline
Name:            Inlined
--- !Missed
Pass:            loop-vectorize
Name:            MissedDetails
--- !Missed
Pass:            loop-unroll
Name:            UnrollMissed
--- !Analysis
Pass:            loop-vectorize
Name:            AnalysisInfo
"""
    s = parse_remarks_yaml(sample)
    assert s.success is True
    assert s.total_remarks == 4
    assert s.passed_count == 1
    assert s.missed_count == 2
    assert s.analysis_count == 1
    assert s.missed_vectorization_count == 1
    assert s.missed_unroll_count == 1


def test_collect_optimization_remarks_live_clang():
    driver = CompilerDriver()
    if not driver.clang_path or not os.path.exists(driver.clang_path):
        return
    res = collect_optimization_remarks(driver.clang_path, "examples/gemv/kernel.c", opt_level="-O3")
    assert res.success is True
    assert res.total_remarks > 0
