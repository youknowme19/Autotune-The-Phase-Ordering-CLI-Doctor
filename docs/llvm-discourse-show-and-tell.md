# Show & Tell: Autotune Doctor — Exploring LLVM New Pass Manager Phase Ordering with Correctness & Statistical Gates

Hi everyone,

I've been building **Autotune Doctor** (`autotune-doctor`, Apache-2.0, independent open-source project), a Python CLI that explores alternative **LLVM New Pass Manager** (`opt -passes=...`) pipelines for single-file C/C++ kernels alongside `clang -O3`. I'm sharing it here to get honest feedback from LLVM developers on the methodology and next steps—not to claim it generally beats `-O3` (it doesn't).

**Repository:** https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor

## What It Does
1. Extracts structural AST features via `clang -Xclang -ast-dump=json` (supports `--cflags` and `--compile-commands build/compile_commands.json`, and routes C++ links through `clang++`).
2. Collects live `-O3` YAML optimization remarks (`-fsave-optimization-record=yaml`) and feeds missed vectorization/GVN/LICM/regalloc signals into an offline heuristic seeder (`--no-llm`, verified zero network calls).
3. Runs a genetic search that pins `default<O3>` as a permanent anchor in every generation.
4. Lowers candidate bitcode with **`clang -O3 -Xclang -disable-llvm-optzns`** so candidates receive true `-O3` backend codegen without re-running Clang's middle-end IR pass pipeline.
5. Gates every candidate on exact/numeric/checksum correctness before timing, then confirms the winner in a **fresh interleaved AB/BA paired benchmark** (`pairs=10`, `warmup=3`) using an exact two-sided **Student's *t*** test and a conservative **Bonferroni-equivalent** adjustment (`min(1.0, raw_p * m)`).
6. Retains the verified `-O3` baseline whenever a candidate fails correctness, regresses, is inconclusive, or falls within the 2% parity band.

## One Interesting Bug We Found Along the Way
Initially, our `emit_executable()` step invoked `clang opt.bc -o out.bin` with no `-O` flag—unintentionally running LLVM's backend at **`-O0` (FastISel)** after `opt -passes='default<O3>'`. On `matrix_mult`, that caused a **3.93× slowdown** (`50.629 ms` vs. `12.892 ms` direct `clang -O3`). Switching to `-O3 -Xclang -disable-llvm-optzns` restored parity (`13.257 ms`) while preserving `opt`'s exact middle-end IR (verified in automated tests checking that `mul x, 0` is not folded when `opt` is skipped).

Interestingly, on strided `matrix_transpose` on Apple M4 (`Homebrew LLVM 22.1.8`), lowering IR with `-O0` backend codegen had actually run faster (`~55 ms` vs. `~71 ms` direct `-O3`). We'd love LLVM backend insights on why that happens on AArch64 M4.

## Honest 6-Workload Results (`clang -O3`, Seed 42, Offline `--no-llm`, Apple M4)
Note: **Measured on battery power** (`pmset -g batt`), which introduced bimodal ~2× timing spikes in `gemv` and `conv2d`.

| Workload | Baseline (`-O3`) | Candidate | `cand_spd` | `acc_spd` | Student's *t* `p` | `CV%` | Outcome | Correctness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| `matrix_transpose` | 129.570 ms | 130.670 ms | 0.99× | **1.00×** | 0.2761 | 4.53% | `PERFORMANCE_REGRESSION` | PASS |
| `spmv` | 5.863 ms | 5.914 ms | 0.99× | **1.00×** | 0.7976 | 6.33% | `PERFORMANCE_REGRESSION` | PASS |
| `fft` | 5.908 ms | 5.853 ms | 1.01× | **1.00×** | 0.8171 | 4.70% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `matrix_mult` | 20.775 ms | 20.716 ms | 1.00× | **1.00×** | 0.9786 | 2.58% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `gemv` | 20.675 ms | 20.540 ms | 1.01× | **1.00×** | 0.3459 | 29.88% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `conv2d` | 5.676 ms | 5.688 ms | 1.00× | **1.00×** | 0.1365 | 37.58% | `PERFORMANCE_INCONCLUSIVE` | PASS |

All 6 workloads passed correctness and **0 regressions or noisy wins were accepted**. Current full suite: **208 passed**.

## Questions Where LLVM Feedback Would Help Most
1. What are the cleanest ways to perturb or ablate *inside* `default<O3>` rather than appending passes after it?
2. Is `-O3 -Xclang -disable-llvm-optzns` the right portable way to pair `opt -passes=...` with `-O3` backend codegen, or would `llc -O3` + `clang` linking be cleaner across LLVM 14–22?
3. Any pointers on best-practice remark keys to consume from `-fsave-optimization-record=yaml` for guiding vectorization / register-pressure exploration?

Thanks for reading!
