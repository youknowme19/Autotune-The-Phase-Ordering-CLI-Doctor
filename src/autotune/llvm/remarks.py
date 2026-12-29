"""
Lightweight LLVM optimization remarks collector using Clang's -fsave-optimization-record=yaml.
Zero external YAML library dependencies.
"""

from collections import Counter
import os
import re
import subprocess
import tempfile
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class OptimizationRemarksSummary(BaseModel):
    success: bool
    total_remarks: int = 0
    passed_count: int = 0
    missed_count: int = 0
    analysis_count: int = 0
    top_missed_passes: Dict[str, int] = Field(default_factory=dict)
    top_passed_passes: Dict[str, int] = Field(default_factory=dict)
    missed_vectorization_count: int = 0
    missed_unroll_count: int = 0
    missed_inline_count: int = 0
    error_message: Optional[str] = None


def parse_remarks_yaml(yaml_text: str) -> OptimizationRemarksSummary:
    """Parse LLVM YAML optimization record text into structured counts without PyYAML."""
    passed = 0
    missed = 0
    analysis = 0
    missed_passes: Counter[str] = Counter()
    passed_passes: Counter[str] = Counter()

    blocks = re.split(r"(?=^---\s*!(?:Passed|Missed|Analysis))", yaml_text, flags=re.M)
    for blk in blocks:
        m_kind = re.match(r"^---\s*!(Passed|Missed|Analysis)", blk)
        if not m_kind:
            continue
        kind = m_kind.group(1)
        m_pass = re.search(r"^Pass:\s*['\"]?([A-Za-z0-9_.-]+)", blk, flags=re.M)
        pass_name = m_pass.group(1) if m_pass else "unknown"
        if kind == "Passed":
            passed += 1
            passed_passes[pass_name] += 1
        elif kind == "Missed":
            missed += 1
            missed_passes[pass_name] += 1
        else:
            analysis += 1

    return OptimizationRemarksSummary(
        success=True,
        total_remarks=passed + missed + analysis,
        passed_count=passed,
        missed_count=missed,
        analysis_count=analysis,
        top_missed_passes=dict(missed_passes.most_common(8)),
        top_passed_passes=dict(passed_passes.most_common(8)),
        missed_vectorization_count=sum(v for k, v in missed_passes.items() if "vectorize" in k.lower()),
        missed_unroll_count=sum(v for k, v in missed_passes.items() if "unroll" in k.lower()),
        missed_inline_count=sum(v for k, v in missed_passes.items() if "inline" in k.lower()),
    )


def collect_optimization_remarks(
    clang_path: str,
    source_path: str,
    opt_level: str = "-O3",
    extra_flags: Optional[List[str]] = None,
    timeout_seconds: float = 20.0,
) -> OptimizationRemarksSummary:
    """Compile `source_path` with -fsave-optimization-record=yaml and summarize LLVM remarks."""
    if not os.path.exists(source_path):
        return OptimizationRemarksSummary(success=False, error_message=f"Source not found: {source_path}")

    with tempfile.TemporaryDirectory() as tmpdir:
        obj_path = os.path.join(tmpdir, "out.o")
        rec_path = os.path.join(tmpdir, "remarks.opt.yaml")
        cmd = [
            clang_path,
            opt_level,
            "-c",
            os.path.abspath(source_path),
            "-o",
            obj_path,
            "-fsave-optimization-record=yaml",
            f"-foptimization-record-file={rec_path}",
        ]
        if extra_flags:
            cmd.extend(extra_flags)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_seconds)
            if r.returncode != 0 or not os.path.exists(rec_path):
                return OptimizationRemarksSummary(success=False, error_message=r.stderr.strip()[:400])
            with open(rec_path, "r", encoding="utf-8", errors="replace") as f:
                return parse_remarks_yaml(f.read())
        except Exception as exc:
            return OptimizationRemarksSummary(success=False, error_message=str(exc))
