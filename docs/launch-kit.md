# Autotune Launch & Growth Kit

Everything below is ready to copy-paste when publishing and promoting **Autotune (`autotune-doctor`)**.

---

## 1. GitHub Repository 5-Minute Checklist

1. **Add GitHub Topics** (Repo → ⚙️ Gear next to About):
   `llvm`, `compiler-optimization`, `cpp`, `c`, `autotuning`, `phase-ordering`, `genetic-algorithm`, `cli`, `performance`, `benchmarking`
2. **Set Repository Website**: Link to `https://pypi.org/project/autotune-doctor/` (once published) or the README.
3. **Upload Social Preview Image** (Settings → Social preview): Export `docs/images/cover.svg` as a `1280×640` PNG so links shared on Hacker News, X, Reddit, and Discord show a crisp preview card.
4. **Enable PyPI Trusted Publishing** (PyPI → Publishing → Add GitHub Publisher):
   - Owner: `youknowme19`
   - Repository: `Autotune-The-Phase-Ordering-CLI-Doctor`
   - Workflow: `.github/workflows/publish.yml`
   - Then push a tag (`git tag v0.5.1 && git push origin v0.5.1`) to auto-publish to PyPI and `ghcr.io/youknowme19/autotune`.
5. **Publish `action.yml` to GitHub Marketplace**: On the GitHub Release page, check *"Publish this Action to the GitHub Marketplace"* under category **Continuous Integration**.

---

## 2. Hacker News (`Show HN`)

**Best time to post:** Tuesday–Thursday, 8:30–10:00 AM US Eastern.

**Title:**
> Show HN: Autotune – Genetic LLVM phase-ordering CLI that beats clang -O3 with Welch's t-test proof

**First Comment (post immediately after submitting):**
> Hey HN! I built Autotune (`autotune-doctor`), an open-source CLI tool that searches for workload-specific LLVM New Pass Manager (`opt -passes=...`) sequences instead of relying on fixed `-O2`/`-O3` pipelines.
>
> **Why?** Compiler passes are non-commutative (the Phase-Ordering Problem). On strided memory kernels like `matrix_transpose`, evolving a custom NPM pipeline (`Stride Restructuring + MemorySSA LICM`) beat `clang -O3` by **1.34× (38.48 ms → 28.64 ms, +30.2%)** on Apple Silicon, confirmed over N=10 fresh runs with Welch's t-test (`p < 0.0001`, CV < 5%).
>
> **How it works:**
> - Extracts AST loop/memory/branch features from C/C++ (works with `--cflags` and `--compile-commands build/compile_commands.json`)
> - Runs a genetic algorithm over valid LLVM 14–22 NPM passes (offline heuristics by default, optional OpenAI/Anthropic/Gemini seeding via OS keyring)
> - Gates every candidate through bitwise/numeric correctness checks before benchmarking
> - Re-benchmarks winners in a fresh multi-sample confirmation phase and assigns an Evidence Grade (A–F)
> - Exports CMake, Makefile, `.ll`, `.s`, and standalone HTML reports, plus `autotune guard` for CI regression gates.
>
> Repo: https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor
> Try it locally: `pipx install autotune-doctor && autotune doctor examples/conv2d/kernel.c --preset quick`
> Or via Docker: `docker run --rm -v "$PWD:/work" ghcr.io/youknowme19/autotune doctor /work/kernel.c`
>
> Would love feedback from compiler engineers and C/C++ devs—especially on real-world kernels where `-O3` leaves performance on the table!

---

## 3. Reddit (`r/cpp`, `r/Compilers`, `r/C_Programming`)

**Title:**
> I built an open-source CLI doctor that evolves custom LLVM New Pass Manager pipelines to beat `-O3` (with bitwise verification + Welch's t-test proof)

**Body:**
> Standard `-O2`/`-O3` pipelines are general-purpose compromises. Because LLVM passes are order-dependent, a different pass ordering can unlock vectorization or LICM that `-O3` misses.
>
> I built **Autotune** (`autotune-doctor`, Apache-2.0) to automate this for real C/C++ files:
>
> - **Supports LLVM 14–22 New Pass Manager** (`opt -passes="..."`)
> - **Real project flags**: `--cflags "-I./include -lm -march=native"` or `--compile-commands build/compile_commands.json`
> - **Strict correctness gates**: Exit-code, stdout/stderr, and numeric tolerance validators reject miscompiled candidates immediately
> - **Statistical rigor**: Fresh multi-sample confirmation with Welch's t-test, Mann-Whitney U, Cohen's *d*, and CV% noise gates
> - **CI & Build Export**: Exports CMake/Makefile/Shell scripts, standalone HTML reports, and a GitHub Action (`autotune guard`)
>
> **Example result (`matrix_transpose` vs `-O3`):** 38.48 ms → **28.64 ms (1.34× speedup, Grade A, p < 0.0001)**.
>
> GitHub: https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor

---

## 4. X / Twitter & LinkedIn Post

**X / Twitter:**
> Standard `clang -O3` is a one-size-fits-all compromise.
>
> I built **Autotune** — an open-source CLI that evolves workload-specific LLVM pass pipelines, verifies bitwise correctness, and proves speedups with Welch's t-test (Grade A, `p < 0.0001`).
>
> ✅ Works on C/C++ with `--compile-commands` & `--cflags`
> ✅ Beats `-O3` by +30% on strided kernels
> ✅ Exports CMake, `.ll`, `.s`, & HTML reports
>
> Try it: `pipx install autotune-doctor`
> Star / Fork: https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor
> #LLVM #Cpp #Compilers #OpenSource #Performance

---

## 5. High-Leverage Growth Play: Real-World Case Studies

To earn organic stars and credibility fast, run `autotune doctor` on 2–3 well-known open-source C/C++ hot kernels (e.g., `stb_image`, `zlib`, `llama.cpp` quantize/matmul kernels, or `sqlite` inner loops), publish the reproducible `.json` + HTML report, and share the exact pass pipeline findings!
