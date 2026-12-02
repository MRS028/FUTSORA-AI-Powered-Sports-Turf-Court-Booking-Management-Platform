# FUTSORA API image. Build from the repository root (the knowledge/ folder is needed too):
#   docker build -f Backend/Dockerfile -t futsora-api .
FROM python:3.12-slim

# uv comes from its official image; versions of every package come from uv.lock
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# non-root user, so a bug in the app cannot touch the whole container
RUN groupadd --system app && useradd --system --gid app --create-home app

# layout is /srv/Backend and /srv/knowledge, same as the repository,
# because scripts/ingest.py looks for ../knowledge
WORKDIR /srv/Backend

# dependencies first: this layer is cached until pyproject.toml or uv.lock change
COPY Backend/pyproject.toml Backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY Backend/alembic.ini ./
COPY Backend/alembic ./alembic
COPY Backend/app ./app
COPY Backend/scripts ./scripts
COPY knowledge /srv/knowledge
COPY Backend/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN chmod +x /usr/local/bin/docker-entrypoint.sh && chown -R app:app /srv

ENV PATH="/srv/Backend/.venv/bin:$PATH"
USER app

EXPOSE 8000

# python is already here, so no curl is needed
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/ready', timeout=4).status == 200 else 1)"

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
