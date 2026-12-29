# Feature Implementation Matrix

| Feature / Command | Classification | Evidence |
| :--- | :--- | :--- |
| `autotune doctor` (flagship + toolchain check) | **Fully implemented** | Verified live on Apple M4 / LLVM 22.1.8; 4/4 seeds reproduced `matrix_transpose` |
| `search`, `optimize`, `diagnose`, `profile` | **Fully implemented** | `--help` verified; unit tests pass |
| `config` (OS keyring + env vars) | **Fully implemented** | `CredentialStore` verified; `test_security_keys.py` passes |
| `status`, `history`, `runs`, `cache`, `knowledge` | **Fully implemented** | `--help` verified; SQLite cache/store unit tests pass |
| `bench-suite` (parallel stress orchestrator) | **Implemented (defect fixed)** | Fake constant p-value sample bug fixed in `stress/orchestrator.py` |
| `explain`, `report`, `markdown`, `export`, `apply` | **Fully implemented** | `--help` verified; prescription `-x ir -` bug fixed |
| `gate`, `guard`, `compare`, `diff`, `diff-ir`, `inspect` | **Fully implemented** | `--help` verified; unit tests pass |
| `bundle`, `reproduce`, `validate`, `resume`, `init`, `completion`, `version` | **Fully implemented** | `--help` verified (30/30 commands exit 0) |
| `--no-llm` offline mode | **Fully implemented** | Verified zero `socket.socket.connect` calls in regression test |
| `--cflags` & `--compile-commands` | **Fully implemented** | Added and verified with C++ stdlib + custom header test |
| OS-level security sandbox (cgroups/namespaces) | **Missing (honestly documented)** | Subprocess process-group + timeout only; false capability claim removed |
| Linux `perf` hardware counters on macOS | **Not applicable on macOS** | Correctly warns `E-01` and uses macOS monotonic timing |
| Streamed pre-OOM stdout cap | **Partially implemented** | 10MB cap enforced post-`communicate()` |
