"""
Sandbox isolation metadata and platform security context.
"""

import platform
from pydantic import BaseModel


class SandboxCapabilities(BaseModel):
    os_name: str
    has_cgroups: bool = False
    has_namespaces: bool = False
    has_process_group_isolation: bool = True
    has_timeout_enforcement: bool = True
    isolation_level: str = "Standard Process Group Isolation"


def get_sandbox_capabilities() -> SandboxCapabilities:
    """Report actual isolation capabilities provided by SandboxExecutor.

    NOTE: SandboxExecutor uses subprocess.Popen(start_new_session=True) with
    process-group signal timeouts and stdout/stderr size caps. It does NOT
    enforce OS-level cgroups, namespaces, seccomp, or filesystem sandboxing.
    """
    os_name = platform.system()
    return SandboxCapabilities(
        os_name=os_name,
        has_cgroups=False,
        has_namespaces=False,
        has_process_group_isolation=True,
        has_timeout_enforcement=True,
        isolation_level=f"{os_name} Process Group & Signal Timeout Isolation (not a security boundary)",
    )
