# Security & Offline Mode Audit

## Verified Controls
- **Offline `--no-llm` mode**: Verified by monkeypatching `socket.socket.connect` to raise `AssertionError`. `HeuristicSeedClient` generated 4 candidate pipelines with zero network attempts.
- **No shell injection in `CompilerDriver` / `SandboxExecutor`**: Subprocess invocations use argument lists (`subprocess.run([...])`, `subprocess.Popen([...])`), never `shell=True`.
- **API key storage**: `CredentialStore` uses environment variables and the OS keyring (`keyring`), avoiding plaintext secret files.
- **Gemini API key transport (FIXED)**: Previously passed via `?key=...` query parameter; now sent via the `x-goog-api-key` HTTP header.
- **LLM failure logging (FIXED)**: Logs only exception class name (`type(exc).__name__`), never API keys or full request URLs.

## Honest Sandbox Threat Model
- `SandboxExecutor` provides **process-group isolation (`start_new_session=True`), wall-clock timeout enforcement (`kill_process_group`), and a post-read 10MB output truncation cap**.
- It is **NOT** a security boundary against malicious/untrusted C/C++ code. There are no OS namespaces, cgroups, seccomp filters, or filesystem jails. Untrusted code must be executed inside a disposable VM or hardened container (e.g., Docker with `--network=none --memory=... --cpus=...`).
- False Linux `has_cgroups=True` / `has_namespaces=True` claims in `src/autotune/sandbox/isolation.py` have been removed.

## Remaining Hardening Recommendations
1. Replace post-`communicate()` 10MB cap with streaming bounded reads to prevent parent-process OOM from runaway stdout.
2. Add optional `resource.setrlimit` (`RLIMIT_AS`, `RLIMIT_CPU`, `RLIMIT_FSIZE`) inside `preexec_fn` for POSIX resource bounds.
