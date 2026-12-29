# Show & Tell: Autotune Doctor v0.6.0 — Exploring LLVM New Pass Manager Phase Ordering with Correctness & Statistical Gates

Hi everyone,

I am sharing **Autotune Doctor** (`autotune-doctor` v0.6.0, Apache-2.0), an independent open-source Python CLI that explores alternative **LLVM New Pass Manager** (`opt -passes=...`) pipelines for single-file C/C++ workloads alongside `clang -O3`. It is **not** affiliated with or endorsed by the LLVM Project, and it does **not** claim to generally outperform `clang -O3` (current multi-workload evidence does not support that claim). I am posting here for constructive technical feedback from LLVM developers on the methodology and next steps.

- **Repository:** https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor
- **Release (`v0.6.0`):** https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/releases/tag/v0.6.0
- **PyPI:** https://pypi.org/project/autotune-doctor/
- **Technical Report:** https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/blob/main/FINAL_REPORT/OPTIMIZATION_ENGINE_V2_REPORT.md

---

## Try It

```bash
pipx install autotune-doctor   # or: pip install autotune-doctor

# Or zero-setup multi-arch container (linux/amd64, linux/arm64):
docker run --rm -v "$PWD:/work" ghcr.io/youknowme19/autotune:0.6.0 doctor /work/kernel.c

# Offline heuristic mode (zero network calls):
autotune doctor examples/matrix_transpose/kernel.c \
  -w examples/matrix_transpose/input.txt \
  --baseline -O3 --no-llm --population 8 --generations 4 --seed 42
```

---

## Architecture & Pipeline

1. **AST & Flag Extraction:** Parses C/C++ source with `clang -Xclang -ast-dump=json` (with regex fallback). Supports `--cflags` (split into compile/link stages) and `--compile-commands build/compile_commands.json`. C++ sources route compilation and linking through `clang++`.
2. **Optimization Remarks Seeding (Offline):** Compiles the baseline with `-fsave-optimization-record=yaml` and parses `!Passed`, `!Missed`, and `!Analysis` YAML records with a lightweight dependency-free regex parser. `HeuristicSeedClient` (`--no-llm`, verified with `socket.socket.connect` blocked) uses `missed_vectorization_count` and `"gvn"`, `"licm"`, and `"regalloc"` keys in `top_missed_passes` to add targeted `default<O3>` / `default<O2>` refinement seeds. (It matches remark pass names only; it does not yet inspect detailed register-pressure IR metrics.)
3. **Genetic Search with Permanent `default<O3>` Anchor:** Evolves validated NPM pass sequences (`46` universally supported passes across local LLVM `22.1.8` and macOS CI; `default<Os>` and `default<Oz>` were removed from the universal set after newer macOS CI `opt` rejected them). `GeneticAlgorithmEngine.ensure_baseline_anchor()` pins `default<O3>` in every generation without displacing elites.
4. **Correctness Gate:** Before a candidate is eligible for confirmation benchmarking, it is compiled and executed under a subprocess process-group timeout and streaming bounded 10 MB stdout/stderr cap. Built-in validators (`ExitCode`, `Stdout`, `ExactOutput`, `Checksum`, `NumericTolerance`) reject crashes, timeouts, and output mismatches. These are empirical output-equivalence checks, **not** formal verification or a proof of absence of undefined behavior.
5. **Fresh Interleaved Paired Confirmation:** After search completes, the winner is freshly compiled alongside the baseline and timed in alternating **`AB / BA` pairs** (`pairs=10`, `warmup_runs=3` excluded from stats). Execution includes subprocess spawn overhead and does **not** control CPU frequency governors.
6. **Statistical Decision Gate & Baseline Retention:** Computes an exact two-sided **paired Student's *t* test** (`df = n - 1`), a 95% confidence interval on paired differences (reported for inspection), and coefficient of variation (`CV%`). A **conservative Bonferroni-equivalent adjustment** (`min(1.0, raw_p * m)`) is applied using `m`, the count of unique valid non-baseline candidates in the final generation (excluding `default<O3>`). This is a Bonferroni correction—not a full observed-data Holm step-down across all individual candidate p-values. A candidate replaces the baseline only if it passes correctness, achieves `speedup >= 1.02×` (outside the 2% parity band), has adjusted `p < 0.05`, and has `CV <= 15%`. Otherwise the verified `-O3` baseline is retained (`accepted_speedup = 1.00×`).

---

## Backend Lowering Finding

