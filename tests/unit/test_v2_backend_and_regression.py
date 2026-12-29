"""Automated verification tests for V2 backend CodeGen, cache schema v2, and regression protection."""

import json
import os
import subprocess
from unittest.mock import MagicMock, patch

from autotune.llvm.compiler import CompilerDriver
from autotune.llvm.passes import PassSequence
from autotune.reporting.prescription import PrescriptionBuilder
from autotune.search.persistent_cache import CACHE_SCHEMA_VERSION, PersistentCacheManager


def test_emit_executable_uses_o3_backend_without_middle_end_rerun(tmp_path):
    driver = CompilerDriver()
    bc = tmp_path / "dummy.bc"
    out_bin = tmp_path / "out.bin"
    bc.write_bytes(b"BC")

    captured = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = list(cmd)
        out_bin.write_bytes(b"\x00")
        m = MagicMock()
        m.returncode = 0
        m.stdout = ""
        m.stderr = ""
        return m

    with patch("subprocess.run", side_effect=fake_run):
        res = driver.emit_executable(str(bc), str(out_bin))

    assert res.success is True
    assert "-O3" in captured["cmd"]
    assert "-Xclang" in captured["cmd"]
    assert "-disable-llvm-optzns" in captured["cmd"]


def test_emit_executable_preserves_unoptimized_ir_when_opt_is_empty(tmp_path):
    """End-to-end LLVM proof: -O3 -Xclang -disable-llvm-optzns does not rerun middle-end constant folding."""
    driver = CompilerDriver()
    if not driver.opt_path or not os.path.exists(driver.opt_path):
        return

    src = tmp_path / "preserve.c"
    raw_bc = tmp_path / "raw.bc"
    ll_out = tmp_path / "preserved.ll"
    # Volatile prevents removal only if middle-end runs; here plain dead branch stays unless middle-end runs.
    src.write_text("int compute(int x) { return x * 0 + 42; }\n", encoding="utf-8")
    assert driver.compile_bitcode(str(src), str(raw_bc)).success

    # Compile with -O3 -Xclang -disable-llvm-optzns to LLVM IR: mul x, 0 MUST still exist (middle-end NOT rerun)
    r = subprocess.run(
        [driver.clang_path, "-O3", "-Xclang", "-disable-llvm-optzns", "-S", "-emit-llvm", str(raw_bc), "-o", str(ll_out)],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0
    ir_text = ll_out.read_text(encoding="utf-8")
    assert "mul " in ir_text, "Middle-end unexpectedly re-ran and folded 'mul x, 0'!"


def test_cache_schema_v2_rejects_stale_v1_entries(tmp_path):
    assert CACHE_SCHEMA_VERSION >= 2
    mgr = PersistentCacheManager(cache_dir=str(tmp_path / "cache"))
    perf_key = "stale_v1_key"
    perf_path = os.path.join(mgr.performance_dir, f"{perf_key}.json")
    os.makedirs(mgr.performance_dir, exist_ok=True)
    with open(perf_path, "w", encoding="utf-8") as f:
        json.dump({"schema_version": 1, "samples_ns": [100.0, 105.0], "median_time_ns": 102.5}, f)

    assert mgr.get_performance(perf_key) is None


def test_prescription_command_includes_o3_disable_llvm_optzns(tmp_path):
    driver = CompilerDriver()
    if not driver.opt_path or not os.path.exists(driver.opt_path):
        return

    src = tmp_path / "k.c"
    out_bin = tmp_path / "opt_k.bin"
    src.write_text("int main(void){int s=0;for(int i=0;i<10;i++)s+=i;return s==45?0:1;}\n", encoding="utf-8")

    p = PrescriptionBuilder.build(
        source_path=str(src),
        output_binary=str(out_bin),
        pass_sequence=PassSequence(passes=["default<O3>"]),
        clang_path=driver.clang_path,
        opt_path=driver.opt_path,
        baseline_time_ns=1000.0,
        candidate_time_ns=900.0,
        evidence_grade="A",
    )
    assert "-O3 -Xclang -disable-llvm-optzns -x ir -" in p.reproducible_clang_command
    assert "default<O3>" in p.reproducible_clang_command

    r = subprocess.run(["bash", "-c", f"set -o pipefail && {p.reproducible_clang_command}"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert out_bin.exists()
    assert subprocess.run([str(out_bin)]).returncode == 0
