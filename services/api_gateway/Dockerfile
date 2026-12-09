FROM python:3.14-slim

WORKDIR /app/services/api_gateway

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY packages/observability /app/packages/observability
COPY services/api_gateway/pyproject.toml services/api_gateway/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY services/api_gateway/src ./src

ENV PYTHONPATH=/app/services/api_gateway/src
ENV PATH="/app/services/api_gateway/.venv/bin:$PATH"

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]