Originally, `emit_executable()` ran `clang opt.bc -o out.bin` without `-O3`, which unintentionally lowered `opt -passes='default<O3>'` IR through LLVM's **`-O0` backend codegen** (`FastISel`). On `examples/matrix_mult/kernel.c` (Apple M4, Homebrew LLVM `22.1.8`), that caused a **3.93× slowdown** (`50.629 ms` vs. `12.892 ms` direct `clang -O3`).

Switching lowering to:

```bash
clang -O3 -Xclang -disable-llvm-optzns -x ir - -o optimized.bin
```

restored parity (`13.257 ms`) while avoiding a rerun of Clang's middle-end IR pass pipeline (verified on LLVM `22.1.8` by checking that `mul x, 0` remains un-folded when `opt` is skipped). This flag combination has been verified on Homebrew LLVM `22.1.8` and CI runners, though we do not claim uniform portability across every LLVM 14–22 release.

One observation we found interesting: on strided `matrix_transpose` on Apple M4 (`LLVM 22.1.8`), lowering IR through `-O0` backend codegen had previously run faster (`~55 ms` vs. `~71 ms` direct `-O3`). We would appreciate AArch64 backend insight on why that occurred.

---

## 6-Workload Results (`clang -O3`, Seed 42, Offline `--no-llm`, Apple M4)

Measured on Apple M4 (`arm64-apple-darwin25.6.0`) with Homebrew LLVM/Clang `22.1.8`, `population=8`, `generations=4`, `pairs=10`, `warmup=3`. **All 6 runs were collected on battery power** (`pmset -g batt`), which coincided with bimodal `~2×` spikes in the raw `gemv` and `conv2d` observations (high `CV%` below). `raw p` is the unadjusted two-sided paired Student's *t* `p`-value from that integrated confirmation run (collected immediately prior to wiring the Bonferroni-equivalent multiplier into `DoctorService`).

| Workload | Baseline (`-O3`) | Candidate | `cand_spd` | `acc_spd` | Raw *t* `p` | `CV%` | Outcome | Correctness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| `matrix_transpose` | 129.570 ms | 130.670 ms | 0.99× | **1.00×** | 0.2761 | 4.53% | `PERFORMANCE_REGRESSION` | PASS |
| `spmv` | 5.863 ms | 5.914 ms | 0.99× | **1.00×** | 0.7976 | 6.33% | `PERFORMANCE_REGRESSION` | PASS |
| `fft` | 5.908 ms | 5.853 ms | 1.01× | **1.00×** | 0.8171 | 4.70% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `matrix_mult` | 20.775 ms | 20.716 ms | 1.00× | **1.00×** | 0.9786 | 2.58% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `gemv` | 20.675 ms | 20.540 ms | 1.01× | **1.00×** | 0.3459 | 29.88% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `conv2d` | 5.676 ms | 5.688 ms | 1.00× | **1.00×** | 0.1365 | 37.58% | `PERFORMANCE_INCONCLUSIVE` | PASS |

`acc_spd` is `1.00×` whenever the verified `-O3` baseline is retained. All 6 workloads passed correctness, and **0 regressions or inconclusive candidates were accepted**.

---

## Current Limitations

- **No general `-O3` speedup claimed:** On this 6-workload suite with a small offline budget (`population=8, generations=4`), candidates landed within `0.99×–1.01×` of `-O3`.
- **Battery-power & spawn-overhead noise:** All 6 integrated runs were collected on battery power, and timings include subprocess spawn overhead. Controlled AC-power reruns and Linux `x86_64`/`arm64` benchmark data remain future work.
- **Process isolation (not a sandbox):** `SandboxExecutor` provides process-group timeouts and bounded 10 MB streaming output capture, not OS-level sandboxing (no namespaces, cgroups, or seccomp). Do not run untrusted code directly on a host.
- **Multiple-comparison family scope:** The Bonferroni-equivalent adjustment currently uses the count of unique valid non-baseline candidates in the final generation rather than all candidates evaluated across earlier generations.

---

## Questions for LLVM Developers

1. **Perturbing inside `default<O3>`:** What is the cleanest supported way with `opt` / NPM syntax to ablate or reorder passes *inside* `default<O3>` rather than appending passes after it?
2. **Backend lowering:** Is `clang -O3 -Xclang -disable-llvm-optzns` a sound way to pair `opt -passes=...` with `-O3` backend codegen, or would `llc -O3` plus `clang` linking be preferable?
3. **Optimization remarks:** Beyond pass names (`loop-vectorize`, `slp-vectorizer`, `gvn`, `licm`, `regalloc`), which `-fsave-optimization-record=yaml` fields (e.g., `Name` or `Args` keys) are most stable and actionable for guiding search?

Constructive criticism and suggestions are very welcome.
