# Personal Assistant at home. Heroku doesn't use this file.
# One image for both the website and the worker, see compose.yml.

# ---- 1. Install the Python packages ----
FROM python:3.13-slim-trixie AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
# Use the Python of this image, and copy packages instead of linking to the cache.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-default-groups

# ---- 2. The image that runs ----
FROM python:3.13-slim-trixie

ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN useradd --system --uid 10001 --no-create-home app

WORKDIR /app
COPY --from=builder /app/.venv .venv
COPY . .

# Collect the static files now, so a container starts faster. The two values are
# only for this command: no database is used, and nothing is signed with the key.
RUN ENVIRONMENT=production SECRET_KEY=build DATABASE_URL=postgres://a:b@c:5432/d \
    python manage.py collectstatic --noinput

# The program can't change its own files.
USER app

EXPOSE 8000
CMD ["docker/start-web.sh"]
