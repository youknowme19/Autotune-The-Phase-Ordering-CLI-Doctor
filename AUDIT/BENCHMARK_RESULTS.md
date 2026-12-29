# Independent Benchmark Results

## 1. Multi-Seed `matrix_transpose` Reproduction vs `clang -O3`

Command executed for each seed (`42`, `123`, `999`, `2026`):
```bash
.venv/bin/autotune doctor examples/matrix_transpose/kernel.c \
  -w examples/matrix_transpose/input.txt \
  --baseline -O3 --no-llm --population 10 --generations 5 --seed <SEED> \
  --output-json AUDIT/raw/matrix_transpose_seed_<SEED>.json --ci
```

Raw machine-readable reports are stored in `AUDIT/raw/matrix_transpose_seed_{42,123,999,2026}.json`.

| Seed | `-O3` Baseline | Autotune Candidate | Confirmed Speedup | Correctness | Grade | Winning Pass Pipeline |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `42` | 72.173 ms | **55.981 ms** | **1.29×** | PASS | A | `gvn, mem2reg, invalidate<all>, gvn, memcpyopt, mem2reg` |
| `123` | 72.489 ms | **57.300 ms** | **1.27×** | PASS | A | `gvn, mem2reg, gvn-hoist, gvn, invalidate<all>` |
| `999` | 72.692 ms | **56.582 ms** | **1.28×** | PASS | A | `lower-atomic, gvn, mem2reg, sccp, mem2reg` |
| `2026` | 73.637 ms | **59.059 ms** | **1.25×** | PASS | A | `gvn, invalidate<all>, mem2reg, gvn, gvn-hoist` |

**Interpretation**: All 4 independent seeds reproduced a **1.25×–1.29×** speedup over `clang -O3` on Apple M4 with Homebrew LLVM 22.1.8 (matching the historical claim of ~1.26×–1.33×). Notably, the winning pipelines omit loop unrolling/vectorization on the strided `B[j][i] = A[i][j]` write pattern, suggesting `-O3`'s aggressive loop transformations are suboptimal for this kernel on M4.

## 2. Independent Controlled `-O0`..`-O3` Sweep vs Seed 42 NPM Pipeline

3 warmup runs + 10 measured runs per binary (`input = 100`):

| Configuration | Median (ms) | Mean (ms) | Stdev (ms) | Output Checksum | Speedup vs `-O3` |
| :--- | :---: | :---: | :---: | :--- | :---: |
| `clang -O0` | 78.112 | 78.109 | 0.793 | `1313.2899` | 0.91× |
| `clang -O1` | 73.603 | 75.005 | 7.804 | `1313.2899` | 0.96× |
| `clang -O2` | 72.654 | 72.373 | 1.849 | `1313.2899` | 0.98× |
| `clang -O3` | 70.943 | 71.064 | 1.662 | `1313.2899` | 1.00× |
| **`seed42_npm`** (`-x ir -`) | **54.791** | **55.398** | 2.400 | `1313.2899` | **1.295×** |

## 3. PolyBench/C Subset Status
The PolyBench/C directory (`polybench/`) is gitignored and not committed in the repository. `scripts/fetch_polybench.sh` is provided for fetching PolyBench/C externally; fresh PolyBench runs (`2mm`, `cholesky`, `atax`, `gemm`, `bicg`) were not executed in this offline audit session.
