"""
Isolated subprocess sandbox executor.
"""

import os
import subprocess
import tempfile
import threading
from typing import List, Optional, Tuple
from pydantic import BaseModel

from autotune.doctor.errors import DoctorError, ErrorCode
from autotune.sandbox.timeout import kill_process_group

_REAL_POPEN = subprocess.Popen


class SandboxExecutionResult(BaseModel):
    success: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    timed_out: bool = False
    error_message: Optional[str] = None
    peak_memory_kb: Optional[int] = None


class SandboxExecutor:
    """Executes candidate binaries in an isolated process sandbox with strict timeouts."""

    def __init__(self, default_timeout_seconds: float = 5.0):
        self.default_timeout_seconds = default_timeout_seconds

    def execute(
        self,
        binary_path: str,
        workload_path: Optional[str] = None,
        binary_args: Optional[List[str]] = None,
        timeout_seconds: Optional[float] = None,
        cwd: Optional[str] = None,
    ) -> SandboxExecutionResult:
        timeout = (
            timeout_seconds
            if timeout_seconds is not None
            else self.default_timeout_seconds
        )
        if not os.path.exists(binary_path):
            return SandboxExecutionResult(
                success=False,
                exit_code=-1,
                error_message=f"Binary not found: {binary_path}",
            )

        cmd = [os.path.abspath(binary_path)]
        if binary_args:
            cmd.extend(binary_args)

        stdin_data: Optional[str] = None

        if workload_path and os.path.exists(workload_path):
            with open(workload_path, "r", encoding="utf-8") as f:
                stdin_data = f.read()

        execution_dir = cwd or os.path.dirname(os.path.abspath(binary_path))

        MAX_STREAM_BYTES = 10 * 1024 * 1024
        CHUNK_BYTES = 65536

        def _drain_stream(pipe, stream_name: str, out_box: List[str]) -> None:
            buf = bytearray()
            truncated = False
            try:
                while True:
                    chunk = pipe.read(CHUNK_BYTES)
                    if not chunk:
                        break
                    remaining = MAX_STREAM_BYTES - len(buf)
                    if remaining > 0:
                        buf.extend(chunk[:remaining])
                        if len(chunk) > remaining:
                            truncated = True
                    else:
                        truncated = True
            except Exception:
                pass
            finally:
                try:
                    pipe.close()
                except Exception:
                    pass
            text = buf.decode("utf-8", errors="replace")
            if truncated:
                text += f"\n[TRUNCATED: {stream_name} exceeded 10MB limit]"
            out_box.append(text)

        def _write_stdin(pipe, payload: bytes) -> None:
            try:
                pipe.write(payload)
            except (BrokenPipeError, OSError):
                pass
            finally:
                try:
                    pipe.close()
                except Exception:
                    pass

        proc = None
        stdout_box: List[str] = []
        stderr_box: List[str] = []
        t_out: Optional[threading.Thread] = None
        t_err: Optional[threading.Thread] = None
        t_in: Optional[threading.Thread] = None
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=False,
                cwd=execution_dir,
                start_new_session=True,  # Isolate into new process group
            )

            if isinstance(proc, _REAL_POPEN):
                t_out = threading.Thread(target=_drain_stream, args=(proc.stdout, "stdout", stdout_box), daemon=True)
                t_err = threading.Thread(target=_drain_stream, args=(proc.stderr, "stderr", stderr_box), daemon=True)
                t_out.start()
                t_err.start()

                if stdin_data is not None and proc.stdin is not None:
                    t_in = threading.Thread(target=_write_stdin, args=(proc.stdin, stdin_data.encode("utf-8")), daemon=True)
                    t_in.start()

                proc.wait(timeout=timeout)
                if t_in is not None:
                    t_in.join(timeout=1.0)
                t_out.join(timeout=2.0)
                t_err.join(timeout=2.0)

                stdout = stdout_box[0] if stdout_box else ""
                stderr = stderr_box[0] if stderr_box else ""
            else:
                # Compatibility path for unit tests mocking subprocess.Popen.communicate()
                stdout_raw, stderr_raw = proc.communicate(input=stdin_data, timeout=timeout)
                stdout = stdout_raw.decode("utf-8", errors="replace") if isinstance(stdout_raw, bytes) else (stdout_raw or "")
                stderr = stderr_raw.decode("utf-8", errors="replace") if isinstance(stderr_raw, bytes) else (stderr_raw or "")
                if len(stdout) > MAX_STREAM_BYTES:
                    stdout = stdout[:MAX_STREAM_BYTES] + "\n[TRUNCATED: stdout exceeded 10MB limit]"
                if len(stderr) > MAX_STREAM_BYTES:
                    stderr = stderr[:MAX_STREAM_BYTES] + "\n[TRUNCATED: stderr exceeded 10MB limit]"

            err_msg: Optional[str] = None
            if proc.returncode != 0:
                import signal

                sig_details = ""
                if proc.returncode < 0:
                    try:
                        sig_details = f" ({signal.Signals(-proc.returncode).name})"
                    except Exception:
                        sig_details = ""
                elif proc.returncode > 128:
                    signum = proc.returncode - 128
                    try:
                        sig_details = f" ({signal.Signals(signum).name})"
                    except Exception:
                        sig_details = ""

                err_msg = f"Executable exited with non-zero return code {proc.returncode}{sig_details}."
                if stderr and stderr.strip():
                    err_msg += f" Stderr: {stderr.strip()[:1000]}"

            peak_mem = None
            try:
                import platform
                import resource
                rusage = resource.getrusage(resource.RUSAGE_CHILDREN)
                if hasattr(rusage, "ru_maxrss"):
                    # macOS reports ru_maxrss in bytes; Linux reports it in kilobytes.
                    # Note: RUSAGE_CHILDREN is cumulative high-water mark across child processes.
                    peak_mem = int(rusage.ru_maxrss // 1024) if platform.system() == "Darwin" else int(rusage.ru_maxrss)
            except Exception:
                pass

            return SandboxExecutionResult(
                success=(proc.returncode == 0),
                stdout=stdout or "",
                stderr=stderr or "",
                exit_code=proc.returncode,
                timed_out=False,
                error_message=err_msg,
                peak_memory_kb=peak_mem,
            )

        except subprocess.TimeoutExpired:
            if proc:
                kill_process_group(proc)
            e02 = DoctorError(
                ErrorCode.E02,
                f"Candidate binary execution timed out after {timeout} seconds.",
            )
            return SandboxExecutionResult(
                success=False,
                stdout="",
                stderr="",
                exit_code=-1,
                timed_out=True,
                error_message=str(e02),
            )
        except Exception as e:
            if proc:
                kill_process_group(proc)
            return SandboxExecutionResult(
                success=False,
                stdout="",
                stderr="",
                exit_code=-1,
                timed_out=False,
                error_message=f"Execution exception: {str(e)}",
            )
