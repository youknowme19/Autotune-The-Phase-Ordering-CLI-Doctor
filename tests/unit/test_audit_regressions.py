"""Regression tests covering defects discovered during the engineering, security, and LLVM audit."""

import logging
import os
import socket
import subprocess
import urllib.request

from autotune.analysis.ast import ASTNodeSummary
from autotune.analysis.features import CompactCodeFeatures
from autotune.llm.client import GeminiClient, HeuristicSeedClient
from autotune.llvm.compiler import CompilerDriver
from autotune.llvm.passes import PassSequence
from autotune.llvm.registry import LLVMPassRegistry
from autotune.sandbox.isolation import get_sandbox_capabilities


def test_registry_canonicalizes_aliases_for_llvm_npm():
    reg = LLVMPassRegistry()
    assert reg.construct_npm_pipeline_string(PassSequence(passes=["slp-vectorize"])) == "function(slp-vectorizer)"
    assert reg.construct_npm_pipeline_string(PassSequence(passes=["loweratomic"])) == "function(lower-atomic)"


def test_all_known_passes_compile_with_installed_opt(tmp_path):
    from autotune.llvm.passes import KNOWN_VALID_PASSES

    driver = CompilerDriver()
    if not driver.opt_path or not os.path.exists(driver.opt_path):
        return

    src = tmp_path / "k.c"
    raw_bc = tmp_path / "raw.bc"
    out_bc = tmp_path / "out.bc"
    src.write_text("int main(void){int s=0;for(int i=0;i<8;i++)s+=i;return s;}\n", encoding="utf-8")
    bc_res = driver.compile_bitcode(str(src), str(raw_bc))
    assert bc_res.success

    reg = LLVMPassRegistry()
    failures = []
    for p in sorted(KNOWN_VALID_PASSES):
        pipe = reg.construct_npm_pipeline_string(PassSequence(passes=[p]))
        r = subprocess.run([driver.opt_path, f"-passes={pipe}", str(raw_bc), "-o", str(out_bc)], capture_output=True, text=True)
        if r.returncode != 0:
            failures.append((p, pipe, r.stderr.strip()))
    assert not failures, f"Passes rejected by installed opt: {failures}"


def test_sandbox_capabilities_are_honest():
    caps = get_sandbox_capabilities()
    assert caps.has_cgroups is False
    assert caps.has_namespaces is False
    assert caps.has_process_group_isolation is True
    assert caps.has_timeout_enforcement is True


def test_offline_heuristic_client_makes_zero_network_calls(monkeypatch):
    def block_connect(*args, **kwargs):
        raise AssertionError("Offline HeuristicSeedClient attempted a network connection!")

    monkeypatch.setattr(socket.socket, "connect", block_connect)
    summary = ASTNodeSummary(
        lines_of_code=20,
        loop_count=2,
        nested_loop_max_depth=2,
        function_count=1,
        call_count=1,
        int_ops=5,
        float_ops=4,
        bitwise_ops=0,
        array_accesses=6,
        pointer_derefs=0,
        has_arrays_or_pointers=True,
        has_math_lib=False,
        estimated_memory_intensity=0.3,
        estimated_compute_intensity=0.45,
    )
    features = CompactCodeFeatures(filename="dummy.c", summary=summary, suggested_focus_areas=["loops"])
    seeds = HeuristicSeedClient().generate_candidates(features, count=4)
    assert len(seeds) >= 1


def test_gemini_client_uses_header_and_logs_without_leaking_key(monkeypatch, caplog):
    captured = {}

    def fake_urlopen(req, timeout=10):
        captured["url"] = req.full_url
        captured["headers"] = {k.lower(): v for k, v in req.header_items()}
        raise RuntimeError("simulated network error")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    secret = "TEST_SECRET_KEY_SHOULD_NOT_APPEAR_IN_URL_OR_LOGS"
    summary = ASTNodeSummary(
        lines_of_code=10,
        loop_count=1,
        nested_loop_max_depth=1,
        function_count=1,
        call_count=0,
        int_ops=2,
        float_ops=0,
        bitwise_ops=0,
        array_accesses=2,
        pointer_derefs=0,
        has_arrays_or_pointers=True,
        has_math_lib=False,
        estimated_memory_intensity=0.2,
        estimated_compute_intensity=0.2,
    )
    features = CompactCodeFeatures(filename="dummy.c", summary=summary, suggested_focus_areas=["loops"])
    with caplog.at_level(logging.WARNING):
        seeds = GeminiClient(api_key=secret).generate_candidates(features, count=2)

    assert len(seeds) >= 1
    assert secret not in captured["url"]
    assert captured["headers"].get("x-goog-api-key") == secret
    assert secret not in caplog.text


def test_prescription_reproducible_command_uses_x_ir_and_executes(tmp_path):
    from autotune.reporting.prescription import PrescriptionBuilder

    driver = CompilerDriver()
    if not driver.opt_path or not os.path.exists(driver.opt_path):
        return

    src = tmp_path / "k.c"
    out_bin = tmp_path / "opt_k.bin"
    src.write_text("int main(void){int s=0;for(int i=0;i<10;i++)s+=i;return s==45?0:1;}\n", encoding="utf-8")

    p = PrescriptionBuilder.build(
        source_path=str(src),
        output_binary=str(out_bin),
        pass_sequence=PassSequence(passes=["mem2reg", "licm", "gvn", "slp-vectorize"]),
        clang_path=driver.clang_path,
        opt_path=driver.opt_path,
        baseline_time_ns=1000.0,
        candidate_time_ns=800.0,
        evidence_grade="A",
    )
    assert "-x ir -" in p.reproducible_clang_command
    assert "-x assembler -" not in p.reproducible_clang_command
    assert "loop-mssa(licm)" in p.reproducible_clang_command
    assert "slp-vectorizer" in p.reproducible_clang_command

    r = subprocess.run(["bash", "-c", f"set -o pipefail && {p.reproducible_clang_command}"], capture_output=True, text=True)
    assert r.returncode == 0, f"Generated command failed: {p.reproducible_clang_command}\nStderr: {r.stderr}"
    assert out_bin.exists()
    assert subprocess.run([str(out_bin)]).returncode == 0
