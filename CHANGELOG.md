# Changelog

All notable changes to the **Autotune** project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.6.0] - 2026-12-30 — Optimization Engine V2 & Statistical Validation

### Added (Optimization Engine V2)
- **Backend `-O3` CodeGen Fix**: `CompilerDriver.emit_executable()` and `PrescriptionBuilder.build()` now invoke `-O3 -Xclang -disable-llvm-optzns`, enabling true `-O3` backend machine codegen without re-running Clang's middle-end IR pass pipeline. Bumped `CACHE_SCHEMA_VERSION` to `2` to invalidate stale `-O0`-codegen entries.
- **Permanent `default<O3>` Anchor & Baseline-Aware Search**: Added `default<O1>`, `default<O2>`, `default<O3>`, `default<Os>`, and `default<Oz>` as `PassType.MODULE` (48/48 `KNOWN_VALID_PASSES` verified on Homebrew LLVM `22.1.8`) and pinned `default<O3>` across every generation via `GeneticAlgorithmEngine.ensure_baseline_anchor()`.
- **5-State Statistical Acceptance Gate**: Added `classify_candidate_outcome()` (`CORRECTNESS_FAILED`, `PERFORMANCE_REGRESSION`, `PERFORMANCE_INCONCLUSIVE`, `PERFORMANCE_PARITY`, `PERFORMANCE_IMPROVED`) with `retained_baseline` fallback to verified `-O3`.
- **Interleaved AB/BA Paired Benchmarking (`src/autotune/benchmark/paired.py`)**: Power-source detection, exact two-sided Student's *t* `p`-value (pure-Python regularized incomplete beta), small-sample `t`-critical 95% CIs, `NaN`/`inf`/negative guards, and `holm_bonferroni_adjust()` (applied conservatively as Bonferroni-equivalent in `DoctorService.run()`).
- **LLVM YAML Optimization Remarks (`src/autotune/llvm/remarks.py`)**: Dependency-free `-fsave-optimization-record=yaml` parser wired into `HeuristicSeedClient` to inject remarks-guided offline refinement seeds.
- **Non-Blocking Async Stdin**: Moved `stdin` delivery onto a daemon thread in `SandboxExecutor` so timeouts cover full execution including large unread stdin.
- **LLVM Discourse Draft & Reports**: Added `docs/llvm-discourse-show-and-tell.md` and `FINAL_REPORT/OPTIMIZATION_ENGINE_V2_REPORT.md`.

### Fixed
- **Executable Reproducible Commands (`F-01`)**: Fixed `PrescriptionBuilder.build()` to emit `opt -passes='function(...)'` and `clang -x ir -` instead of `-x assembler -` and raw pass names.
- **Statistical Integrity in `bench-suite` (`F-02`)**: Removed synthetic constant candidate samples `[best.fitness] * len(b_samples)` from Welch's *t*-test calculation in `stress/orchestrator.py`.
- **LLVM 22 NPM Pass Alias Canonicalization (`F-03`)**: Canonicalized `slp-vectorize` and `loweratomic` inside `LLVMPassRegistry.construct_npm_pipeline_string()` (43/43 `KNOWN_VALID_PASSES` verified on Homebrew LLVM 22.1.8).
- **Honest Sandbox Capability Reporting (`F-04`)**: Removed inaccurate Linux `has_cgroups=True` / `has_namespaces=True` flags in `sandbox/isolation.py`.
- **Cross-Platform RSS Units (`F-05`)**: Corrected macOS bytes vs. Linux KB handling for `ru_maxrss` in `sandbox/executor.py`.
- **LLM Security & Observability (`F-06`)**: Moved Gemini API key from URL query string to `x-goog-api-key` header and added sanitized fallback warning logs.
- **AST Operator Precedence (`F-07`)**: Fixed `FunctionDecl` check in `analysis/ast.py`.

### Changed
- Added `AUDIT/`, `RESEARCH/`, and `FINAL_REPORT/` engineering, benchmark, security, and literature review artifacts.
- Removed superseded duplicate root docs (`ARCHITECTURE.md`, `DEVELOPMENT.md`, `RESEARCH_READINESS.md`) and updated `.gitignore` / `Makefile` clean targets.
- Rewrote `README.md` to technical LLVM-community documentation standards.

### Security
- Updated `SECURITY.md` supported versions (`0.5.x`), honest execution-isolation boundaries, and private reporting via GitHub Security Advisories.

---

## [0.5.1] - 2026-12-06 — Real-World C/C++ Support & Distribution Release

### Added
- **Custom `--cflags` Support**: Added `--cflags` to `autotune doctor` with compile/link flag splitting (`CompilerDriver.split_compile_and_link_flags()`) and cache-key inclusion.
- **CMake / Meson / Bear `compile_commands.json` Integration**: Added `--compile-commands` flag extraction in `autotune/llvm/compile_commands.py`.
- **Zero-Setup Docker & GHCR Workflow**: Added `Dockerfile`, `.dockerignore`, and `.github/workflows/docker.yml`.
- **Academic & Packaging Metadata**: Added `CITATION.cff`, `[project.urls]` and `keywords` in `pyproject.toml`, `docs/demo.tape`, and `docs/launch-kit.md`.

### Fixed
- **C++ Standard Library Linking**: Fixed `CompilerDriver.emit_executable()` to route C++ linking through `clang++` when `source_path` is provided.
- **CI Critical Linting**: Enforced `ruff check src/ tests/ --select E9,F63,F7,F82` in `.github/workflows/ci.yml`.

---

## [0.5.0] - 2026-09-03 — Compiler Intelligence & Integration Release

