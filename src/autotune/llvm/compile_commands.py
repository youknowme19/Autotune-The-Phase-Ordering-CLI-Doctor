"""
Utilities for extracting compiler flags from a Clang JSON compilation database (compile_commands.json).
"""

import json
import os
import shlex
from typing import List, Optional


_TWO_TOKEN_KEEP_FLAGS = {"-I", "-isystem", "-iquote", "-idirafter", "-D", "-U", "-include", "-L", "-l", "-F", "-framework"}
_TWO_TOKEN_SKIP_FLAGS = {"-o", "-MF", "-MT", "-MQ", "-MJ", "-x"}
_PATH_PREFIX_FLAGS = ("-I", "-isystem", "-iquote", "-idirafter", "-L", "-F")


def _resolve_include_path(path_val: str, base_dir: str) -> str:
    if not path_val or os.path.isabs(path_val):
        return path_val
    return os.path.normpath(os.path.join(base_dir, path_val))


def extract_flags_from_compile_commands(
    compile_commands_path: str,
    source_path: str,
) -> List[str]:
    """Extract relevant compiler/linker flags for `source_path` from `compile_commands.json`.

    Relative include/library paths are resolved against the database entry's `directory`
    so Autotune can invoke Clang from any working directory.
    """
    if not os.path.exists(compile_commands_path):
        raise FileNotFoundError(f"Compilation database not found: {compile_commands_path}")

    with open(compile_commands_path, "r", encoding="utf-8") as f:
        entries = json.load(f)

    if not isinstance(entries, list):
        raise ValueError("compile_commands.json must contain a JSON array of compilation entries.")

    target_real = os.path.realpath(source_path)
    target_base = os.path.basename(target_real)

    matched_entry: Optional[dict] = None
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        entry_file = entry.get("file", "")
        entry_dir = entry.get("directory", os.path.dirname(os.path.abspath(compile_commands_path)))
        resolved_entry_file = entry_file if os.path.isabs(entry_file) else os.path.join(entry_dir, entry_file)
        if os.path.realpath(resolved_entry_file) == target_real:
            matched_entry = entry
            break

    if matched_entry is None:
        # Fallback to basename match if paths differ (e.g. symlinked or containerized builds)
        for entry in entries:
            if isinstance(entry, dict) and os.path.basename(entry.get("file", "")) == target_base:
                matched_entry = entry
                break

    if matched_entry is None:
        return []

    entry_dir = matched_entry.get("directory", os.path.dirname(os.path.abspath(compile_commands_path)))
    if "arguments" in matched_entry and isinstance(matched_entry["arguments"], list):
        tokens = [str(t) for t in matched_entry["arguments"]]
    elif "command" in matched_entry and isinstance(matched_entry["command"], str):
        tokens = shlex.split(matched_entry["command"])
    else:
        return []

    # Skip compiler executable at index 0
    args = tokens[1:] if tokens else []
    extracted: List[str] = []
    entry_file_real = os.path.realpath(
        matched_entry["file"]
        if os.path.isabs(matched_entry.get("file", ""))
        else os.path.join(entry_dir, matched_entry.get("file", ""))
    )

    i = 0
    while i < len(args):
        tok = args[i]

        if tok in _TWO_TOKEN_SKIP_FLAGS:
            i += 2
            continue

        if tok in _TWO_TOKEN_KEEP_FLAGS and i + 1 < len(args):
            val = args[i + 1]
            if tok in ("-I", "-isystem", "-iquote", "-idirafter", "-L", "-F"):
                val = _resolve_include_path(val, entry_dir)
            extracted.extend([tok, val])
            i += 2
            continue

        # Skip compilation mode / optimization level / dependency flags / source file itself
        if tok in ("-c", "-S", "-E", "-MD", "-MMD", "-MP"):
            i += 1
            continue
        if tok.startswith(("-O0", "-O1", "-O2", "-O3", "-Os", "-Oz", "-Ofast", "-Og")):
            i += 1
            continue
        if tok == matched_entry.get("file") or os.path.realpath(
            tok if os.path.isabs(tok) else os.path.join(entry_dir, tok)
        ) == entry_file_real:
            i += 1
            continue

        matched_prefix = next((p for p in _PATH_PREFIX_FLAGS if tok.startswith(p) and len(tok) > len(p)), None)
        if matched_prefix:
            raw_path = tok[len(matched_prefix):]
            extracted.append(f"{matched_prefix}{_resolve_include_path(raw_path, entry_dir)}")
            i += 1
            continue

        if tok.startswith(("-D", "-U", "-std=", "-f", "-m", "-W", "-l", "-L", "-pthread", "-stdlib=")):
            extracted.append(tok)

        i += 1

    return extracted
