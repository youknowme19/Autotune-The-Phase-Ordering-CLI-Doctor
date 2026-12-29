"""
Controlled interleaved A/B/B/A paired benchmarking with power-source detection.

Note: This module detects and reports power source and uses interleaved paired
execution to reduce drift bias. It does NOT control OS CPU frequency governors
or disable hardware DVFS.
"""

import math
import platform
import statistics
import subprocess
import time
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from autotune.sandbox.executor import SandboxExecutor


def detect_power_source() -> str:
    """Best-effort detection of host power source ('AC', 'BATTERY', or 'UNKNOWN')."""
    sys_name = platform.system()
    try:
        if sys_name == "Darwin":
            r = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=3)
            if r.returncode == 0:
                out = r.stdout
                if "AC Power" in out:
                    return "AC"
                if "Battery Power" in out:
                    return "BATTERY"
        elif sys_name == "Linux":
            import glob
            for path in glob.glob("/sys/class/power_supply/AC*/online") + glob.glob("/sys/class/power_supply/ACAD*/online"):
                with open(path, "r", encoding="utf-8") as f:
                    return "AC" if f.read().strip() == "1" else "BATTERY"
    except Exception:
        pass
    return "UNKNOWN"


class PairedBenchmarkResult(BaseModel):
    baseline_samples_ns: List[int] = Field(default_factory=list)
    candidate_samples_ns: List[int] = Field(default_factory=list)
    baseline_median_ms: float = 0.0
    candidate_median_ms: float = 0.0
    baseline_mean_ms: float = 0.0
    candidate_mean_ms: float = 0.0
    baseline_stdev_ms: float = 0.0
    candidate_stdev_ms: float = 0.0
    baseline_cv_pct: float = 0.0
    candidate_cv_pct: float = 0.0
    paired_speedup: float = 1.0
    paired_mean_diff_ms: float = 0.0
    paired_t_stat: float = 0.0
    paired_p_value: float = 1.0
    diff_ci95_ms: List[float] = Field(default_factory=list)
    power_source: str = "UNKNOWN"
    warmup_runs: int = 3
    pairs: int = 0
    methodology: Dict[str, object] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)


def compute_paired_stats(
    baseline_samples_ns: List[int],
    candidate_samples_ns: List[int],
    *,
    warmup_runs: int = 3,
    power_source: Optional[str] = None,
) -> PairedBenchmarkResult:
    """Compute paired statistical summary from equal-length interleaved sample lists."""
    n = min(len(baseline_samples_ns), len(candidate_samples_ns))
    b_ns = list(baseline_samples_ns[:n])
    c_ns = list(candidate_samples_ns[:n])
    ps = power_source or detect_power_source()
    warnings: List[str] = []
    if ps == "BATTERY":
        warnings.append("Running on BATTERY power; AC power is recommended for controlled benchmarks.")

    if n == 0:
        return PairedBenchmarkResult(power_source=ps, warmup_runs=warmup_runs, warnings=warnings)

    b_ms = [x / 1e6 for x in b_ns]
    c_ms = [x / 1e6 for x in c_ns]
    diffs = [b - c for b, c in zip(b_ms, c_ms)]

    b_med = statistics.median(b_ms)
    c_med = statistics.median(c_ms)
    b_mean = statistics.mean(b_ms)
    c_mean = statistics.mean(c_ms)
    b_std = statistics.stdev(b_ms) if n > 1 else 0.0
    c_std = statistics.stdev(c_ms) if n > 1 else 0.0
    b_cv = (b_std / b_mean * 100.0) if b_mean > 0 else 0.0
    c_cv = (c_std / c_mean * 100.0) if c_mean > 0 else 0.0

    d_mean = statistics.mean(diffs)
    d_std = statistics.stdev(diffs) if n > 1 else 0.0
    se = (d_std / math.sqrt(n)) if (n > 1 and d_std > 0) else 0.0
    t_stat = (d_mean / se) if se > 0 else 0.0
    # Normal approximation for two-sided p-value (exact for large n; documented explicitly)
    p_val = math.erfc(abs(t_stat) / math.sqrt(2.0)) if se > 0 else (1.0 if d_mean == 0 else 0.0)
    margin = 1.96 * se if se > 0 else 0.0

    if b_cv > 15.0 or c_cv > 15.0:
        warnings.append("High timing dispersion (CV > 15%); result should be treated as inconclusive.")

    return PairedBenchmarkResult(
        baseline_samples_ns=b_ns,
        candidate_samples_ns=c_ns,
        baseline_median_ms=round(b_med, 3),
        candidate_median_ms=round(c_med, 3),
        baseline_mean_ms=round(b_mean, 3),
        candidate_mean_ms=round(c_mean, 3),
        baseline_stdev_ms=round(b_std, 3),
        candidate_stdev_ms=round(c_std, 3),
        baseline_cv_pct=round(b_cv, 2),
        candidate_cv_pct=round(c_cv, 2),
        paired_speedup=round((b_med / c_med), 3) if c_med > 0 else 1.0,
        paired_mean_diff_ms=round(d_mean, 3),
        paired_t_stat=round(t_stat, 3),
        paired_p_value=round(p_val, 6),
        diff_ci95_ms=[round(d_mean - margin, 3), round(d_mean + margin, 3)],
        power_source=ps,
        warmup_runs=warmup_runs,
        pairs=n,
        methodology={
            "schedule": "interleaved_abba",
            "dvfs_controlled": False,
            "p_value_method": "paired_two_sided_normal_approx",
            "subprocess_spawn_overhead_included": True,
        },
        warnings=warnings,
    )


def run_interleaved_paired_benchmark(
    baseline_bin: str,
    candidate_bin: str,
    *,
    workload_path: Optional[str] = None,
    binary_args: Optional[List[str]] = None,
    pairs: int = 10,
    warmup_runs: int = 3,
    timeout_seconds: float = 10.0,
) -> PairedBenchmarkResult:
    """Run interleaved A/B/B/A paired benchmark runs and return full statistics."""
    executor = SandboxExecutor(default_timeout_seconds=timeout_seconds)
    for _ in range(max(1, warmup_runs)):
        executor.execute(baseline_bin, workload_path=workload_path, binary_args=binary_args)
        executor.execute(candidate_bin, workload_path=workload_path, binary_args=binary_args)

    b_samples: List[int] = []
    c_samples: List[int] = []
    for i in range(pairs):
        order = ("base", "cand") if (i % 2 == 0) else ("cand", "base")
        for tag in order:
            target = baseline_bin if tag == "base" else candidate_bin
            t0 = time.perf_counter_ns()
            res = executor.execute(target, workload_path=workload_path, binary_args=binary_args)
            elapsed = time.perf_counter_ns() - t0
            if not res.success:
                return PairedBenchmarkResult(
                    power_source=detect_power_source(),
                    warmup_runs=warmup_runs,
                    pairs=len(c_samples),
                    warnings=[f"{tag} execution failed during paired benchmark: {res.error_message}"],
                )
            if tag == "base":
                b_samples.append(elapsed)
            else:
                c_samples.append(elapsed)

    return compute_paired_stats(b_samples, c_samples, warmup_runs=warmup_runs)
