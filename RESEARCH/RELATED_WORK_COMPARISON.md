# Related Work Comparison

| Dimension | OpenTuner | CompilerGym | Meta LLM Compiler | **Autotune Doctor** |
| :--- | :--- | :--- | :--- | :--- |
| Primary Target | General autotuning | RL research benchmark | Pre-trained LLM pass prediction | Developer CLI for C/C++ |
| LLVM NPM (14–22) | Manual plugin | Legacy/deprecated focus | IR-level model | **Native `opt -passes=`** |
| Offline Zero-Network Mode | Yes | Yes | Local weights required | **Yes (`--no-llm`)** |
| Correctness Verification | User-supplied script | Reward/proxy focused | IR equivalence / tests | **Built-in Exit/Stdout/Exact/Checksum/Numeric** |
| Statistical Confirmation | Basic best/mean | Episode reward | Code size / pass rate | **Welch's t-test, Mann-Whitney U, Cohen's *d*, CV%** |
| Project Flags (`compile_commands.json`) | Manual | N/A | N/A | **Built-in (`--cflags`, `--compile-commands`)** |
| CI Regression Gate | No | No | No | **Yes (`autotune guard`, `action.yml`)** |
