# Research Gaps & Potential Contributions

## Identified Gaps in Current Implementation
1. **Cross-architecture generalization**: Need empirical multi-seed runs on Linux `x86_64` (AMD Zen / Intel AVX-512) and Linux `arm64` in addition to Apple M4.
2. **Whole-program / multi-TU optimization**: Current workflow operates per translation unit (`.c`/`.cpp` → `.bc`), not full LTO bitcode archives across multi-file libraries.
3. **Optimization remarks integration**: Integrating `-fsave-optimization-record` / `-Rpass=` will explain *why* a pass pipeline beat `-O3` (e.g., whether `-O3` over-unrolled or thrashed L1 cache on `matrix_transpose`).
4. **LLM vs Offline ablation study**: Controlled multi-seed ablations (with identical budgets) comparing `HeuristicSeedClient` vs LLM-seeded GA are needed before claiming AI-guided seeding statistically outperforms pure heuristics.
5. **In-kernel timing & Linux `perf` parity**: Parsing `__AUTOTUNE_TIME_NS__:` markers in `MacOSPerformanceRunner` will remove subprocess-spawn variance for sub-10 ms kernels.

## Potential Research Contributions (`POTENTIAL_RESEARCH_CONTRIBUTIONS.md` summary)
- Reproducible, correctness-gated empirical benchmark dataset of LLVM 22 NPM phase-ordering wins over `-O3` on modern Apple Silicon (M4).
- Empirical study of why omitting aggressive loop transformations (`gvn, mem2reg, invalidate<all>, gvn, memcpyopt, mem2reg`) beats `clang -O3` by **1.25×–1.295×** on strided matrix transpose.
- Standardized statistical grading framework (Grade A–F) for compiler autotuning CI pipelines.
