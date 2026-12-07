# Local full stack (Docker)

## Quick start

1. Copy [`infrastructure/.env.example`](.env.example) to the **repository root** as `.env` and fill in secrets (see list below).
2. From PowerShell: `.\infrastructure\scripts\start-stack.ps1`  
   Or Bash: `bash infrastructure/scripts/start-stack.sh`
3. Open **http://localhost:3000** (UI proxies `/api` to the gateway).

Set `TOKEN_ENCRYPTION_KEY` (Fernet) and `CRON_SECRET` in root `.env` for orchestrator MCP secrets and scheduled workflows.

## Smoke checklist

1. Sign in via Auth0 on the UI.
2. **Settings → Connect account** — complete Google or Microsoft OAuth (gateway on **http://localhost:8080**).
3. Wait for backfill/sync; open **Review** — messages moved by the agent should appear (folder filter uses provider **Review** label/folder).
4. Open a thread in Review — an **AI draft** should auto-load in the composer (no need to click Generate if the pipeline already stored one).
5. Edit and **Send**; with multiple mailboxes, pick **Send from** in the composer.
6. Use the top-bar mailbox filter to narrow the list.
7. Open **Briefing** — refresh or wait for cron (`POST /cron/workflows/run` with `Authorization: Bearer $CRON_SECRET` on gateway :8080).
8. Open **Workflows** — toggle system classify workflow; add a skill or MCP connection.
9. Open **Memory** — review facts; try a natural-language memory command.

## Cron (scheduled workflows)

```bash
curl -X POST "http://localhost:8080/cron/workflows/run" -H "Authorization: Bearer dev-cron-secret"
```

## Service ports

| Service | Host port |
|---------|-----------|
| Frontend | 3000 |
| API gateway | 8080 |
| Email API | 8000 |
| Email sync (webhooks) | 8001 |
| Agent orchestrator | 8002 |
| Context service | 8003 |
| Postgres (orchestrator) | 5435 |
| Postgres (context) | 5434 |
| Redpanda Kafka | 9092 |
| Postgres (email) | 5433 |

## Compose layout

- [`docker-compose.dev.yml`](docker-compose.dev.yml) — includes email, gateway, frontend, and wiring.
- [`docker-compose.email.yml`](docker-compose.email.yml) — email-api, email-sync, agent, Kafka, DB.
- [`docker-compose.gateway.yml`](docker-compose.gateway.yml) — api-gateway.
- [`docker-compose.frontend.yml`](docker-compose.frontend.yml) — Bun UI + `/api` proxy.

Stop: `docker compose -f docker-compose.dev.yml down` (from `infrastructure/`).