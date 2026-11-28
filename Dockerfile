# syntax=docker/dockerfile:1.7
ARG PYTHON_IMAGE=python:3.12-slim
ARG EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

FROM ${PYTHON_IMAGE} AS builder
ARG EMBEDDING_MODEL
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH=/opt/venv/bin:$PATH
RUN python -m venv /opt/venv
WORKDIR /src

# Runtime deps only, pinned; cached until pyproject or constraints change
COPY pyproject.toml constraints.txt ./
RUN --mount=type=cache,target=/root/.cache/pip \
    python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']))" > /tmp/requirements.txt \
 && pip install -c constraints.txt -r /tmp/requirements.txt

# Bake the embedding model into the image (no download on cold start)
RUN python -c "import sys; from fastembed import TextEmbedding; TextEmbedding(sys.argv[1], cache_dir='/opt/models')" "${EMBEDDING_MODEL}"
# HF writes some cache files as 0600; the runtime user must read them all
RUN chmod -R a+rX /opt/models

COPY app ./app
COPY agent ./agent
COPY llm ./llm
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -c constraints.txt . \
 && pip check


FROM ${PYTHON_IMAGE} AS runtime
ARG EMBEDDING_MODEL
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EMBEDDING_MODEL=${EMBEDDING_MODEL} \
    EMBEDDING_CACHE_DIR=/opt/models \
    HF_HUB_OFFLINE=1 \
    CHROMA_PATH=/app/data/chroma

RUN useradd --create-home --uid 10001 app
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /opt/models /opt/models
WORKDIR /app
COPY scripts ./scripts
RUN mkdir -p /app/data/chroma && chown -R app:app /app/data

USER app
EXPOSE 8000
# Single worker: the ingest scheduler runs in-process
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
