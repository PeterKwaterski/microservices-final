# Workplace Assistant

A workplace assistant built as microservices. It pulls
messages from Gmail, Outlook, Microsoft Teams and GitHub, uses an LLM agent to classify them,
draft replies, open GitHub issues when someone asks for one, and write a daily briefing. It keeps
long-term memory about the people and projects you work with, and runs workflows you write in
plain English whenever new mail, Teams messages or GitHub issues arrive.

**Live deployment:** https://168.144.14.70.nip.io (log in with Auth0) ·
API health: https://168.144.14.70.nip.io/api/emails/health

**Note:** Sign-ups are disabled currently in Auth0 because it is for testing/demo purposes only, not to be a live service application. Also, it has not been verified by Google or Microsoft so accounts would not be able to be connected at this time my external uses anyways.

| | |
|---|---|
| Frontend | React + Bun SPA, Auth0 login |
| Services | 9 FastAPI services (Python 3.14) in 6 domains, one Postgres database per domain |
| Messaging | Kafka API (Redpanda), transactional outbox pattern |
| AI | OpenAI `gpt-4.1-mini` (classification, drafting, briefings, workflow compilation), `text-embedding-3-small` + pgvector for memory |
| Agent | tool registry + MCP client (GitHub / Slack / custom SSE servers) |
| Observability | Prometheus, Grafana, Jaeger, OpenTelemetry Collector |
| Deployment | Docker Compose (local), Kubernetes on DigitalOcean (cloud) |

## What it does

| Feature | Summary |
|---|---|
| Unified inbox | Mail from every connected Gmail or Outlook account; the agent sorts new mail into Review, Needs attention and Junk |
| Reply assistant | Drafts a reply from the thread and memory; you edit and send |
| GitHub issues | When an email or Teams message asks for an issue, opens it in the repo the conversation is about (only repos you selected), once per message |
| Memory and briefing | Durable facts about people and projects, used in later prompts and editable in plain English; a daily briefing across mail, Teams and GitHub |
| Workflows and MCP | Built-in workflows plus your own, written in plain English and compiled to tool steps; MCP servers add tools |
| Delete and Empty Junk | Moves mail to the provider's Trash / Deleted Items; only a signed-in user can delete, never the agent |
| Admin | Per-endpoint usage statistics for every service, and "Reset my data" for demo resets |

---

## Architecture

```
              Auth0 (JWT)
                  │
 Browser ──► frontend (Bun) ──/api──► api-gateway ──REST──► email-api ─────┐
                                      │  (auth, admin stats)  connection-service
                                      │                       teams-api, github-service
                                      │                       agent-orchestrator ──► OpenAI
                                      ▼                              │      └──► MCP servers
                                 Prometheus ◄── /metrics (every service)
                                                                     │
  Gmail / Graph / GitHub webhooks ──► email-sync, teams-sync, github-service
                                                                     │
                     ┌──────────────── Kafka (Redpanda) ─────────────┘
                     │  mail.message.ingested   teams.message.ingested
                     │  github.issue.ingested   mailbox.connection.changed
                     │  mail.draft.send         context.facts.proposed
                     ▼
           agent-orchestrator (classify → draft → move)   context-service (memory, pgvector)
```

| Service | Port | Responsibility | Database |
|---|---|---|---|
| `frontend` | 3000 | SPA; proxies `/api/*` to the gateway | – |
| `api-gateway` | 8080 | Single public API; Auth0 JWT validation; admin usage statistics; OAuth start/callback | – |
| `email-api` | 8000 | Mail read API, drafts, send queue (outbox) | `email-db` |
| `email-sync` | 8001 | Gmail Pub/Sub + Microsoft Graph webhooks, backfill, send consumer | `email-db` |
| `connection-service` | 8004 | OAuth token vault for Google / Microsoft / GitHub (encrypted) | `connections-db` |
| `agent-orchestrator` | 8002 | LLM agent: classify, draft replies, briefings, workflows, MCP tools | `orchestrator-db` |
| `context-service` | 8003 | Long-term memory (facts + embeddings) | `context-db` (pgvector) |
| `teams-api` / `teams-sync` | 8005 / 8006 | Teams chats via Microsoft Graph | `teams-db` |
| `github-service` | 8007 | GitHub issues, webhooks, repo grants | `github-db` |

