# syntax=docker/dockerfile:1

FROM node:24-alpine AS frontend

WORKDIR /web

COPY web/package.json web/package-lock.json ./

RUN npm ci

COPY web/ ./

RUN npm run build


FROM python:3.14-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

COPY pyproject.toml uv.lock README.md LICENSE ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY alembic ./alembic
COPY alembic.ini ./
COPY deploy ./deploy

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev


FROM python:3.14-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 1000 sylvie \
    && useradd --system --uid 1000 --gid sylvie --create-home sylvie

WORKDIR /app

RUN chown sylvie:sylvie /app

COPY --from=builder --chown=sylvie:sylvie /app /app
COPY --from=frontend --chown=sylvie:sylvie /web/dist /app/web/dist

USER sylvie

EXPOSE 8000

CMD ["sylvie-api"]
