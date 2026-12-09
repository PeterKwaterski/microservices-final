FROM python:3.14-slim

WORKDIR /app/services/teams_service

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY packages/observability /app/packages/observability
COPY services/teams_service/pyproject.toml services/teams_service/uv.lock* ./
RUN uv sync --frozen --no-dev --no-install-project 2>/dev/null || uv sync --no-dev --no-install-project

COPY services/teams_service/src ./src

ENV PYTHONPATH=/app/services/teams_service/src
ENV PATH="/app/services/teams_service/.venv/bin:$PATH"

EXPOSE 8005 8006