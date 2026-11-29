# syntax=docker/dockerfile:1
#
# OneRayze assistant image.
#
# Build from the REPOSITORY ROOT (the image also needs the corpus in data/onerayze/corpus):
#   docker build -f services/onerayze-assistant/Dockerfile -t onerayze-assistant .
# or, from services/onerayze-assistant/:
#   docker compose up --build
#
# The JWT secret is never baked into the image; it is passed at runtime
# (ONERAYZE_JWT_SECRET). Without it the service refuses to start.
#
# By default the image holds the light BM25 baseline search (no LLM, mode BASELINE).
# For the hybrid search + LLM answer, build with --build-arg WITH_SEARCH=1 (adds
# sentence-transformers and torch, which are large) and pass OPENROUTER_API_KEY and
# OPENROUTER_MODEL at runtime. If the LLM search fails, /ask falls back to the baseline.

FROM python:3.11.9-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# The search code (app/retrieval/retriever.py) finds the corpus relative to its own file:
# repository root = 4 folders above it. So the image keeps the repository layout:
#   /repo/services/onerayze-assistant/app/...   and   /repo/data/onerayze/corpus/...
WORKDIR /repo/services/onerayze-assistant

# 1. Dependencies first: Docker caches this layer until the requirements change,
#    so code-only rebuilds take seconds instead of minutes.
COPY services/onerayze-assistant/requirements.txt services/onerayze-assistant/requirements-search.txt ./
RUN pip install -r requirements.txt
ARG WITH_SEARCH=0
RUN if [ "$WITH_SEARCH" = "1" ]; then pip install -r requirements-search.txt; fi

# 2. Application code and the corpus.
COPY services/onerayze-assistant/app ./app
COPY services/onerayze-assistant/scripts ./scripts
COPY data/onerayze/corpus /repo/data/onerayze/corpus

# 3. Run as an unprivileged user; the append-only audit file lives in a volume at /data.
RUN useradd --create-home --uid 10002 onerayze \
    && mkdir /data \
    && chown onerayze /data
USER onerayze

ENV ONERAYZE_AUDIT_LOG_PATH=/data/audit.log
VOLUME ["/data"]
EXPOSE 8000

# Docker marks the container unhealthy if /health stops answering.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import sys, urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/api/v1/ai/onerayze-assistant/health', timeout=4); sys.exit(0 if r.status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
