# Optimization Engine v2 — Engineering & 30-Run Multi-Seed Verification Report

- **Date**: 2026-12-29
- **Branch**: `feat/optimization-engine-v2` (NOT pushed, NOT merged, NO release)
- **Raw Machine-Readable Summary**: `AUDIT/raw/v2_multiseed_6workload_summary.json` (gitignored `*.json`)
- **Configuration**: `--baseline -O3 --no-llm --population 8 --generations 4 --seeds [42, 123, 999, 2026, 7]` on Apple M4 (`arm64-apple-darwin25.6.0`), Homebrew LLVM/Clang `22.1.8` (battery power — DVFS variance observed).

---

## 1. Backend CodeGen Verification Evidence (`tests/unit/test_v2_backend_and_regression.py`)

4/4 automated verification tests PASSED (`1.28s`):
1. `test_emit_executable_uses_o3_backend_without_middle_end_rerun` — confirms `CompilerDriver.emit_executable()` invokes `clang/clang++ -O3 -Xclang -disable-llvm-optzns`.
2. `test_emit_executable_preserves_unoptimized_ir_when_opt_is_empty` — **end-to-end LLVM 22.1.8 proof**: compiles `int compute(int x) { return x * 0 + 42; }` through `-O3 -Xclang -disable-llvm-optzns -S -emit-llvm` and verifies `mul ` is still present (Clang middle-end did NOT rerun).
3. `test_cache_schema_v2_rejects_stale_v1_entries` — verifies `CACHE_SCHEMA_VERSION == 2` rejects stale `schema_version=1` cache JSONs.
4. `test_prescription_command_includes_o3_disable_llvm_optzns` — verifies `PrescriptionBuilder.build()` emits `-O3 -Xclang -disable-llvm-optzns -x ir -` and executes cleanly end-to-end.

---

## 2. Complete 30-Run Multi-Seed Benchmark Results (5 Seeds × 6 Workloads, Zero Cherry-Picking)

| Workload | Seed 42 | Seed 123 | Seed 999 | Seed 2026 | Seed 7 | Median Speedup | Baseline Retained | Correctness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `matrix_mult` | 0.99× (D, ret) | 1.00× (D) | 1.00× (D) | 1.02× (C) | 0.99× (D, ret) | **1.00×** | 2/5 | 5/5 PASS |
| `spmv` | 1.09× (A) | 0.99× (D, ret) | 0.98× (D, ret) | 0.92× (F, ret) | 1.01× (D) | **0.99×** | 3/5 | 5/5 PASS |
| `fft` | 1.03× (C) | 0.92× (F, ret) | 0.91× (F, ret) | 0.93× (F, ret) | 1.00× (D) | **0.93×** | 3/5 | 5/5 PASS |
| `matrix_transpose` | 1.00× (D) | 1.25× (B) | 0.60× (F, ret) | 0.59× (F, ret) | 0.60× (F, ret) | **0.60×** | 3/5 | 5/5 PASS |
| `gemv` | 0.51× (F, ret) | 0.50× (F, ret) | 0.51× (F, ret) | 0.70× (F, ret) | 0.49× (F, ret) | **0.51×** | 5/5 | 5/5 PASS |
| `conv2d` | 1.47× (C)* | 0.50× (F, ret) | 0.50× (F, ret) | 0.93× (F, ret) | 0.51× (F, ret) | **0.51×** | 4/5 | 5/5 PASS |

*\*`conv2d` seed 42 `1.47×` (Grade C) was driven by a transient `8.196 ms` baseline spike vs normal `~5.3 ms` — NOT a reliable improvement. `matrix_transpose` showed bimodal battery/DVFS swings (`77.5 ms` vs `128.9 ms` baseline).*

**Totals across 30 runs:**
- **Correctness**: **30/30 PASS** (0 miscompilations, 0 crashes, 0 timeouts).
- **Regression protection**: **20/20** runs with `speedup < 1.0` set `retained_baseline=True` (**0 slower candidates accepted**).

---

## 3. Remaining Problems & Honest Recommendation

### Remaining Technical Issues
1. **Tighten `retained_baseline` gate to require `grade in ("A", "B")`**: Currently `retained_baseline` only checks `speedup < 1.0` or failed correctness, so noisy Grade C (`conv2d` seed 42 `1.47×`) and parity Grade D candidates at `>= 1.00×` are not automatically reverted to `-O3`.
2. **Search-space variance on `gemv` / `conv2d` / `matrix_transpose`**: Short GA runs sometimes drift away from `default<O3>` during crossover/mutation; elitism should strictly preserve the `default<O3>` anchor across every generation.
3. **Apple M4 battery/DVFS noise**: Interleaved A/B timing on AC power (and in-kernel `__AUTOTUNE_TIME_NS__:` timing for `<10 ms` kernels) is needed before claiming statistically stable wins on `conv2d` / `spmv` / `fft`.

### Honest LLVM Community Review Recommendation
**YES — ready for an honest Show & Tell / technical feedback post on LLVM Discourse**, provided it is framed as a **reproducible research CLI & empirical report** (not a claim of generally beating `-O3`). The strongest technical hooks for LLVM developers are:
1. Verified `-O3 -Xclang -disable-llvm-optzns` backend lowering vs. `opt -passes=...` middle-end pass ordering.
2. The Apple M4 `matrix_transpose` finding (LLVM 22 `-O0` vs `-O3` backend CodeGen anomaly on strided writes).
3. Transparent 30-run regression-protected benchmark evidence showing where `default<O3>` wins and why.
