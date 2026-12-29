# Correctness & Miscompilation Validation Audit

## Implemented Validation Strategies (`src/autotune/benchmark/correctness.py`)
- `ExitCodeValidator`: Checks `candidate_res.success` and exact exit code equality.
- `StdoutValidator`: Strips `__AUTOTUNE_TIME_NS__:` timing markers and compares stdout.
- `ExactOutputValidator` (`ExitCodeAndStdoutStderrValidator`): Checks exit code, cleaned stdout, and stderr.
- `ChecksumValidator`: Recognizes PolyBench dump/checksum markers and SHA-256 digests.
- `NumericToleranceValidator`: Supports floating-point tolerance comparisons (present in module).

## Verified Failure Mode Coverage
- Non-zero exits and POSIX signals (`SIGSEGV`, `SIGABRT`, etc.) are decoded in `SandboxExecutor.execute()` and always rejected (`success=False`).
- Timeouts trigger `kill_process_group(proc)` and return `timed_out=True, success=False, ErrorCode.E02`.
- Output divergence in `ExactOutputValidator` / `StdoutValidator` sets `verdict=ValidationVerdict.INCORRECT`.
- In our independent `matrix_transpose` benchmark across `-O0`, `-O1`, `-O2`, `-O3`, and the winning `seed42_npm` pipeline, every binary produced the exact same checksum: `Matrix Transpose Check B[256][256]: 1313.2899`.

## Known Gaps / Future Hardening
1. `ExactOutputValidator` checks `candidate_res.success` but should also explicitly emit a dedicated `BASELINE_FAILURE` verdict if `baseline_res.success` is `False`.
2. Distinguish `RUNTIME_CRASH`, `RUNTIME_TIMEOUT`, `OUTPUT_MISMATCH`, and `SILENT_MISCOMPILATION` explicitly inside `stress/orchestrator.py` (currently `timeout_count` stays `0`).
3. Differential testing across randomized inputs and `-fsanitize=undefined,address` baseline checks are recommended for detecting UB-driven false miscompilation reports.
