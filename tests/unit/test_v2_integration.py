"""Integration tests for exact Student-t paired confirmation and remarks-guided seeding."""

import json
import os

from autotune.analysis.ast import ASTNodeSummary
from autotune.analysis.features import CompactCodeFeatures
from autotune.benchmark.paired import compute_paired_stats, student_t_two_sided_p_value
from autotune.llm.client import HeuristicSeedClient
from autotune.llvm.remarks import (
    OptimizationRemarksSummary,
    collect_optimization_remarks,
    parse_remarks_yaml,
)


def test_student_t_two_sided_p_value_matches_reference():
    # Known exact critical value: df=4, t=2.776445 -> two-sided p = 0.05
    p = student_t_two_sided_p_value(2.776445, df=4)
    assert abs(p - 0.05) < 1e-3
    assert student_t_two_sided_p_value(0.0, df=10) == 1.0
    assert student_t_two_sided_p_value(5.0, df=0) == 1.0


def test_paired_stats_uses_student_t_method_and_median_diff():
    b = [100_000_000, 102_000_000, 101_000_000, 103_000_000, 101_500_000]
    c = [90_000_000, 91_000_000, 90_500_000, 92_000_000, 90_800_000]
    res = compute_paired_stats(b, c, warmup_runs=3, power_source="AC")
    assert res.methodology["p_value_method"] == "paired_two_sided_student_t"
    assert res.methodology["degrees_of_freedom"] == 4
    assert res.paired_median_diff_ms > 0
    assert res.paired_p_value < 0.01


def test_heuristic_seed_client_uses_remarks_deterministically():
    summary = ASTNodeSummary(
        lines_of_code=20,
        loop_count=2,
        nested_loop_max_depth=2,
        function_count=1,
        call_count=0,
        int_ops=5,
        float_ops=5,
        bitwise_ops=0,
        array_accesses=6,
        pointer_derefs=0,
        has_arrays_or_pointers=True,
        has_math_lib=False,
        estimated_memory_intensity=0.3,
        estimated_compute_intensity=0.5,
    )
    features = CompactCodeFeatures(filename="conv2d.c", summary=summary, suggested_focus_areas=["loops"])
    remarks = OptimizationRemarksSummary(
        success=True,
        total_remarks=40,
        missed_count=15,
        missed_vectorization_count=6,
        top_missed_passes={"gvn": 8, "regalloc": 5, "slp-vectorizer": 6},
    )
    seeds = HeuristicSeedClient().generate_candidates(features, count=8, remarks_summary=remarks)
    pass_lists = [s.passes for s in seeds]
    from autotune.llvm.passes import KNOWN_VALID_PASSES

    assert "default<Os>" not in KNOWN_VALID_PASSES
    assert "default<Oz>" not in KNOWN_VALID_PASSES
    assert ["default<O3>"] in pass_lists
    assert any("vector-combine" in p for p in pass_lists)
    assert any("default<O2>" in p for p in pass_lists)
    assert not any("default<Os>" in p or "default<Oz>" in p for p in pass_lists)


def test_remarks_missing_file_and_malformed_yaml():
    missing = collect_optimization_remarks("/usr/bin/clang", "/nonexistent/file.c")
    assert missing.success is False
    parsed = parse_remarks_yaml(":::not valid yaml::: {{{")
    assert parsed.success is True
    assert parsed.total_remarks == 0
