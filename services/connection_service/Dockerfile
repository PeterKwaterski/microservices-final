FROM python:3.14-slim

WORKDIR /app/services/connection_service

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY packages/observability /app/packages/observability
COPY services/connection_service/pyproject.toml services/connection_service/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project 2>/dev/null || uv sync --no-dev --no-install-project

COPY services/connection_service/src ./src

ENV PYTHONPATH=/app/services/connection_service/src
ENV PATH="/app/services/connection_service/.venv/bin:$PATH"

EXPOSE 8004
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8004"]