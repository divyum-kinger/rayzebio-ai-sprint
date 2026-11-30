# syntax=docker/dockerfile:1
#
# Compound Registrar service image.
#
# Build from the REPOSITORY ROOT (the image also needs contracts/fixtures):
#   docker build -f services/compound-registrar/Dockerfile -t compound-registrar .
# or, from services/compound-registrar/:
#   docker compose up --build
#
# The JWT secret is never baked into the image; it is passed at runtime
# (REGISTRAR_JWT_SECRET). Without it the service refuses to start.

FROM python:3.11.9-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# 1. Dependencies first: Docker caches this layer until requirements.txt changes,
#    so code-only rebuilds take seconds instead of minutes.
COPY services/compound-registrar/requirements.txt .
RUN pip install -r requirements.txt

# 2. Application code and the contract fixtures used by the mock chemistry engine.
COPY services/compound-registrar/app ./app
COPY services/compound-registrar/scripts ./scripts
COPY contracts/fixtures/compound-registrar ./contracts/fixtures/compound-registrar

# 3. Run as an unprivileged user; the SQLite database lives in a volume at /data.
RUN useradd --create-home --uid 10001 registrar \
    && mkdir /data \
    && chown registrar /data
USER registrar

ENV REGISTRAR_DATABASE_URL=sqlite:////data/registrar.db
# The image runs the RDKit engine and index. Set REGISTRAR_CHEMISTRY_ENGINE=mock to run the fixture-only mock instead.
ENV REGISTRAR_CHEMISTRY_ENGINE=rdkit
VOLUME ["/data"]
EXPOSE 8000

# Docker marks the container unhealthy if /health stops answering.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import sys, urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/api/v1/ai/compound-registrar/health', timeout=4); sys.exit(0 if r.status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
