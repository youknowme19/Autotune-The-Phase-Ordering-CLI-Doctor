# Reproducibility Guide

## Prerequisites
- Python 3.11 or 3.12
- LLVM / Clang 14–22 (tested on **Homebrew LLVM/Clang 22.1.8**, Apple M4 `arm64`)

## Clean Installation
```bash
python3.11 -m venv .venv-clean
source .venv-clean/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
autotune doctor
```

## Reproduce `matrix_transpose` vs `-O3`
```bash
for seed in 42 123 999 2026; do
  autotune doctor examples/matrix_transpose/kernel.c \
    -w examples/matrix_transpose/input.txt \
    --baseline -O3 --no-llm --population 10 --generations 5 --seed $seed \
    --output-json AUDIT/raw/matrix_transpose_seed_${seed}.json --ci
done
```

## Standalone Direct Compiler Reproduction (Seed 42)
After the fix in `src/autotune/reporting/prescription.py`, the emitted `reproducible_clang_command` uses `function(...)` and `-x ir -` and executes directly:
```bash
set -o pipefail
/opt/homebrew/opt/llvm/bin/clang -O0 -Xclang -disable-O0-optnone -emit-llvm -S examples/matrix_transpose/kernel.c -o - \
  | /opt/homebrew/opt/llvm/bin/opt -passes='function(gvn,mem2reg,invalidate<all>,gvn,memcpyopt,mem2reg)' -S -o - \
  | /opt/homebrew/opt/llvm/bin/clang -x ir - -o optimized_kernel.bin
printf "100\n" | ./optimized_kernel.bin
```
Expected stdout: `Matrix Transpose Check B[256][256]: 1313.2899`
