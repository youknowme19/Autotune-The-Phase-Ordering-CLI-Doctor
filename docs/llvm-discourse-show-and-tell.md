# Show & Tell: Autotune Doctor v0.6.0 — Exploring LLVM New Pass Manager Phase Ordering with Correctness & Statistical Gates

Hi everyone,

I built **Autotune Doctor** (`autotune-doctor` v0.6.0, Apache-2.0) to explore whether alternative LLVM New Pass Manager pipelines can help specific C/C++ kernels compared to `clang -O3`, while keeping correctness checks and statistical gates strict enough to reject noisy or regressed runs. It is an independent open-source project (not affiliated with LLVM) and does not generally beat `-O3`. I'm sharing it here to get honest feedback from LLVM developers on the methodology and what to improve next.

---

## AI-assisted technical material

> **AI-use disclosure:** AI tools helped draft and organize substantial portions of the technical material below from the project's source code, notes, and logged benchmark runs. I reviewed the content and take responsibility for the technical claims, results, and information presented.

- [Repository](https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor)
- [Release v0.6.0](https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/releases/tag/v0.6.0)
- [PyPI package](https://pypi.org/project/autotune-doctor/)
- [Technical report](https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/blob/main/FINAL_REPORT/OPTIMIZATION_ENGINE_V2_REPORT.md)

### Try It

```bash
pipx install autotune-doctor   # or: pip install autotune-doctor

# Use the prebuilt multi-architecture Docker image (Linux AMD64/ARM64):
docker run --rm -v "$PWD:/work" ghcr.io/youknowme19/autotune:0.6.0 doctor /work/kernel.c
```

To run the offline example against the repository's sample workload, clone the repository first:

```bash
git clone https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor.git
cd Autotune-The-Phase-Ordering-CLI-Doctor

autotune doctor examples/matrix_transpose/kernel.c \
  -w examples/matrix_transpose/input.txt \
  --baseline -O3 --no-llm --population 8 --generations 4 --seed 42
```

### Architecture & Pipeline

1. **AST & Flag Extraction:** Parses C/C++ source with `clang -Xclang -ast-dump=json` (with regex fallback). Supports `--cflags` (split into compile/link stages) and `--compile-commands build/compile_commands.json`. C++ sources route compilation and linking through `clang++`.
2. **Optimization Remarks Seeding (Offline):** Compiles the baseline with `-fsave-optimization-record=yaml` and parses `!Passed`, `!Missed`, and `!Analysis` YAML records with a lightweight dependency-free regex parser. `HeuristicSeedClient` (`--no-llm`, verified with `socket.socket.connect` blocked) uses `missed_vectorization_count` and `"gvn"`, `"licm"`, and `"regalloc"` keys in `top_missed_passes` to add targeted `default<O3>` / `default<O2>` refinement seeds. (It matches remark pass names only; it does not yet inspect detailed register-pressure IR metrics.)
3. **Genetic Search with Permanent `default<O3>` Anchor:** Evolves validated NPM pass sequences (46 universally supported passes across local LLVM 22.1.8 and macOS CI; `default<Os>` and `default<Oz>` were removed from the universal set after newer macOS CI `opt` rejected them). `GeneticAlgorithmEngine.ensure_baseline_anchor()` pins `default<O3>` in every generation without displacing elites.
4. **Correctness Gate:** Before a candidate is eligible for confirmation benchmarking, it is compiled and executed under a subprocess process-group timeout and streaming bounded 10 MB stdout/stderr cap. Built-in validators (`ExitCode`, `Stdout`, `ExactOutput`, `Checksum`, `NumericTolerance`) reject crashes, timeouts, and output mismatches. These are empirical output-equivalence checks, not formal verification or a proof of absence of undefined behavior.
5. **Fresh Interleaved Paired Confirmation:** After search completes, the winner is freshly compiled alongside the baseline and timed in alternating AB/BA pairs (`pairs=10`, `warmup_runs=3` excluded from stats). Execution includes subprocess spawn overhead and does not control CPU frequency governors.
6. **Statistical Decision Gate & Baseline Retention:** Computes an exact two-sided paired Student's *t*-test (`df = n - 1`), a 95% confidence interval on paired differences (reported for inspection, not used as a separate acceptance gate), and coefficient of variation (`CV%`). A conservative Bonferroni-equivalent adjustment (`min(1.0, raw_p * m)`) is applied using `m`, the number of unique valid non-baseline candidates in the final generation (excluding `default<O3>`). This is a Bonferroni correction, not a full observed-data Holm step-down procedure, and its family does not include all candidates evaluated in earlier generations. A candidate replaces the baseline only if it passes correctness, achieves `speedup >= 1.02x` (outside the 2% parity band), has adjusted `p < 0.05`, and has `CV <= 15%`. Otherwise the verified `-O3` baseline is retained (`acc_spd = 1.00x`).

### Backend Lowering Finding

Originally, `emit_executable()` ran `clang opt.bc -o out.bin` without `-O3`, which unintentionally lowered `opt -passes='default<O3>'` IR through LLVM's `-O0` backend codegen (`FastISel`). On `examples/matrix_mult/kernel.c` (Apple M4, Homebrew LLVM 22.1.8), that caused a 3.93x slowdown (`50.629 ms` vs. `12.892 ms` direct `clang -O3`).

Switching lowering to:

```bash
clang -O3 -Xclang -disable-llvm-optzns -x ir - -o optimized.bin
```

restored parity (`13.257 ms`) while avoiding a rerun of Clang's middle-end IR pass pipeline (verified on LLVM 22.1.8 by checking that `mul x, 0` remains un-folded when `opt` is skipped). This combination was verified on Homebrew LLVM 22.1.8 and CI runners, though uniform portability across every LLVM 14–22 release is not claimed.

One observation requiring further investigation: on strided `matrix_transpose` on Apple M4 (LLVM 22.1.8), lowering IR through `-O0` backend codegen previously ran faster (`~55 ms` vs. `~71 ms` direct `-O3`). This is an observation on one kernel and machine, not a general conclusion about AArch64; backend insights on why it occurred are welcome.

### 6-Workload Results (`clang -O3`, Seed 42, Offline `--no-llm`, Apple M4)

Measured on Apple M4 (`arm64-apple-darwin25.6.0`) with Homebrew LLVM/Clang 22.1.8, `population=8`, `generations=4`, `pairs=10`, `warmup=3`. All 6 runs were collected on battery power (`pmset -g batt`), which coincided with bimodal ~2x spikes in the raw `gemv` and `conv2d` observations (high `CV%` below). `Raw t p` shows the unadjusted historical two-sided paired Student's *t* p-values from that integrated confirmation run (collected immediately prior to wiring the Bonferroni-equivalent multiplier into `DoctorService`).

| Workload | Baseline (`-O3`) | Candidate | `cand_spd` | `acc_spd` | Raw *t* `p` | `CV%` | Outcome | Correctness |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `matrix_transpose` | 129.570 ms | 130.670 ms | 0.99x | 1.00x | 0.2761 | 4.53% | `PERFORMANCE_REGRESSION` | PASS |
| `spmv` | 5.863 ms | 5.914 ms | 0.99x | 1.00x | 0.7976 | 6.33% | `PERFORMANCE_REGRESSION` | PASS |
| `fft` | 5.908 ms | 5.853 ms | 1.01x | 1.00x | 0.8171 | 4.70% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `matrix_mult` | 20.775 ms | 20.716 ms | 1.00x | 1.00x | 0.9786 | 2.58% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `gemv` | 20.675 ms | 20.540 ms | 1.01x | 1.00x | 0.3459 | 29.88% | `PERFORMANCE_INCONCLUSIVE` | PASS |
| `conv2d` | 5.676 ms | 5.688 ms | 1.00x | 1.00x | 0.1365 | 37.58% | `PERFORMANCE_INCONCLUSIVE` | PASS |

All six workloads passed correctness. No candidate was accepted as a performance improvement, and the verified `clang -O3` baseline was retained in every case (`acc_spd = 1.00x`). This is an honest experimental result, not evidence that Autotune Doctor beats LLVM's default optimization pipeline.

### Current Limitations

- **No general `-O3` speedup is claimed:** On this 6-workload suite with a small offline budget (`population=8, generations=4`), candidates landed within `0.99x–1.01x` of `-O3`.
- **Battery-power & spawn-overhead noise:** All 6 integrated runs were collected on battery power, timings include subprocess spawn overhead, and CPU frequency governors are not controlled. Controlled AC-power reruns and Linux `x86_64`/`arm64` benchmark data remain future work.
- **Process isolation (not a sandbox):** `SandboxExecutor` provides process-group timeouts and bounded 10 MB streaming output capture, not OS-level sandboxing (no namespaces, cgroups, or seccomp). Do not run untrusted code directly on a host.
- **Correctness boundaries:** Output-equivalence checks are not formal verification and cannot rule out undefined behavior or latent compiler bugs.
- **Multiple-comparison family scope:** The conservative Bonferroni-equivalent adjustment currently uses the count of unique valid non-baseline candidates in the final generation rather than all candidates evaluated across earlier generations.

### Questions for LLVM Developers

1. What are the cleanest supported ways to perturb, ablate, or reorder passes inside `default<O3>` using LLVM's New Pass Manager?
2. Is `clang -O3 -Xclang -disable-llvm-optzns` an appropriate approach for backend code generation after external `opt` pipelines, or would `llc -O3` followed by Clang linking be preferable?
3. Which optimization remark YAML fields and pass-specific information are stable and useful for guiding optimization search?

Constructive criticism and suggestions are very welcome.
