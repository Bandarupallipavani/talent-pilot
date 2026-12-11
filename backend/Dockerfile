# TalentPilot API + worker image (the same image runs both; compose picks the command).
FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STORAGE_DIR=/data/storage \
    EMBEDDING_CACHE_DIR=/opt/fastembed

WORKDIR /app

# lxml / reportlab ship manylinux wheels; only libmagic-free runtime libs are needed.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

# Bake the local embedding model into the image so containers start without network access.
# Set --build-arg EMBEDDING_MODEL= to skip (semantic scoring is then disabled; rule-based scoring still works).
ARG EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
ENV EMBEDDING_MODEL=${EMBEDDING_MODEL}
RUN if [ -n "$EMBEDDING_MODEL" ]; then \
      python -c "import os; from fastembed import TextEmbedding; TextEmbedding(os.environ['EMBEDDING_MODEL'], cache_dir=os.environ['EMBEDDING_CACHE_DIR'])"; \
    fi

COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app

RUN useradd --system --uid 10001 --home /app talentpilot \
 && mkdir -p /data/storage /opt/fastembed \
 && chown -R talentpilot /data /opt/fastembed
USER talentpilot

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