### Added
- **Toolchain Diagnostics & System Matrix**: Added `autotune version` command and `--json` export displaying platform, compiler, target triple, and timing calibration status.
- **Side-by-Side Experiment Diffing**: Added `autotune diff <report_a> <report_b>` command for comparative delta analysis of search runs.
- **Graphviz DOT Control Flow Graph**: Added `--export-dot` to `autotune inspect` for exporting basic block flowcharts into Graphviz DOT format.
- **Basic Block Heatmap Visualization**: Added instruction density bars (`████░░░░`) inside ASCII CFG terminal inspection.
- **Simulated Annealing Mutation Scheduling**: Integrated adaptive temperature decay into GA mutation rate schedule for balanced exploration and exploitation.
- **Selection Pressure & Rank Selection**: Added probabilistic selection pressure and rank-proportional selection operators in `Selector`.
- **Occam Parsimony Penalty**: Applied subtle pipeline length penalty in `FitnessEvaluator` to favor simpler, cleaner pass sequences.
- **Google Bazel Build Exporter**: Added native Bazel `genrule` export format to `autotune export --format bazel`.
- **Hermetic Dockerfile Container Export**: Added Dockerfile generator to `autotune export --format docker` for containerized benchmarking.
- **Chrome Tracing / Perfetto Event Traces**: Added event trace export in `autotune export --format trace`.
- **Benchmark Kernels Suite Expansion**: Added 4 new high-performance benchmark kernels:
  - BLAS-2 Dense Matrix-Vector Multiplication (`examples/gemv/kernel.c`)
  - Cooley-Tukey Radix-2 Fast Fourier Transform (`examples/fft/kernel.c`)
  - N-Body Gravitational Simulation (`examples/nbody/kernel.c`)
  - Compressed Sparse Row Matrix-Vector Multiplication (`examples/spmv/kernel.c`)
- **Peak Resident Memory (RSS) Tracking**: Integrated `ru_maxrss` child process memory tracking in `SandboxExecutor` and `PerformanceRunner`.
- **LRU Cache Quota & Selective Invalidation**: Added `enforce_lru_quota()` and `autotune cache clear-benchmarks` to selectively clear timing without losing bitcodes.
- **Jaccard Sequence Similarity Metric**: Added `similarity_to()` to `Individual` candidate model for provenance tracking.
- **Markdown History Export**: Added `autotune history --markdown` table output.
- **Automated Shell Benchmark Exporter**: Added `--export-sh` flag to `autotune doctor`.

### Changed
- **CI/CD Reliability**: Added multi-version LLVM search paths and GITHUB_PATH exports for Ubuntu and macOS runners.
- **Statistical Significance Guarding**: Added `--min-samples` threshold enforcement in `autotune guard`.

---

## [0.4.0] - 2026-09-02 — Enterprise Open-Source Edition

### Added
- **ASCII Control Flow Graph (CFG) Visualizer**: Added `--cfg` option to `autotune inspect` to render basic block flowcharts and instruction counts in the terminal.
- **Interactive Project Initialization**: Added `autotune init` to scan projects, write `.autotune.yml`, and configure `.gitignore`.
- **Shell Autocompletion**: Added `autotune completion [bash|zsh|fish]` generator for instant tab completion in developer terminals.
- **Pass DAG Optimizer**: Added `PassDAGOptimizer` to prune redundant consecutive idempotent passes in the genetic search loop.
- **Modern Build System Exporters**: Extended `autotune export` with native `ninja` build rules and `meson` build scripts.
- **CMake Drop-In Integration**: Added `cmake/Autotune.cmake` with `autotune_optimize_target()` macro for CMake build integration.
- **Reusable GitHub Action**: Added `action.yml` for turnkey CI performance regression guarding on pull requests.
- **Automated PR Markdown Tables**: Added `autotune markdown` and `autotune guard --comment-markdown` for GitHub CI PR commenting.
- **Team Cache Distribution**: Added `autotune cache export` and `autotune cache import` for sharing warm compilation caches.
- **CSV Matrix Export**: Added `autotune bench-suite --csv <path>` for spreadsheet benchmark analysis across whole suites.
- **Modern C++20 Standard Support**: Added automatic `-std=c++20` flags and C++ standard library routing.
- **Link-Time Optimization (LTO)**: Added full LTO and ThinLTO compilation support (`-flto`, `-flto=thin`).
- **Sanitizer Verification**: Added memory sanitizer verification (`-fsanitize`) during native binary generation.
- **Microarchitecture-Aware Pass Biasing**: Added target-specific seeds for Apple Silicon NEON and x86-64 AVX2/AVX-512 architectures.
- **New Benchmark Kernel**: Added 2D Image Convolution (`examples/conv2d/kernel.c`) with nested spatial filter operations.
- **Open-Source Community Governance**: Added `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` (Contributor Covenant v2.1), and `SECURITY.md`.
- **Automated Issue & PR Templates**: Added GitHub YAML forms for bug reports, feature requests, and benchmark submissions.

### Changed
- **Interactive Progress Bar**: Upgraded `autotune doctor` search UI with Unicode progress bars, real-time speedup tracking, and diversity metrics.
- **HTML Report Generator**: Added dark-mode glassmorphic styling, responsive layout, and one-click copy-to-clipboard buttons.
- **GitHub Actions CI**: Upgraded matrix across Ubuntu and macOS on Python 3.11 and 3.12 with automated profile and lint checks.

---

## [0.3.0] - 2026-08-30
- Initial production release with LLVM Pass Registry, Genetic Algorithm search, AST heuristic profiling, and statistical verification.
