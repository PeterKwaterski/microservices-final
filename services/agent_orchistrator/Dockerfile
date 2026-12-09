FROM python:3.14-slim

WORKDIR /app/services/agent_orchistrator

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY packages/observability /app/packages/observability
COPY services/agent_orchistrator/pyproject.toml services/agent_orchistrator/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY services/agent_orchistrator/src ./src

ENV PYTHONPATH=/app/services/agent_orchistrator/src
ENV PATH="/app/services/agent_orchistrator/.venv/bin:$PATH"

EXPOSE 8002
CMD ["python", "-m", "worker.main"]