Kafka topics (producer → consumer):

| Topic | Producer | Consumer |
|---|---|---|
| `mailbox.connection.changed` | connection-service | email-sync, teams-sync |
| `mail.message.ingested` | email outbox relay | agent-orchestrator |
| `mail.draft.send` (+ `.dlq`) | email outbox relay | email-sync |
| `teams.message.ingested` | teams outbox relay | agent-orchestrator |
| `github.issue.ingested` | github-service | agent-orchestrator |
| `context.facts.proposed` | agent-orchestrator | context-service |

---

## Running locally

Prerequisites: Docker (with Compose v2), an Auth0 tenant (SPA + API), an OpenAI API key,
and OAuth apps for the providers you want to connect (Google required for mail; Microsoft
and GitHub optional).

```bash
cp infrastructure/.env.example .env      # fill in Auth0, OpenAI and OAuth values
./scripts/deploy-full-stack.sh           # builds and starts ~20 containers
```

| URL | What |
|---|---|
| http://localhost:3000 | App |
| http://localhost:8080/docs | Gateway OpenAPI (Swagger UI) |
| http://localhost:3001 | Grafana |
| http://localhost:16686 | Jaeger |
| http://localhost:9090 | Prometheus |

OAuth redirect URIs to register for local use:
`http://localhost:8080/accounts/{google|microsoft|github}/callback`.

Stop with `./scripts/deploy-full-stack.sh --down`.

## Deploying to the cloud (Kubernetes)

Live at https://168.144.14.70.nip.io (the frontend at `/`, the gateway at `/api`,
provider webhooks at `/webhooks/*`).

The stack runs on DigitalOcean Kubernetes (DOKS): an autoscaling node pool of
`s-2vcpu-4gb` nodes (2–3), ingress-nginx with a Let's Encrypt certificate, block-storage
volumes for the databases, and HorizontalPodAutoscalers on the gateway, email API and
connection service. Manifests are plain Kustomize (`deploy/k8s/base`) with a small
DigitalOcean overlay, so another provider only needs a new overlay.

```bash
LETSENCRYPT_EMAIL=<you> scripts/k8s/create-doks-cluster.sh       # cluster + ingress + metrics-server + TLS
cp deploy/k8s/base/secret.example.env deploy/k8s/base/secrets.env  # fill in
GHCR_OWNER=<github-user> scripts/k8s/build-and-push.sh           # images -> ghcr.io
GHCR_OWNER=<github-user> scripts/k8s/deploy.sh                   # kubectl apply -k + wait
```

Full instructions, costs and OAuth redirect changes: [`deploy/k8s/README.md`](deploy/k8s/README.md).

---

## API

All endpoints go through the gateway (`http://localhost:8080` locally, `https://<host>/api`
in the cloud). Interactive docs: `/docs`. Every route except health, OAuth callbacks and
the cron hook requires an Auth0 access token: `Authorization: Bearer <token>`.

### Access control

| Layer | Mechanism |
|---|---|
| Public API | Auth0 RS256 JWT, validated against the tenant JWKS (audience + issuer checked) |
| Admin API | JWT plus the `admin:statistics` permission (Auth0 RBAC); 403 otherwise |
| Cron hook | `Authorization: Bearer $CRON_SECRET` |
| Service-to-service | `X-Internal-Secret` for token vault routes; user identity forwarded by the gateway |
| Webhooks | GitHub HMAC signature, Graph `clientState`, Pub/Sub push |

### Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/emails/?page&page_size&folder_semantic&mailbox_email&query` | List mail (inbox, review, junk, needs_attention, sent) |
| GET | `/emails/{id}` · `/emails/{id}/thread` | Message / full thread |
| DELETE | `/emails/{id}` | Move a message to the provider's Trash / Deleted Items (signed-in users only; agents can't) |
| DELETE | `/emails/junk?mailbox_email=` | Empty Junk: move everything in it to Trash |
| POST | `/emails/drafts` | Draft an AI reply for a thread (`{"thread_id": ...}`) |
| GET | `/emails/drafts/{id}` · `/emails/drafts/by-thread?thread_id=` | Read a draft |
| POST | `/emails/drafts/{id}/send` | Queue a draft for sending (optional edits in body) |
| GET | `/emails/drafts/{id}/send-status` | `idle` / `queued` / `sent` / `failed` |
| GET | `/accounts` · DELETE `/accounts/{mailbox}` | Connected mailboxes |
| GET | `/accounts/{google\|microsoft\|github}/authorize` | Start an OAuth connection |
| GET/POST/PATCH/DELETE | `/workflows`, `/workflows/{id}`, `/workflows/{id}/compile`, `/workflows/{id}/run` | Natural-language workflows |
| GET/POST/DELETE | `/integrations/mcp`, `/integrations/mcp/catalog`, `/integrations/mcp/{id}/test` | MCP servers available to the agent |
| GET | `/briefing/latest` | Latest daily briefing |
| GET / POST | `/memory/facts`, `/memory/facts/{id}/deactivate`, `/memory/command` | Long-term memory |
| GET | `/teams/chats`, `/teams/messages` | Teams chats and triaged messages |
| GET | `/github/issues`, `/github/repos/browse`; GET/PUT `/connections/github/repos` | GitHub issues and repo selection |
| GET | `/admin/statistics?window=1h\|24h\|7d&service=` | **Admin:** per-endpoint usage statistics |
| DELETE | `/admin/me/data` | **Admin:** delete everything the app stores for your account (demo reset; provider data untouched) |
| POST | `/cron/workflows/run` | Scheduler hook (cron secret) |

### Use case 1: draft and send a reply

```bash
TOKEN=...   # Auth0 access token
API=http://localhost:8080

# find a message in the review folder (the agent already classified it as draft_ready)
curl -s -H "Authorization: Bearer $TOKEN" "$API/emails/?folder_semantic=review&page_size=1"

# draft a reply for its thread
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"thread_id":"<thread_id>"}' "$API/emails/drafts"
# -> {"draft_id":"...","status":"created"}

# edit the body and send
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"body_text":"Thanks, Thursday works for me."}' "$API/emails/drafts/<draft_id>/send"
curl -s -H "Authorization: Bearer $TOKEN" "$API/emails/drafts/<draft_id>/send-status"
```

### Use case 2: usage statistics (admin)

```bash
curl -s -H "Authorization: Bearer $ADMIN_TOKEN" "$API/admin/statistics?window=24h&service=api-gateway"
```

```json
{
  "generated_at": "2026-12-08T19:30:00Z",
  "window": "24h",
  "services": [{
    "service_id": "api-gateway",
    "endpoints": [{
      "route": "/emails/", "method": "GET",
      "request_count": 1843, "status_counts": {"200": 1840, "401": 3},
      "error_rate": 0.0016, "latency_ms": {"avg": 21.4, "p50": 18.0, "p95": 44.0}
    }]
  }]
}
```

Every service exports `<service>_http_requests_total` and
`<service>_http_request_duration_seconds` on `/metrics`; Prometheus scrapes them and the
gateway turns PromQL results into this per-endpoint report for all 9 services. Without the
`admin:statistics` permission the endpoint returns `403`.

