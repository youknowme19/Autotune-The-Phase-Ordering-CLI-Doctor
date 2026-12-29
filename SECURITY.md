# Security Policy

## Supported Versions

Security updates are provided on a best-effort basis for the latest release line:

| Version | Supported |
| ------- | --------- |
| `0.5.x` | Yes       |
| `< 0.5.0` | No      |

---

## Security & Execution Boundaries

1. **Credential Storage & Logging**
   - Optional LLM API keys are read from environment variables or stored via the OS keyring (`keyring`: macOS Keychain / Linux SecretService).
   - `GeminiClient` transmits its API key via the `x-goog-api-key` HTTP header rather than the URL query string.
   - LLM provider fallback warnings log only the exception class name, never API keys or request URLs.
   - When `--no-llm` is passed, `HeuristicSeedClient` runs purely locally with zero network calls (verified with `socket.socket.connect` blocked).
2. **Process Execution Limits (Not a Security Sandbox)**
   - `SandboxExecutor` runs candidate binaries via `subprocess.Popen(..., start_new_session=True)` with wall-clock timeout termination (`kill_process_group`) and a **post-read 10 MB stdout/stderr truncation cap**.
   - It does **not** enforce OS-level sandboxing (no Linux namespaces, cgroups, seccomp, chroot, or `RLIMIT_AS` memory limits).
   - Do **not** compile or execute untrusted C/C++ code directly on a host machine. Use a disposable VM or hardened container (e.g., Docker with `--network=none`, `--memory`, and `--cpus` limits).
3. **Subprocess Invocation**
   - Compiler and runner commands are passed as argument lists without `shell=True`.
4. **Non-Destructive Workflows**
   - `autotune doctor` and `autotune apply` write artifacts to separate output directories and do not overwrite original source files.

See [AUDIT/SECURITY_AUDIT.md](AUDIT/SECURITY_AUDIT.md) for full audit findings and remaining hardening items.

---

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.

Instead, report privately through **GitHub Security Advisories**:
https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/security/advisories/new

Please include:
- Description of the vulnerability and affected component/version.
- Minimal reproduction steps or proof-of-concept.
- Potential impact and suggested remediation (if known).

Reports are reviewed on a best-effort basis by the project maintainer.
