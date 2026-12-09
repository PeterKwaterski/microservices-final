FROM python:3.14-slim

WORKDIR /app/services/email_service

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY packages/observability /app/packages/observability
COPY services/email_service/pyproject.toml services/email_service/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY services/email_service/src ./src

ENV PYTHONPATH=/app/services/email_service/src
ENV PATH="/app/services/email_service/.venv/bin:$PATH"

EXPOSE 8000 8001