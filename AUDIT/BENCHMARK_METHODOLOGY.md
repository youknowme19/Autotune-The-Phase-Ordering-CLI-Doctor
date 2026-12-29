# Benchmark Methodology & Limitations

## Experimental Protocol
- **Hardware**: Apple M4 (`arm64-apple-darwin25.6.0`, `RELEASE_ARM64_T8132`)
- **Compiler**: Homebrew LLVM/Clang `22.1.8` (`/opt/homebrew/opt/llvm/bin/clang`, `/opt/homebrew/opt/llvm/bin/opt`)
- **Power State**: Battery Power (noted as a potential DVFS variance source)
- **Workload**: `examples/matrix_transpose/kernel.c` with `examples/matrix_transpose/input.txt` (`100`)
- **Baseline Sweep**: `-O0`, `-O1`, `-O2`, `-O3` compiled with identical compiler binary and target
- **Repetitions**: 3 warm-up runs + 10 measured runs per binary (`MacOSPerformanceRunner` / `time.perf_counter_ns`)
- **Mode**: Strictly offline (`--no-llm`, zero network calls)

## Known Measurement Limitations
1. **Subprocess spawn overhead**: `MacOSPerformanceRunner` times the full `SandboxExecutor.execute()` call (including `subprocess.Popen` startup/teardown). For fast `<10 ms` kernels, spawn overhead inflates relative noise; for `matrix_transpose` (`55–78 ms`), spawn overhead is a small fraction of runtime.
2. **No Linux `perf` counters on macOS**: Hardware cycle/cache-miss/branch-miss counters are unavailable via `perf_event_open` on Darwin (correctly flagged as warning `E-01`).
3. **Battery power DVFS**: Running on battery can introduce frequency-scaling drift; AC power and idle background conditions are recommended for publication-grade runs.
4. **In-kernel timing markers**: `__AUTOTUNE_TIME_NS__:` markers are stripped during correctness verification but not yet parsed by `MacOSPerformanceRunner` to isolate kernel-only runtime.
