# LLVM Ecosystem Readiness Assessment

## Current Status
**Autotune Doctor is an independent open-source project** (Apache-2.0, independent from LLVM unless officially accepted).

## Evaluation Against Official LLVM Routes
| Route | Official Bar | Current Readiness | Assessment |
| :--- | :--- | :---: | :--- |
| **A. LLVM Discourse Show & Tell** (`discourse.llvm.org`) | Working tool, honest benchmarks, reproducible command | **Ready now** | Share the `matrix_transpose` LLVM 22.1.8 finding + `-x ir -` reproducer and ask for feedback on NPM pass modeling |
| **B. LLVM Open Projects Listing** | Scoped student/contributor research projects | **Near-ready** | Good candidate once optimization-remarks analysis and multi-TU LTO milestones are clearly scoped |
| **C. LLVM Incubator Process** | Sustained community, LLVM-aligned C++/Python engineering, multiple active maintainers, LLVM license (`Apache-2.0 WITH LLVM-exception`) | **Not yet ready** | Requires multi-maintainer governance, Linux x86_64/arm64 CI validation of real benchmarks, and SPDX license consideration |
| **D. Upstream `llvm-project` Inclusion** | Core compiler infrastructure need | **Not appropriate** | Best kept as an independent ecosystem tool consuming `clang`/`opt` |

## Key Strengths
- Modern LLVM New Pass Manager (`opt -passes=...`) validated **43/43** on Homebrew LLVM 22.1.8.
- Clean Apache-2.0 licensing, `CITATION.cff`, GHCR multi-arch Docker image, and `pyproject.toml` packaging.
- Honest empirical claims and reproducible standalone commands.

## Recommended Next Steps Before Broad LLVM Announcement
1. Add a controlled ablation comparing `--no-llm` vs LLM-seeded GA.
2. Add Linux `x86_64` benchmark results alongside Apple M4 `arm64`.
3. Update `packaging/homebrew/autotune.rb` SHA256 to `v0.5.1` and push a patch release containing the audit fixes (`-x ir -`, pass alias canonicalization, honest sandbox caps, Gemini header fix, `bench-suite` p-value fix).
