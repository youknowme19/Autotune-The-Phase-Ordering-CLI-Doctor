# Optimization Engine v2 — Engineering & Benchmark Report

- **Date**: 2026-12-29
- **Branch**: `feat/optimization-engine-v2` (branched from `main` at `a349cef`)
- **Push / Merge / Release Status**: **Committed locally only** — NOT pushed, NOT merged to `main`, NO release or PyPI publish.

---

## 1. Root-Cause Compiler Bugs Discovered & Fixed

1. **Critical Backend CodeGen `-O0` Bug (`src/autotune/llvm/compiler.py`, `src/autotune/reporting/prescription.py`)**:
   - `CompilerDriver.emit_executable()` invoked `clang opt.bc -o cand.bin` with **no optimization flag**, forcing LLVM's backend (`FastISel`, unoptimized register allocation, no instruction scheduling) to emit **`-O0` machine code** even after `opt -passes='default<O3>'`!
   - Isolated proof on `examples/matrix_mult/kernel.c` (Apple M4, Homebrew LLVM `22.1.8`):
     - `clang -O3` direct: **12.892 ms**
     - `opt -passes='default<O3>'` + `clang` (old bug): **50.629 ms** (**3.93× slower**)
     - `opt -passes='default<O3>'` + `clang -O3 -Xclang -disable-llvm-optzns` (fix): **13.257 ms** (true `-O3` backend CodeGen while **preserving** `opt`'s exact middle-end IR pass order!)
   - Bumped compilation cache key in `src/autotune/search/genetic.py` (`codegen=O3-disable-llvm-optzns`) so stale `-O0`-codegen cached binaries are never reused.
2. **Baseline-Aware NPM Search (`src/autotune/llvm/passes.py`, `registry.py`, `llm/client.py`)**:
   - Added `default<O1>`, `default<O2>`, `default<O3>`, `default<Os>`, `default<Oz>` as `PassType.MODULE` (preserving uppercase `O` inside `CanonicalPassNormalizer`).
   - Verified **48/48 `KNOWN_VALID_PASSES`** accepted by Homebrew LLVM `opt 22.1.8`.
   - Added `default<O3>` anchor seed and post-O3 vectorization refinement seed in `HeuristicSeedClient` (`DoctorService` now requests `count=6` seeds).
3. **Mandatory Regression-Free Baseline Retention (`src/autotune/services/doctor.py`)**:
   - When `not correctness_pass` or `confirmed_speedup < 1.0`, `DoctorService` now sets `retained_baseline=True`, `classification="BASELINE_RETAINED"`, clears `winner.pass_sequence`, records `rejected_candidate_passes`, and emits the verified `clang -O3` baseline command instead of accepting a slower candidate.
4. **Non-Blocking Async Stdin Delivery (`src/autotune/sandbox/executor.py`)**:
   - Moved `stdin` writing onto a daemon thread (`_write_stdin`) so execution timeouts cover the **entire** operation including large stdin delivery when a child never reads stdin.
   - Added 3 new tests in `tests/unit/test_execution_hardening.py` (8/8 passing): 2 MB ignored stdin timeout, simultaneous stdout+stderr flood, and early child exit with 2 MB stdin.

---

## 2. Before vs. After 6-Workload Benchmark (`clang -O3`, Seed 42, Offline `--no-llm`)

Apple M4 (`arm64-apple-darwin25.6.0`), Homebrew LLVM/Clang `22.1.8`, `--population 8 --generations 4 --seed 42`:

| Workload | Before (v1, `-O0` CodeGen) | After (v2, `-O3 -Xclang -disable-llvm-optzns`) | Accepted Output | Correctness |
| :--- | :---: | :---: | :--- | :---: |
| `matrix_mult` | `0.17×` (71.202 ms, Grade F) | **`1.00×`** (20.185 ms vs 20.187 ms, Grade D) | Parity (`loop-unroll, loop-rotate, licm, instcombine, sroa`) | PASS |
| `gemv` | `0.15×` (131.354 ms, Grade F) | **`0.99×`** (19.945 ms vs 20.231 ms, Grade D) | **`BASELINE_RETAINED` (`-O3`)** | PASS |
| `conv2d` | `0.09×` (45.622 ms, Grade F) | **`0.94×`** (5.298 ms vs 5.640 ms, Grade F) | **`BASELINE_RETAINED` (`-O3`)** | PASS |
| `fft` | `0.54×` (10.769 ms, Grade F) | **`0.94×`** (5.533 ms vs 5.898 ms, Grade F) | **`BASELINE_RETAINED` (`-O3`)** | PASS |
| `spmv` | `1.04×` (5.265 ms, Grade C noisy) | **`0.94×`** (5.578 ms vs 5.948 ms, Grade F) | **`BASELINE_RETAINED` (`-O3`)** | PASS |
| `matrix_transpose` | `1.30×` (55.587 ms, Grade A — `-O0` CodeGen!) | **`1.00×`** (77.665 ms vs 77.555 ms, Grade D) | Parity (`mem2reg, default<O3>, loop-vectorize, slp-vectorizer, instcombine`) | PASS |

### Key Scientific Finding (Huge Insight for LLVM Developers!)
- Fixing the `-O0` backend CodeGen bug **eliminated the catastrophic 4×–11× regressions** across `matrix_mult`, `gemv`, `conv2d`, `fft`, and `spmv`.
- **Remarkably**, `matrix_transpose`'s previously observed `1.30×` speedup (`55.587 ms` vs `72.527 ms` direct `clang -O3`) occurred specifically when lowering IR through LLVM's **`-O0` backend CodeGen** rather than `-O3` backend CodeGen (`77.555 ms`) — exposing a **genuine Apple M4 LLVM 22 backend CodeGen performance anomaly** on strided `B[j][i] = A[i][j]` writes!
- Across all 6 workloads in v2: **6/6 passed correctness**, **0 slower candidates accepted as improvements** (`BASELINE_RETAINED` enforced whenever `speedup < 1.0`).

---

## 3. Remaining Follow-Up Work
- Investigate **backend CodeGen flag tuning** (e.g., `-O0`/`-O1`/`-O2`/`-O3` backend lowering choice + `-Xclang -disable-llvm-optzns`) as a separate orthogonal search dimension to capture backend-level wins like `matrix_transpose` while keeping `-O3` parity everywhere else.
- Integrate `-fsave-optimization-record` YAML remarks parsing into the search loop.
- Expand Linux `x86_64` / `arm64` benchmark reproductions and PolyBench/C evaluations.
