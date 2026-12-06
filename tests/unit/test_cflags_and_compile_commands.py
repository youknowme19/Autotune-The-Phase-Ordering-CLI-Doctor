"""Unit and integration tests for --cflags, C++ linking, and compile_commands.json extraction."""

import json
import os
import pytest

from autotune.llvm.compile_commands import extract_flags_from_compile_commands
from autotune.llvm.compiler import CompilerDriver
from autotune.llvm.passes import PassSequence


def test_split_compile_and_link_flags():
    flags = [
        "-I", "include",
        "-isystem/opt/inc",
        "-DFOO=1",
        "-std=c++20",
        "-march=native",
        "-lm",
        "-L", "/usr/local/lib",
        "-Wl,-rpath,/opt/lib",
        "-pthread",
    ]
    c_flags, l_flags = CompilerDriver.split_compile_and_link_flags(flags)
    assert c_flags == ["-I", "include", "-isystem/opt/inc", "-DFOO=1", "-std=c++20", "-march=native", "-pthread"]
    assert l_flags == ["-march=native", "-lm", "-L", "/usr/local/lib", "-Wl,-rpath,/opt/lib", "-pthread"]


def test_extract_flags_from_compile_commands_arguments_and_command(tmp_path):
    proj_dir = tmp_path / "proj"
    inc_dir = proj_dir / "include"
    src_dir = proj_dir / "src"
    inc_dir.mkdir(parents=True)
    src_dir.mkdir(parents=True)
    kernel = src_dir / "kernel.cpp"
    kernel.write_text("int main() { return 0; }\n", encoding="utf-8")

    db_path = proj_dir / "compile_commands.json"
    db = [
        {
            "directory": str(proj_dir),
            "arguments": [
                "/usr/bin/clang++",
                "-I", "include",
                "-DFACTOR=3",
                "-O3",
                "-std=c++17",
                "-c",
                "src/kernel.cpp",
                "-o",
                "build/kernel.o",
            ],
            "file": "src/kernel.cpp",
        }
    ]
    db_path.write_text(json.dumps(db), encoding="utf-8")

    flags = extract_flags_from_compile_commands(str(db_path), str(kernel))
    assert flags == ["-I", str(inc_dir), "-DFACTOR=3", "-std=c++17"]

    # Also test string "command" format with -Irelative
    db[0].pop("arguments")
    db[0]["command"] = "clang++ -Iinclude -DMODE=2 -O2 -pthread -lm -c src/kernel.cpp -o kernel.o"
    db_path.write_text(json.dumps(db), encoding="utf-8")

    flags_cmd = extract_flags_from_compile_commands(str(db_path), str(kernel))
    assert flags_cmd == [f"-I{inc_dir}", "-DMODE=2", "-pthread", "-lm"]


def test_cpp_stdlib_linking_and_cflags_pipeline(tmp_path):
    driver = CompilerDriver(extra_flags=[f"-I{tmp_path}", "-DMULT=3"])
    if not os.path.exists(driver.clang_path) and driver.clang_path == "clang":
        # Check if clang is actually runnable
        pass

    header = tmp_path / "custom_math.hpp"
    header.write_text("#pragma once\ninline int scale(int x) { return x * MULT; }\n", encoding="utf-8")

    cpp_src = tmp_path / "kernel.cpp"
    cpp_src.write_text(
        '#include <vector>\n'
        '#include <numeric>\n'
        '#include "custom_math.hpp"\n'
        'int main() {\n'
        '    std::vector<int> v{1, 2, 3, 4};\n'
        '    int s = std::accumulate(v.begin(), v.end(), 0);\n'
        '    return scale(s) == 30 ? 0 : 1;\n'
        '}\n',
        encoding="utf-8",
    )

    out_bin = tmp_path / "cand.bin"
    res = driver.compile_candidate(
        str(cpp_src),
        PassSequence(passes=["mem2reg", "instcombine", "simplifycfg"]),
        str(out_bin),
    )
    assert res.success, f"C++ pipeline compilation failed: {res.error_message}"
    assert out_bin.exists()