The frontend's Admin tab (`/admin`) renders this report: per-service totals and a
per-endpoint table, refreshed every 30 s. The tab only appears for accounts whose Auth0 token
carries `admin:statistics` (Auth0 → APIs → enable RBAC and "Add Permissions in the Access
Token", then assign the permission to the user).

### Use case 3: a custom workflow

```bash
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"name":"Invoices","trigger_type":"email_ingest","enabled":true,
       "instructions":"If an email is an invoice, move it to needs attention and remember the vendor."}' \
  "$API/workflows"
```

The orchestrator compiles the instructions into tool steps (email tools, memory, MCP tools)
and runs them whenever a matching event arrives on Kafka.

---

## Testing and performance

| What | Command |
|---|---|
| Unit + integration tests (all services) | `./scripts/run-service-tests.sh` |
| Frontend typecheck | `cd frontend && bun run typecheck` |
| End-to-end (Playwright, real Auth0 login) | `cd e2e && npx playwright test` (`E2E_RUN_SLOW=1` adds LLM tests) |
| Observability smoke test | `./scripts/run-observability-integration.sh` |
| Load test | `uv run scripts/loadtest/loadtest.py --base-url <gateway> --token-file e2e/.auth/token.json` |

There are 289 pytest tests across the services and the shared observability package, and 15
Playwright end-to-end tests. CI (`.github/workflows/test.yml`) runs the service tests, a
frontend typecheck and an observability smoke test on every push. The load tester ramps concurrent users (1 → 100), records p50/p95/p99
latency, throughput and errors per level, and writes CSVs to `docs/perf/`.

### Load-test results (cloud deployment)

Authenticated `GET /accounts` and `GET /emails/` through the public TLS ingress, 20 s per
level, 0 errors in 17,441 requests. Run 1 pins the gateway, email API and connection service
to one pod each; run 2 lets the HPAs scale them and the node pool grow from 2 to 3 nodes.

| Users | 1 replica: req/s | p50 | p95 | Autoscaled: req/s | p50 | p95 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 18 | 55 ms | 72 ms | 13 | 73 ms | 105 ms |
| 5 | 67 | 69 ms | 118 ms | 70 | 67 ms | 106 ms |
| 10 | 77 | 116 ms | 231 ms | 105 | 87 ms | 159 ms |
| 25 | 76 | 288 ms | 604 ms | 115 | 182 ms | 458 ms |
| 50 | 83 | 538 ms | 1077 ms | 101 | 313 ms | 1482 ms |
| 100 | 64 | 1115 ms | 4211 ms | 61 | 1149 ms | 4526 ms |

Autoscaling raised peak throughput 1.39× (83 → 115 req/s) and cut median latency at 50 users
by 42%. The third node joined after ~196 s. At 100 users both runs hit the same ceiling; most
likely node CPU and the single Postgres instance per domain, though this was not isolated. Raw
CSVs, including the pod/node timeline, are in `docs/perf/`.

## Known limitations

- Microsoft (Outlook and Teams) is implemented but has not been verified end to end; the Microsoft
  OAuth app was not working during development due to school account restrictions.
- The node pool is capped at three nodes by the DigitalOcean account's droplet limit, which also
  capped autoscaling at four pods per service in the load test.
- `mail.message.updated`, `mail.message.deleted` and `teams.draft.send` are published or created
  but have no consumers yet due to leaving it for future work.
- Gmail push authentication is optional (`GOOGLE_PUBSUB_PUSH_AUDIENCE`); without it the webhook
  accepts unauthenticated notifications.

## Repository layout

```
frontend/            React SPA (Bun)
services/            one folder per microservice (FastAPI, uv)
packages/observability  shared metrics / tracing / Kafka instrumentation
infrastructure/      docker-compose files, DB init scripts, Prometheus/Grafana/OTel config
deploy/k8s/          Kubernetes manifests (Kustomize base + DigitalOcean overlay)
scripts/             stack, test, k8s and load-test scripts
e2e/                 Playwright end-to-end tests
docs/                observability notes, performance results, presentation builder
```

## Other notes:
- Videos and screenshots are censored to hide repo names and emails in the deliverables directory. Uncensored version was shown during the in-class presentation.
- Videos of features can be viewed in the powerpoint in `deliverables/final-presentation.pptx`.
- Screenshots and additional report details can be viewed in `deliverables/final-report.md`.