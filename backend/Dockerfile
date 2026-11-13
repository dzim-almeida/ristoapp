FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml uv.lock ./

# Dependencies live outside /app, so the development volume mounts do not hide them
ENV UV_PROJECT_ENVIRONMENT=/opt/venv
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# UV_NO_SYNC: "uv run" uses the environment built above as is; otherwise it tries to
# install the dev dependencies into /opt/venv, which the non-root user cannot write
ENV PATH="/opt/venv/bin:$PATH" \
    UV_NO_SYNC=1

# Application code. In development, docker-compose mounts these folders from the host
# over the copies (hot reload) and replaces the command with "fastapi dev".
COPY alembic.ini ./
COPY alembic ./alembic
COPY scripts ./scripts
COPY src ./src

# Never run as root; logs/ is where src/core/logging.py writes its files
RUN useradd --create-home --uid 1000 app \
    && mkdir -p logs \
    && chown app:app logs
USER app

EXPOSE 8000

# Production (Render): apply pending migrations, then serve on the port Render provides.
# exec: the server receives the stop signals directly (graceful shutdown on redeploy).
# Proxy headers: request.client.host is the client's IP from X-Forwarded-For (pairing limit
# per IP, CORE-02). Trusting '*' is safe because Render only reaches the service through its proxy.
CMD ["sh", "-c", "alembic upgrade head && exec fastapi run src/main.py --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
