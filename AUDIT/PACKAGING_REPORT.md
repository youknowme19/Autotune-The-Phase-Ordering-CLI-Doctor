# Packaging & Distribution Report

- **Package Name**: `autotune-doctor`
- **Version**: `0.5.1` (synchronized across `pyproject.toml`, `src/autotune/__init__.py`, and `CITATION.cff`)
- **Build Backend**: `flit_core >=3.8.0,<5`
- **Runtime Dependencies**: `typer>=0.9.0`, `rich>=13.0.0`, `pydantic>=2.0.0`, `python-dotenv>=1.0.0`, `keyring>=24.0.0` (lean, zero LLM SDK bloat)
- **Entry Point**: `autotune = "autotune.cli:app"`
- **Distribution Channels**:
  - PyPI (`publish.yml`, `PYPI_API_TOKEN` secret configured)
  - Docker / GHCR (`Dockerfile`, `docker.yml`, `ghcr.io/youknowme19/autotune`)
  - Homebrew formula (`packaging/homebrew/autotune.rb`, updated to `v0.5.0` SHA256; update SHA256 to `v0.5.1` after release settles)
  - GitHub Action (`action.yml`)
- **Local Environment Note**: The developer `.venv` contained stale `autotune==0.1.0` and `autotune-doctor==0.2.1` metadata alongside editable `0.5.1` source; clean virtualenv installation is recommended before local release verification.
