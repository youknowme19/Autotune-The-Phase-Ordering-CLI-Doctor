# Baseline Environment & Verification Report

- **Date**: 2026-12-29
- **Git Commit**: `cc4056d002e4ea1e78d6c0f7d9b7bf0d5db8b8c6` (`main`, tag `v0.5.1`)
- **OS / Kernel**: `Darwin 25.6.0` (`RELEASE_ARM64_T8132`, Apple M4 `arm64`)
- **Power State**: Battery Power (Autotune correctly warned about DVFS throttling variance)
- **Python**: `3.11.15` (`.venv/bin/python`)
- **Compiler Toolchain**:
  - Clang: `/opt/homebrew/opt/llvm/bin/clang` — Homebrew clang version `22.1.8` (`arm64-apple-darwin25.6.0`)
  - Opt: `/opt/homebrew/opt/llvm/bin/opt` — Homebrew LLVM version `22.1.8` (Host CPU: `apple-m4`)
  - Default `PATH` note: `/usr/bin/clang` exists; `opt` is not on default `PATH` but Autotune's `find_tool()` automatically discovers `/opt/homebrew/opt/llvm/bin/opt`.

## Baseline Checks

| Command | Exit Code | Result | Notes |
| :--- | :---: | :---: | :--- |
| `.venv/bin/autotune doctor` | 0 | PASS | Detected Python 3.11.15, macOS arm64, Homebrew Clang/Opt 22.1.8; warned E-01 (no Linux perf) & Battery Power |
| CLI `--help` sweep (30 commands) | 0 | PASS | 30/30 commands returned exit code 0 |
| Live LLVM 22 pass check (`KNOWN_VALID_PASSES`) | 0 | 41/43 → **43/43** | `loweratomic` and `slp-vectorize` failed before alias canonicalization fix |
| Socket-blocked `--no-llm` test | 0 | PASS | 4 offline seeds generated with zero network connections |
| `tests/unit/test_audit_regressions.py` | 0 | **6/6 PASS** | Covers alias canonicalization, 43/43 LLVM 22 passes, honest sandbox caps, offline mode, Gemini header/logging, `-x ir -` execution |
| Full `pytest` suite (pre-fix baseline) | 0 | **167/167 PASS** | 73.24s |
