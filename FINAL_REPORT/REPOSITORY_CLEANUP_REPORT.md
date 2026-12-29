# Repository Cleanup & Production Hygiene Report

- **Date**: 2026-12-29
- **Starting Commit**: `c4615df8581bb4822686a071c5b05c313899f146` (`main`)
- **Cleanup Branch**: `chore/repository-cleanup` (NOT pushed to `main`)
- **Push Policy**: Local cleanup branch only; awaiting explicit approval before pushing or merging.

> **Status Addendum (2026-12-29):** Following user approval, `chore/repository-cleanup` (cleanup commit `036d74d` and README rewrite `37af938`) was subsequently pushed and fast-forward merged into `main`. The notes below reflect the historical state at the time the cleanup report was written.

---

## 1. Original vs. Final Root Structure

### Before Cleanup
Root contained:
- 3 superseded duplicate Markdown docs (`ARCHITECTURE.md`, `DEVELOPMENT.md`, `RESEARCH_READINESS.md`)
- 20 loose historical JSON benchmark reports (`*_report.json`, `*_summary.json`, `report_sha256.json`, `matrix_transpose_scaling_budget_*.json`)
- 4 loose LLVM bitcode files (`raw.bc`, `opt.bc`, `opt_o3.bc`, `opt_test.bc`)
- 4 loose compiled executables (`b.bin`, `c.bin`, `cholesky.bin`, `tmp_2mm.bin`)
- 10 loose LLVM `.dot` dumps (`ddg.*.dot`, `domonly.*.dot`, `postdomonly.*.dot`, `.main.dot`)
- Regenerable build/coverage directories (`build_demo/`, `dist/`, `.coverage`)

### After Cleanup
Root now contains only canonical project metadata, configuration, source, tests, docs, examples, packaging, CI, `AUDIT/`, `RESEARCH/`, `FINAL_REPORT/`, and `benchmarks/historical_results/` (gitignored archive of historical JSON reports).

---

## 2. Files Removed

### Tracked Files Removed (`git rm`)
| File | Why Safe to Remove |
| :--- | :--- |
| `ARCHITECTURE.md` | Superseded 40-line duplicate of authoritative `docs/architecture.md` (109 lines, linked from `docs/README.md`). Zero inbound references found. |
| `DEVELOPMENT.md` | Superseded 53-line duplicate of authoritative `docs/development.md` (63 lines, linked from `docs/README.md`). Zero inbound references found. |
| `RESEARCH_READINESS.md` | Outdated August 2026 assessment (cited `51/51` tests); superseded by `AUDIT/` and `RESEARCH/` reports. Zero inbound references found. |

### Untracked / Gitignored Generated Artifacts Removed
| Artifact(s) | Why Safe to Remove |
| :--- | :--- |
| `raw.bc`, `opt.bc`, `opt_o3.bc`, `opt_test.bc` | Regenerable LLVM bitcode outputs. |
| `b.bin`, `c.bin`, `cholesky.bin`, `tmp_2mm.bin` | Regenerable compiled scratch binaries. |
| `ddg.*.dot`, `domonly.*.dot`, `postdomonly.*.dot`, `.main.dot` | Regenerable LLVM CFG/DDG Graphviz dumps. |
| `.coverage` | Regenerable pytest coverage database. |
| `build_demo/` (11 MB allocated on exFAT) | Regenerable demo build output directory. |
| `dist/` (5 MB allocated on exFAT) | Regenerable packaging output directory. |

---

## 3. Files Moved (Preserved — Zero Data Loss)
- All 20 historical root `*_report.json`, `*_summary.json`, `matrix_transpose_scaling_budget_*.json`, and `report_sha256.json` files were **moved (not deleted)** into `benchmarks/historical_results/`.

---

## 4. Files Retained & Why
- `README.md`, `LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `CITATION.cff`, `pyproject.toml`, `Makefile`, `Dockerfile`, `.dockerignore`, `action.yml`, `.env.example` — standard open-source, packaging, and GitHub governance files.
- `src/autotune/` — complete runtime package (all 30 CLI commands preserved).
- `tests/` — all 49 test files preserved (unit, integration, audit regressions).
- `examples/` — all 15 example workloads preserved.
- `docs/`, `wiki/` — full documentation library (`0` broken local links verified across `README.md` and `docs/README.md`).
- `AUDIT/`, `RESEARCH/` — complete verified audit findings, raw `matrix_transpose` JSONs, literature review, and LLVM readiness assessment.
- `.github/` — all 4 workflows (`ci.yml`, `docker.yml`, `publish.yml`, `binaries.yml`) and issue/PR templates.
- `cmake/`, `packaging/homebrew/`, `scripts/` — build integration, packaging, and helper scripts.

---

## 5. Hygiene, Security & Configuration Updates
- **`.gitignore`**: Added `.*.dot` so hidden LLVM CFG dumps (e.g., `.main.dot`) cannot pollute `git status`.
- **`Makefile`**: Extended `clean` target to also remove `build_demo/`, `*.bc`, `*.dot`, and `.*.dot`.
- **Secret / personal-path scan**: Verified **zero** API keys, tokens, or `/Users/sandeep` paths in tracked source, test, doc, CI, or audit files.

---

## 6. Unresolved Optional Cleanup Candidates (Left Intact)
- `.autotune/` (~15 GB disk allocation on 1 MB-cluster exFAT volume) and `.autotune_runs/` (~1.5 GB) — gitignored local run caches left untouched to preserve user run history.
- `polybench/` (~11 MB) — gitignored external benchmark checkout left untouched.
- `.venv/` (~7.6 GB on 1 MB-cluster exFAT) — contains stale `autotune==0.1.0` and `autotune-doctor==0.2.1` metadata alongside editable `0.5.1`; recreating a fresh venv is recommended when convenient.
- `docs/changelog.md` & `docs/contributing.md` — retained because `docs/README.md` links to them; consider consolidating with root `CHANGELOG.md` / `CONTRIBUTING.md` in a future docs pass.

---

## 7. Post-Cleanup Validation
- **Link check (`README.md`, `docs/README.md`)**: `0` broken local links.
- **Package build (`python -m build --no-isolation`)**: PASS — `autotune_doctor-0.5.1.tar.gz` (131 KB) and `autotune_doctor-0.5.1-py3-none-any.whl` (162 KB).
- **Test suite (`pytest -q`)**: **173 passed in 66.74s** (0 failures, 0 regressions).
- **Compatibility risk**: None — zero runtime code or CLI behavior modified during cleanup.
