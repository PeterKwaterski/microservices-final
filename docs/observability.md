# Observability and admin statistics

This stack exposes **Prometheus** metrics on every FastAPI service and worker (`GET /metrics`), ships traces through **OpenTelemetry** to **Jaeger**, and provides an **Auth0-protected** admin API on the gateway that aggregates endpoint usage from Prometheus.

## Local URLs (default compose)

| Component | URL |
|-----------|-----|
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3001 (default login `admin` / `admin`) |
| Jaeger UI | http://localhost:16686 |
| Gateway admin API | `GET http://localhost:8080/admin/statistics` |

Bring the stack up with the usual dev compose files (`infrastructure/docker-compose.dev.yml` includes observability).

## Environment variables

See `infrastructure/.env.example`:

- `OTEL_EXPORTER_OTLP_ENDPOINT` — OTLP gRPC endpoint (default `http://otel-collector:4317` in compose)
- `OTEL_SERVICE_NAME` — per-container service name (set in compose)
- `OTEL_TRACING_ENABLED` — `true` / `false`
- `METRICS_ENABLED` — `true` / `false` (tests often disable tracing only)
- `PROMETHEUS_URL` — gateway admin aggregator (default `http://prometheus:9090` in compose)

## Admin statistics API

```http
GET /admin/statistics?window=24h&service=api-gateway
Authorization: Bearer <access_token>
```

Query parameters:

- `window` — `1h`, `24h`, or `7d`
- `service` — optional filter; one of the known service ids (`api-gateway`, `email-api`, `email-sync`, …)

Response includes per-endpoint request counts, status breakdown, latency (avg / p50 / p95), error rate, optional hourly series (for `24h` / `7d`), and Kafka error samples from worker metrics.

## Auth0: grant admin statistics access

1. In **Auth0 Dashboard → Applications → APIs**, open your API and create permission `admin:statistics`.
2. Create role **Admin** and attach permission `admin:statistics`.
3. **Users →** select user → **Roles →** assign **Admin**.
4. Enable **RBAC** for the API and ensure access tokens include the `permissions` claim.
5. Obtain a fresh access token (SPA login or test client) and verify at [jwt.io](https://jwt.io) that `permissions` contains `admin:statistics`.
6. Call `GET /admin/statistics` with `Authorization: Bearer <token>`.

## Verify metrics and tracing

**Metrics**

```bash
curl -s http://localhost:8080/emails/health
curl -s http://localhost:8080/metrics | head
```

**Prometheus targets**

Open http://localhost:9090/targets — each microservice job should be `UP` after scrapes.

**Traces**

1. Generate traffic through the gateway (e.g. list emails in the UI).
2. Open Jaeger → search service `api-gateway` → look for downstream spans to `email-api` when httpx propagation is active.

## Tests and CI

```bash
# All service unit/integration tests
bash scripts/run-service-tests.sh

# Local observability smoke (deploy + metrics + selected pytest)
bash scripts/run-observability-integration.sh --wait-observability
```

GitHub Actions workflow `.github/workflows/test.yml` runs the service test script and a compose-based metrics/Prometheus smoke job.