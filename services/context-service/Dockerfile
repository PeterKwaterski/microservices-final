FROM python:3.14-slim

WORKDIR /app/services/context-service

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY packages/observability /app/packages/observability
COPY services/context-service/pyproject.toml services/context-service/uv.lock* ./
RUN uv sync --frozen --no-dev --no-install-project 2>/dev/null || uv sync --no-dev --no-install-project

COPY services/context-service/src ./src

ENV PYTHONPATH=/app/services/context-service/src
ENV PATH="/app/services/context-service/.venv/bin:$PATH"

EXPOSE 8003

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003"]