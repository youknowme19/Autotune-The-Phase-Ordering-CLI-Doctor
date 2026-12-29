# Autotune Doctor

**AI-Guided Compiler Phase-Ordering Optimization for C/C++ Workloads**

[![CI/CD Pipeline](https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/actions/workflows/ci.yml)
[![PyPI Package](https://img.shields.io/badge/PyPI-autotune--doctor-blue.svg)](https://pypi.org/project/autotune-doctor/)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB.svg)](pyproject.toml)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

An open-source, independently developed CLI tool that explores workload-specific **LLVM New Pass Manager** (`opt -passes=...`) optimization pipelines using program structure analysis, optional LLM-assisted candidate seeding, evolutionary search, correctness-gated execution, and multi-sample benchmarking.

> **Project Status:** Autotune Doctor is an independent open-source project. It is not affiliated with or endorsed by the LLVM Project.

[Overview](#project-overview) · [Architecture](#architecture) · [Installation](#installation) · [Quick Start](#quick-start) · [CLI Reference](#cli-reference) · [Benchmarks](#benchmarks-and-experimental-results) · [Correctness & Safety](#correctness-and-execution-isolation) · [Offline Mode](#offline-mode) · [Limitations](#limitations) · [Contributing](#contributing)

---

## Problem Statement

Modern compilers apply optimization passes in fixed, general-purpose pipelines (`-O1`, `-O2`, `-O3`, `-Os`). Because compiler passes interact and are **not commutative**—known as the *phase-ordering problem*—the same set of passes applied in a different order can produce materially different machine code.

For example:

```text
Pipeline A:  loop-unroll -> licm -> sroa
Pipeline B:  sroa -> loop-rotate -> licm -> loop-unroll
```

Running `sroa` and `loop-rotate` before `licm` can expose loop-invariant values and simplify loop structure before unrolling. A single static `-O3` pipeline performs well on average, but it cannot be optimal for every loop nest, stride pattern, and microarchitecture.

Autotune Doctor **does not replace Clang or LLVM**. It uses your installed `clang`/`clang++` and `opt` binaries to compile, transform, validate, and benchmark candidate pass sequences for a specific workload.

---

## Project Overview

Autotune Doctor orchestrates the following pipeline:

1. **Source & Workload Ingestion** — Accepts a C/C++ source file, optional stdin workload (`-w`), argv (`--args`), custom flags (`--cflags`), or a `compile_commands.json` database (`--compile-commands`).
2. **AST & Structural Feature Extraction** — Parses source code via `clang -Xclang -ast-dump=json` (with regex fallback) to extract loop counts, nesting depth, array/pointer accesses, and arithmetic/bitwise operation counts.
3. **Candidate Seeding** — Generates initial pipelines via either **offline AST-driven heuristics** (`--no-llm`, default when no API key is configured) or **optional LLM providers** (`openai`, `anthropic`, `gemini`).
4. **Evolutionary Search** — Runs a genetic algorithm (`GeneticAlgorithmEngine`) over validated LLVM New Pass Manager passes with mutation, crossover, elitism, and persistent SQLite/file caching.
5. **LLVM Pipeline Construction** — Canonicalizes pass aliases and nests function/loop/module passes into valid `opt -passes=...` syntax via `LLVMPassRegistry`.
6. **Isolated Compilation & Execution** — Compiles via `clang`/`clang++ -> opt -> clang/clang++` (routing C++ links through `clang++`) and runs binaries under process-group timeouts.
7. **Correctness Verification** — Rejects crashes, timeouts, and output mismatches before any candidate enters ranking.
8. **Benchmarking & Ranking** — Measures warmup + repeated execution samples, performs confirmation runs, and evaluates statistical significance (Welch's *t*-test, Mann–Whitney *U*, Cohen's *d*, coefficient of variation).
9. **Reporting & Reproducibility** — Outputs JSON reports, standalone HTML reports, Evidence Grades (`A`–`F`), CMake/Makefile/Shell exports, and executable `clang | opt | clang -x ir -` commands.

---

## Architecture

### System Architecture

```mermaid
flowchart TD
    A["C/C++ Workload (+ optional --cflags / compile_commands.json)"] --> B["AST Feature Extraction (clang JSON AST)"]
    B --> C["Baseline Compilation & Verification (-O0..-O3 / -Os / -Oz)"]
    B --> D{"Candidate Seeding"}
    D -->|"--no-llm (default offline)"| E["HeuristicSeedClient (AST-based)"]
    D -->|"Optional API key"| F["LLM Provider (OpenAI / Anthropic / Gemini)"]
    E --> G["Pass Validator & Alias Canonicalizer"]
    F --> G
    G --> H["Genetic Algorithm Search"]
    H --> I["LLVM Toolchain: clang -> opt -passes=... -> clang/clang++"]
    I --> J["Subprocess Runner (process-group timeout)"]
    J --> K{"Correctness Gate"}
    K -->|"FAIL"| L["Reject Candidate"]
    K -->|"PASS"| M["Multi-Sample Benchmarking & Confirmation"]
    M --> N["Statistical Grading (Welch t-test, Mann-Whitney U, Cohen's d)"]
    N --> O["JSON / HTML Reports & Executable Repro Command"]
```

The LLM seeding path is **strictly optional**. With `--no-llm` (or without configured credentials), Autotune Doctor runs entirely locally using `HeuristicSeedClient`. Every candidate—whether from heuristics, an LLM, or GA mutation—passes through the same pass validator, compilation pipeline, and correctness gate.

### Candidate Evaluation Lifecycle

```mermaid
flowchart LR
    S["PassSequence"] --> V["Validate & Canonicalize"]
    V --> C["Compile Bitcode -> opt -> Binary"]
    C -->|"Error / Crash"| R1["Discard"]
    C -->|"OK"| X["Execute in Subprocess Timeout"]
    X -->|"Crash / Timeout"| R2["Discard"]
    X -->|"Exit 0"| E{"Matches Baseline?"}
    E -->|"No"| R3["Discard"]
    E -->|"Yes"| B["Benchmark & Cache Result"]
```

---

## Core Features

| Feature | Status | Benefit |
| :--- | :--- | :--- |
| **LLVM New Pass Manager (`opt -passes=...`)** | Implemented | Targets modern LLVM 14–22 syntax; 43/43 `KNOWN_VALID_PASSES` verified on Homebrew LLVM 22.1.8 |
| **AST-Based Structural Analysis** | Implemented | Extracts loop, memory, and compute features via Clang JSON AST without modifying source code |
| **Offline Heuristic Seeding (`--no-llm`)** | Implemented | Runs with zero network calls; verified with `socket.socket.connect` blocked |
| **Optional LLM Candidate Seeding** | Implemented | Supports OpenAI, Anthropic, and Gemini via OS keyring or env vars; logs sanitized fallback warnings |
| **Genetic Phase-Ordering Search** | Implemented | Deterministic seeded search (`--seed`), multi-fidelity screening, checkpoint/resume |
| **Real-World C/C++ Project Flags** | Implemented | `--cflags` and `--compile-commands` (`compile_commands.json`) with C++ stdlib linking via `clang++` |
| **Correctness-Gated Evaluation** | Implemented | Exit-code, stdout, exact output, checksum, and numeric tolerance validators |
| **Multi-Layer Persistent Caching** | Implemented | Caches compilation, correctness, and performance keyed by source, flags, pipeline, and toolchain |
| **Statistical Confirmation & Grading** | Implemented | Fresh confirmation samples, Welch's *t*-test, Mann–Whitney *U*, Cohen's *d*, Evidence Grade A–F |
| **CI Regression Guard & Build Export** | Implemented | `autotune guard`, `action.yml`, JSON/HTML/Markdown reports, CMake/Makefile/Shell export |
| **OS-Level Security Sandbox (cgroups/seccomp)** | Not implemented | Process-group + timeout isolation only; see [Correctness & Execution Isolation](#correctness-and-execution-isolation) |
| **Linux `perf` Hardware Counters** | Linux only | Unavailable on macOS (`E-01` warning emitted automatically) |

---

## Installation

### Requirements
- **Python**: `3.11` or `3.12`
- **LLVM / Clang**: `clang`, `clang++`, and `opt` (verified on Homebrew LLVM/Clang `22.1.8` on macOS ARM64)
- **Operating Systems**: macOS (`arm64`) and Linux (`x86_64`, `arm64`)

### Install from PyPI (Recommended)

```bash
# Isolated CLI install (recommended)
pipx install autotune-doctor

# Or standard pip
pip install autotune-doctor
```

### Install LLVM / Clang

**macOS (Homebrew):**
```bash
brew install llvm
# Optional: add Homebrew LLVM to PATH
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
```

**Ubuntu / Debian:**
```bash
sudo apt-get update
sudo apt-get install -y clang llvm
```

### Zero-Setup Docker

```bash
docker run --rm -v "$PWD:/work" ghcr.io/youknowme19/autotune doctor /work/kernel.c
```

### Install from Source (Development)

```bash
git clone https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor.git
cd Autotune-The-Phase-Ordering-CLI-Doctor
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

### Verify Toolchain Detection

```bash
autotune doctor
```

This checks Python version, OS/architecture, detected `clang` and `opt` binary paths/versions, measurement backend, and power state (warning when running on battery power).

### Troubleshooting
- **`autotune: command not found`**: Ensure your virtualenv is active or `~/.local/bin` (used by `pipx`) is on `PATH`.
- **`opt` not found**: Install LLVM (`brew install llvm` or `apt-get install llvm`) and ensure its `bin/` directory is on `PATH`, or set `AUTOTUNE_OPT_PATH` / `AUTOTUNE_CLANG_PATH`.
- **Invalid pass error**: Ensure `clang` and `opt` come from the same LLVM major version.
- **API key missing**: Pass `--no-llm` for fully offline mode, or run `autotune config` to store a provider key in your OS keyring.

---

## Quick Start

Run an end-to-end offline diagnostic and optimization against `clang -O3` on the included `matrix_transpose` example:

```bash
# 1. Verify toolchain health
autotune doctor

# 2. Diagnose baseline structure and -O3 execution
autotune diagnose examples/matrix_transpose/kernel.c -w examples/matrix_transpose/input.txt

# 3. Search for an improved LLVM pass pipeline (100% offline)
autotune doctor examples/matrix_transpose/kernel.c \
  -w examples/matrix_transpose/input.txt \
  --baseline -O3 \
  --no-llm \
  --population 10 \
  --generations 5 \
  --seed 42 \
  --output-json report.json \
  --output-html report.html

# 4. Explain the winning pipeline and verify reproduction
autotune explain report.json
autotune reproduce report.json
```

**Real-World C/C++ Projects (Headers, Macros, Libraries, CMake):**

```bash
# Supply compiler and linker flags directly
autotune doctor src/kernel.cpp --cflags "-I./include -DFULL_PRECISION -lm -march=native"

# Or auto-extract flags from CMake / Meson / Bear compile_commands.json
autotune doctor src/kernel.cpp --compile-commands build/compile_commands.json
```

---

## CLI Reference

All commands below were verified with `autotune <command> --help` (30/30 exit `0`). Run `autotune <command> --help` for full option lists.

### Diagnostics
| Command | Purpose | Example |
| :--- | :--- | :--- |
| `doctor [SOURCE]` | Check toolchain health (no arg) or run full optimization workflow | `autotune doctor examples/matrix_transpose/kernel.c --no-llm` |
| `status` | Display toolchain, cache footprint, and KnowledgeStore summary | `autotune status` |
| `diagnose SOURCE` | Analyze C/C++ AST, loops, and baseline `-O3` execution | `autotune diagnose examples/conv2d/kernel.c` |
| `profile SOURCE` | Inspect workload AST characteristics and optimization areas | `autotune profile examples/matrix_transpose/kernel.c` |
| `version` | Print version, compiler toolchain, and platform diagnostics | `autotune version` |

### Optimization & Search
| Command | Purpose | Example |
| :--- | :--- | :--- |
| `search SOURCE` | Run genetic phase-ordering search with multi-layer caching | `autotune search examples/matrix_transpose/kernel.c -w examples/matrix_transpose/input.txt --no-llm -p 10 -g 5 -s 42` |
| `optimize SOURCE` | Orchestrate end-to-end optimization, grading, and export | `autotune optimize examples/conv2d/kernel.c` |
| `resume SNAPSHOT` | Resume an interrupted GA search from a snapshot ID | `autotune resume <snapshot_id>` |
| `apply REPORT` | Materialize winning pipeline into `.ll`, `.s`, binary, and manifest | `autotune apply report.json` |

### Benchmarking & Verification
| Command | Purpose | Example |
| :--- | :--- | :--- |
| `bench-suite DIR` | Batch stress-test a directory of C/C++ kernels in parallel | `autotune bench-suite examples/` |
| `validate` | Run validation harness on curated example benchmarks | `autotune validate` |
| `reproduce REPORT` | Rebuild and re-verify correctness and performance from a report | `autotune reproduce report.json` |
| `guard SOURCE` | CI performance regression guard against a reference report | `autotune guard kernel.c --reference ref.json --threshold 0.05 --ci` |
| `gate REPORT` | Evaluate a search report against a minimum speedup threshold | `autotune gate report.json` |

### Configuration, Knowledge & Explanation
| Command | Purpose | Example |
| :--- | :--- | :--- |
| `config` | Store LLM API credentials securely in OS keyring | `autotune config` |
| `init` | Initialize Autotune config and CI templates in a project | `autotune init` |
| `explain REPORT` | Explain winning LLVM passes, mechanics, and statistical evidence | `autotune explain report.json` |
| `knowledge` | Inspect cross-run SQLite `KnowledgeStore` records | `autotune knowledge` |
| `inspect` | Inspect LLVM IR transformations and assembly metrics | `autotune inspect report.json` |
| `diff-ir` | Display structural LLVM IR diff between baseline and candidate | `autotune diff-ir report.json` |

### Reporting & Artifact Management
| Command | Purpose | Example |
| :--- | :--- | :--- |
| `report REPORT` | Generate a standalone offline HTML report from JSON | `autotune report report.json` |
| `markdown REPORT` | Render a GitHub Flavored Markdown summary table for PRs | `autotune markdown report.json` |
| `export REPORT` | Export reproducible JSON, Shell, CMake, or Make recipes | `autotune export report.json` |
| `bundle` | Create a self-contained reproduction bundle | `autotune bundle report.json` |
| `compare` | Compare two search reports or Heuristic vs. LLM runs | `autotune compare report_a.json report_b.json` |
| `diff` | Side-by-side diff of two optimization reports | `autotune diff report_a.json report_b.json` |
| `history` | Query past optimization experiments and evidence | `autotune history` |
| `runs` | Manage local `.autotune/runs/` directories | `autotune runs` |
| `cache` | Inspect or manage the persistent compilation/benchmark cache | `autotune cache` |
| `completion` | Generate shell autocompletion (`bash`, `zsh`, `fish`) | `autotune completion zsh` |

---

## Benchmarks and Experimental Results

Full methodology, raw machine-readable JSON reports, and reproduction commands are archived in [AUDIT/BENCHMARK_METHODOLOGY.md](AUDIT/BENCHMARK_METHODOLOGY.md), [AUDIT/BENCHMARK_RESULTS.md](AUDIT/BENCHMARK_RESULTS.md), and [AUDIT/REPRODUCIBILITY_GUIDE.md](AUDIT/REPRODUCIBILITY_GUIDE.md).

### Test Environment
- **Hardware:** Apple M4 (`arm64-apple-darwin25.6.0`)
- **Compiler:** Homebrew LLVM/Clang `22.1.8` (`/opt/homebrew/opt/llvm/bin/clang`, `/opt/homebrew/opt/llvm/bin/opt`)
- **Workload:** `examples/matrix_transpose/kernel.c` with stdin `examples/matrix_transpose/input.txt` (`100`)
- **Mode:** Strictly offline (`--no-llm`), population `10`, generations `5`, `3` warmups + `10` measured runs
- **Note:** Measured on battery power (DVFS warning recorded in [AUDIT/BASELINE_REPORT.md](AUDIT/BASELINE_REPORT.md)).

### 1. Multi-Seed Reproduction (`autotune doctor` vs `clang -O3`)

| Seed | `clang -O3` Baseline | Autotune Candidate | Confirmed Speedup | Correctness | Grade | Winning Pass Pipeline |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `42` | 72.173 ms | 55.981 ms | **1.29×** | PASS | A | `gvn, mem2reg, invalidate<all>, gvn, memcpyopt, mem2reg` |
| `123` | 72.489 ms | 57.300 ms | **1.27×** | PASS | A | `gvn, mem2reg, gvn-hoist, gvn, invalidate<all>` |
| `999` | 72.692 ms | 56.582 ms | **1.28×** | PASS | A | `lower-atomic, gvn, mem2reg, sccp, mem2reg` |
| `2026` | 73.637 ms | 59.059 ms | **1.25×** | PASS | A | `gvn, invalidate<all>, mem2reg, gvn, gvn-hoist` |

### 2. Separate Independent `-O0`..`-O3` Sweep vs Seed 42 NPM Pipeline

All binaries produced the exact identical output checksum: `Matrix Transpose Check B[256][256]: 1313.2899`.

| Configuration | Median (ms) | Mean (ms) | Stdev (ms) | Speedup vs `-O3` |
| :--- | :---: | :---: | :---: | :---: |
| `clang -O0` | 78.112 | 78.109 | 0.793 | 0.91× |
| `clang -O1` | 73.603 | 75.005 | 7.804 | 0.96× |
| `clang -O2` | 72.654 | 72.373 | 1.849 | 0.98× |
| `clang -O3` | 70.943 | 71.064 | 1.662 | 1.00× |
| `seed42_npm` (`-x ir -`) | **54.791** | **55.398** | 2.400 | **1.295×** |

These measurements are specific to this strided `matrix_transpose` kernel, compiler version, and Apple M4 hardware. They are **not** a universal guarantee that custom pass pipelines will outperform `-O3` on arbitrary workloads. Note that `MacOSPerformanceRunner` wraps full `subprocess.Popen` execution, so timing includes subprocess spawn overhead (small relative to this `55–78 ms` kernel, larger for `<10 ms` workloads).

---

## Correctness and Execution Isolation

Every candidate is compiled, executed, and validated **before** it is eligible for performance ranking:
- Non-zero exit codes, POSIX signals (`SIGSEGV`, `SIGABRT`, etc.), and timeouts are rejected.
- Built-in validators (`ExitCode`, `Stdout`, `ExactOutput`, `Checksum`, `NumericTolerance`) verify equivalence against the baseline output.
- Generated reproduction commands use valid `opt -passes='function(...)'` and `clang -x ir -` pipelines (verified end-to-end by regression tests).

**Honest Isolation Threat Model:** `SandboxExecutor` enforces **process-group isolation (`start_new_session=True`), wall-clock timeouts (`kill_process_group`), and streaming bounded 10 MB stdout/stderr truncation**. It is **not** an OS-level security sandbox (no namespaces, cgroups, or seccomp). Do not run untrusted C/C++ code outside a disposable VM or hardened container. See [AUDIT/SECURITY_AUDIT.md](AUDIT/SECURITY_AUDIT.md) and [AUDIT/CORRECTNESS_VALIDATION.md](AUDIT/CORRECTNESS_VALIDATION.md).

---

## Offline Mode

Pass `--no-llm` to disable all external LLM API calls:

- Candidate seeding uses `HeuristicSeedClient` driven purely by local AST features.
- Genetic search, LLVM compilation, correctness checks, benchmarking, caching, and reporting all operate locally.
- Verified with `socket.socket.connect` monkeypatched to fail in [tests/unit/test_audit_regressions.py](tests/unit/test_audit_regressions.py): zero network connections were attempted.

---

## Project Structure

```text
autotune/
├── src/autotune/          # Core package (CLI, LLVM driver, AST, GA, LLM, sandbox, reporting, services)
├── tests/
│   ├── unit/              # Unit and regression tests (including test_audit_regressions.py)
│   └── integration/       # End-to-end CLI, cache, compiler, and example kernel tests
├── examples/              # 15 curated C/C++ benchmark workloads
├── docs/                  # Technical guides, CLI reference, architecture, launch kit
├── AUDIT/                 # Engineering audit reports, baseline, benchmarks, security, packaging
├── RESEARCH/              # Literature review, related work, research gaps, LLVM readiness
├── FINAL_REPORT/          # Repository cleanup and hygiene report
├── packaging/homebrew/    # Homebrew formula
├── cmake/                 # CMake integration helper
├── scripts/               # Environment checks, PolyBench fetcher, demo and release scripts
├── .github/               # CI, Docker/GHCR, PyPI, binary workflows and issue/PR templates
├── Dockerfile             # Zero-setup Python + Clang/LLVM container
├── action.yml             # GitHub Action for autotune guard
├── CITATION.cff           # Citation metadata
└── pyproject.toml         # Package metadata and build configuration
```

---

## Testing and Quality Assurance

Run the full test suite locally:

```bash
# All unit, regression, and integration tests
pytest -q

# Focused audit regression suite (LLVM 22 passes, offline check, -x ir - reproducer)
pytest tests/unit/test_audit_regressions.py -v
```

**Latest Verified Result (macOS ARM64, Python 3.11.15, Homebrew LLVM 22.1.8):**
- **208 passed** across the full unit, regression, statistical, execution-hardening, and integration suite.
- **48/48** `KNOWN_VALID_PASSES` (including `default<O1>`–`default<Oz>`) accepted by installed `opt 22.1.8`.
- **Backend CodeGen:** `emit_executable()` uses `-O3 -Xclang -disable-llvm-optzns` (preserving `opt`'s middle-end IR while enabling `-O3` backend codegen).
- **Reports & Discourse Draft:** [FINAL_REPORT/OPTIMIZATION_ENGINE_V2_REPORT.md](FINAL_REPORT/OPTIMIZATION_ENGINE_V2_REPORT.md) · [FINAL_REPORT/FINAL_ENGINEERING_READINESS_REPORT.md](FINAL_REPORT/FINAL_ENGINEERING_READINESS_REPORT.md) · [docs/llvm-discourse-show-and-tell.md](docs/llvm-discourse-show-and-tell.md).

---

## Research and Related Work

Autotune Doctor builds on established compiler phase-ordering literature (Cooper et al., OpenTuner, CompilerGym, Ashouri et al., Meta LLM Compiler). See:

- [RESEARCH/LITERATURE_REVIEW.md](RESEARCH/LITERATURE_REVIEW.md)
- [RESEARCH/RELATED_WORK_COMPARISON.md](RESEARCH/RELATED_WORK_COMPARISON.md)
- [RESEARCH/RESEARCH_GAPS.md](RESEARCH/RESEARCH_GAPS.md)
- [RESEARCH/LLVM_ECOSYSTEM_READINESS.md](RESEARCH/LLVM_ECOSYSTEM_READINESS.md)

---

## Contributing

Contributions from compiler engineers, Python developers, and researchers are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

```bash
git clone https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor.git
cd Autotune-The-Phase-Ordering-CLI-Doctor
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
git checkout -b feat/my-improvement
pytest -q
```

Good first contribution areas:
- Adding target workloads or PolyBench/C cross-platform benchmarks.
- Integrating LLVM optimization remarks (`-fsave-optimization-record`) into `explain`.
- Improving streaming output limits and POSIX `setrlimit` bounds in `SandboxExecutor`.
- Adding Linux `x86_64` / `arm64` benchmark reproductions.

---

## Roadmap

- **Completed:** LLVM 14–22 NPM driver (`48/48` passes on LLVM `22.1.8`), `-O3 -Xclang -disable-llvm-optzns` backend lowering, permanent `default<O3>` anchor, live LLVM YAML remarks seeding, interleaved AB/BA Student's *t* paired confirmation with conservative Bonferroni-equivalent gating, `--cflags` / `--compile-commands`, C++ stdlib linking, offline `--no-llm` mode, streaming bounded 10 MB stdout/stderr capture with async stdin, correctness gates, GHCR Dockerfile, and `CITATION.cff`.
- **Planned:** Controlled AC-power multi-seed reruns, in-kernel timing parser (`__AUTOTUNE_TIME_NS__`) in `MacOSPerformanceRunner`, POSIX `setrlimit` bounds in `SandboxExecutor`, `BASELINE_FAILURE` explicit verdict, expanded `stress/orchestrator.py` failure classification.
- **Research Opportunities:** Controlled LLM-vs-heuristic multi-seed ablations, cross-architecture Linux `x86_64` benchmarks, optimization-remarks root-cause attribution, multi-TU LTO bitcode tuning.

---

## Limitations

- **LLVM version sensitivity:** Valid passes and pass behavior vary across LLVM major releases; `clang` and `opt` should match.
- **Platform testing:** Primary deep audit performed on macOS `arm64` (Apple M4); Linux `perf` counters are unavailable on macOS.
- **Workload dependence:** Speedups over `-O3` are workload-specific and not guaranteed across general applications.
- **Subprocess timing overhead:** `MacOSPerformanceRunner` includes process spawn overhead, which can increase variance on very fast (`<10 ms`) kernels.
- **Execution isolation:** Process-group timeouts only; not a security sandbox for untrusted code.
- **Correctness boundaries:** Output equivalence checks cannot prove the absence of all undefined behavior or latent compiler bugs.

---

## License and Acknowledgements

Licensed under the [Apache License 2.0](LICENSE).

Autotune Doctor builds on top of the [LLVM Compiler Infrastructure](https://llvm.org/) and [Clang](https://clang.llvm.org/). To cite this software in academic work, see [CITATION.cff](CITATION.cff).
