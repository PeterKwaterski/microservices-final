# Context service

Stores long-term user facts (embeddings + pgvector) and serves semantic retrieval for the agent orchestrator.

## Local smoke (with stack running)

1. Ensure `OPENAI_API_KEY` is set for context-service and agent-orchestrator.
2. After an email is ingested that mentions a durable preference, check Postgres:

   `docker exec -it infrastructure-context-db-1 psql -U postgres -d context_db -c "SELECT fact_type, entity, summary FROM context_facts WHERE active;"`

3. Trigger a draft on a related thread; orchestrator logs should show context query hits (or inspect draft tone).

## Internal API

`POST /internal/context/query` with `X-User-Id` and body `{ "user_id", "query_text", "limit" }`.