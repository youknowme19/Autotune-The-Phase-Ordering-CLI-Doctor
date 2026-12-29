# Initial Findings & Defect Register

| ID | Severity | Area | Finding | Status |
| :--- | :---: | :--- | :--- | :--- |
| F-01 | **Critical** | `reporting/prescription.py` | `reproducible_clang_command` used `-x assembler -` instead of `-x ir -` and raw pass names instead of `to_opt_string()` (`function(...)`). Generated reproduction commands failed to assemble. | **FIXED** + Regression test |
| F-02 | **Critical** | `stress/orchestrator.py` | `bench-suite` fabricated a constant zero-variance sample list `[best.fitness] * len(b_samples)` when computing Welch's t-test p-value. | **FIXED** (uses real samples only; marks inconclusive if `<2` candidate samples) |
| F-03 | **High** | `llvm/registry.py` | `construct_npm_pipeline_string()` did not canonicalize pass aliases (`slp-vectorize`, `loweratomic`). On Homebrew LLVM 22.1.8, 2/43 `KNOWN_VALID_PASSES` failed `opt`. | **FIXED** + 43/43 live LLVM 22 test |
| F-04 | **High** | `sandbox/isolation.py` | `get_sandbox_capabilities()` falsely claimed `has_cgroups=True, has_namespaces=True` on Linux despite only using `start_new_session=True` + timeout kill. | **FIXED** + Regression test |
| F-05 | **High** | `sandbox/executor.py` | `ru_maxrss` unit bug (bytes on macOS vs KB on Linux); `RUSAGE_CHILDREN` is cumulative across child processes; `communicate()` buffers full stdout/stderr before 10MB cap. | **Unit bug FIXED**; streaming cap & per-process RSS noted as open hardening item |
| F-06 | **Medium** | `llm/client.py` | `GeminiClient` sent API key in URL query string (`?key=...`); all LLM providers silently swallowed exceptions without logging. | **FIXED** (header + sanitized warning logs) + Regression test |
| F-07 | **Medium** | `analysis/ast.py` | Operator precedence bug: `kind == "FunctionDecl" and isReferenced or name == "main"` matched non-`FunctionDecl` nodes named `"main"`. | **FIXED** |
| F-08 | **Medium** | Local `.venv` | Stale duplicate distributions `autotune==0.1.0` and `autotune-doctor==0.2.1` coexist in `.venv/bin/pip list` alongside editable `0.5.1` source. | Documented (recommend clean venv install) |
| F-09 | **Low** | `benchmark/macos.py` | Wall-clock `perf_counter_ns` wraps full `subprocess.Popen` spawn overhead; does not parse `__AUTOTUNE_TIME_NS__:` markers. | Documented in `AUDIT/BENCHMARK_METHODOLOGY.md` |
| F-10 | **Low** | Workspace root | Ignored macOS AppleDouble (`._*`) and historical scratch `.bc`/`.bin`/`.dot`/`.json` files present on external SSD volume. | Documented (gitignored, clean working tree) |
