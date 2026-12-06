FROM python:3.11-slim

LABEL org.opencontainers.image.source="https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor"
LABEL org.opencontainers.image.description="AI-guided compiler optimization and LLVM phase-ordering doctor for C/C++ workloads"
LABEL org.opencontainers.image.licenses="Apache-2.0"

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    clang \
    llvm \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && if ! command -v opt >/dev/null 2>&1; then \
        for ver in 19 18 17 16 15 14; do \
            if [ -x "/usr/bin/opt-$ver" ]; then ln -sf "/usr/bin/opt-$ver" /usr/local/bin/opt; break; fi; \
        done; \
    fi

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN pip install --no-cache-dir .

WORKDIR /work
ENTRYPOINT ["autotune"]
CMD ["--help"]
