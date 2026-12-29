# Autotune Doctor — LLVM Community Readiness Brief

- **Date**: 2026-12-29
- **Version**: `0.5.1` (post-audit hardening on branch `chore/llvm-community-readiness`)
- **Affiliation**: Independent open-source project (Apache-2.0); **not** affiliated with or endorsed by the LLVM Project.

---

## 1. What Autotune Does & What Problem It Addresses
Autotune explores alternative **LLVM New Pass Manager** (`opt -passes=...`) pass orderings for C/C++ workloads using:
1. AST structural feature extraction (`clang -Xclang -ast-dump=json`).
2. Candidate seeding via offline heuristics (`--no-llm`) or optional LLM APIs (`openai`, `anthropic`, `gemini`).
3. Genetic phase-ordering search with alias canonicalization and pass validation (`LLVMPassRegistry`).
4. Correctness-gated execution in a subprocess with process-group timeout and **streaming bounded 10 MB stdout/stderr capture**.
5. Multi-sample benchmarking and statistical grading (`Welch's t-test`, `Mann-Whitney U`, `Cohen's d`, `CV%`).

Autotune **does not replace LLVM or Clang**. It wraps installed `clang`/`clang++` and `opt` binaries to test whether alternative pass orderings improve a specific workload.

---

## 2. Reproducible 6-Workload Benchmark vs `clang -O3` (Zero Cherry-Picking)

**Environment:**
- Hardware: Apple M4 (`arm64-apple-darwin25.6.0`)
- Compiler: Homebrew LLVM/Clang `22.1.8` (`/opt/homebrew/opt/llvm/bin/clang`, `/opt/homebrew/opt/llvm/bin/opt`)
- Command pattern:
  ```bash
  .venv/bin/autotune doctor <source> [--workload <input>] \
    --baseline -O3 --no-llm --population 8 --generations 4 --seed 42 \
    --output-json AUDIT/raw/multi_workload/<name>_o3_seed42.json --ci
  ```
- Raw JSON reports are saved locally under `AUDIT/raw/multi_workload/` (gitignored `*.json`).

| Workload | `clang -O3` | Autotune Candidate | Speedup vs `-O3` | Correctness | Grade | Outcome |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `matrix_transpose` | 72.527 ms | **55.587 ms** | **1.30×** | PASS | A | Improved |
| `spmv` | 5.488 ms | 5.265 ms | 1.04× | PASS | C | Marginal / Noisy |
| `fft` | 5.790 ms | 10.769 ms | 0.54× | PASS | F | Regressed |
| `matrix_mult` | 12.074 ms | 71.202 ms | 0.17× | PASS | F | Regressed |
| `gemv` | 20.307 ms | 131.354 ms | 0.15× | PASS | F | Regressed |
| `conv2d` | 4.156 ms | 45.622 ms | 0.09× | PASS | F | Regressed |

### Honest Technical Interpretation
- **1/6 improved (`matrix_transpose`, Grade A, `1.30×`)**
- **1/6 marginal/noisy (`spmv`, Grade C, `1.04×`)**
- **4/6 regressed vs `-O3` (`fft`, `matrix_mult`, `gemv`, `conv2d`, Grade F)**
- **6/6 passed correctness verification** (zero miscompilations, crashes, or timeouts)

**Key Finding:** Starting a short genetic search (`population=8, generations=4`) from `-O0` bitcode with short pass sequences **does not generally beat `clang -O3`** on dense compute-bound kernels because `default<O3>` executes ~100 coordinated passes. It excels specifically on kernels where `-O3` makes a suboptimal transformation decision (such as strided `matrix_transpose`).

---

## 3. Execution Safety & Reliability
- `SandboxExecutor` uses `start_new_session=True`, `kill_process_group()` on timeouts, and **streaming bounded 10 MB stdout/stderr reader threads** (verified with a 12 MB flood test in `tests/unit/test_execution_hardening.py`).
- It is **NOT** an OS-level security sandbox (no Linux namespaces, cgroups, seccomp, or `RLIMIT_AS`). Do not run untrusted code outside a VM or hardened container.
- All 43/43 `KNOWN_VALID_PASSES` compile cleanly with Homebrew LLVM `opt 22.1.8`.

---

## 4. Known Limitations & Areas Where LLVM Developer Feedback Is Requested
1. **Search-space initialization**: Exploring **perturbations around `default<O3>`** (or disabling/reordering specific passes inside `default<O3>`) rather than short pipelines from `-O0` bitcode is the highest-leverage next step to eliminate regressions on `matrix_mult`, `conv2d`, `gemv`, and `fft`.
2. **Optimization remarks integration**: Consuming `-fsave-optimization-record` YAML remarks to diagnose *why* `matrix_transpose` beats `-O3` by `1.30×` on Apple M4 (`gvn, mem2reg, invalidate<all>, gvn, memcpyopt, mem2reg`).
3. **Pass-manager nesting**: Refining `LLVMPassRegistry` classification for CGSCC (`inline`, `argpromotion`) and loop passes across LLVM 14–22.
4. **In-kernel timing & Linux `perf`**: Parsing `__AUTOTUNE_TIME_NS__:` in `MacOSPerformanceRunner` to reduce subprocess spawn overhead on `<10 ms` kernels, plus expanding Linux `x86_64` / `arm64` benchmark data.
5. **Cross-TU / LTO bitcode**: Extending beyond single translation units.
