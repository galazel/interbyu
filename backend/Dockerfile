# Interbyu API.
#
# Two stages so the compiler toolchain needed to build wheels does not ship to
# production. The runtime image carries only the installed packages.

FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /build

COPY requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --upgrade pip \
 && /opt/venv/bin/pip install -r requirements.txt


FROM python:3.12-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    # Whisper and sentence-transformers download models on first use. Pointing
    # the cache at a volume keeps a restart from re-downloading gigabytes.
    HF_HOME=/models

# ffmpeg decodes the browser's webm/opus recordings for Whisper. Without it,
# every voice answer fails at transcription while typed answers still work.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg curl \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
COPY . .

# Never run as root: a container escape should not land on a privileged user.
RUN useradd --create-home --uid 10001 interbyu \
 && mkdir -p /models \
 && chown -R interbyu:interbyu /app /models
USER interbyu

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/healthz || exit 1

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port 8000"]
