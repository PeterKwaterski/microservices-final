#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=lib/paths.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/paths.sh"

COMPOSE_FILES=(
  -f "${ROOT_DIR}/infrastructure/docker-compose.dev.yml"
)

WAIT_OBS=0
DEPLOY=1

usage() {
  cat <<'EOF'
Usage: run-observability-integration.sh [OPTIONS]

Start the dev stack (with observability), generate HTTP traffic, and run observability smoke checks.

Options:
  --no-deploy        Assume stack is already running
  --wait-observability  Also wait for Prometheus /metrics scrape readiness
  -h, --help         Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --no-deploy)
      DEPLOY=0
      shift
      ;;
    --wait-observability)
      WAIT_OBS=1
      shift
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ "$DEPLOY" -eq 1 ]]; then
  "${ROOT_DIR}/scripts/deploy-full-stack.sh"
fi

"${ROOT_DIR}/scripts/wait-for-stack.sh"

echo "Generating gateway traffic for metrics..."
curl -sf "http://localhost:8080/emails/health" >/dev/null
curl -sf "http://localhost:8000/emails/health" >/dev/null || true
curl -sf "http://localhost:8001/health" >/dev/null || true
curl -sf "http://localhost:8002/health" >/dev/null || true

if [[ "$WAIT_OBS" -eq 1 ]]; then
  echo "Waiting for Prometheus..."
  start=$SECONDS
  while true; do
    if curl -sf "http://localhost:9090/-/ready" >/dev/null 2>&1; then
      echo "Prometheus ready"
      break
    fi
    if (( SECONDS - start > 120 )); then
      echo "Prometheus not ready after 120s" >&2
      exit 1
    fi
    sleep 3
  done
  sleep 20
fi

echo "Checking /metrics on gateway..."
metrics_code="$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:8080/metrics" || echo 000)"
if [[ "$metrics_code" != "200" ]]; then
  echo "Gateway /metrics returned HTTP ${metrics_code}" >&2
  exit 1
fi

if curl -sf "http://localhost:9090/-/ready" >/dev/null 2>&1; then
  echo "Checking Prometheus target health (api-gateway)..."
  up="$(curl -sf "http://localhost:9090/api/v1/query?query=up%7Bjob%3D%22api-gateway%22%7D" | grep -c '"value"' || true)"
  if [[ "$up" -lt 1 ]]; then
    echo "WARN: api-gateway Prometheus target not up yet (may need more scrape time)" >&2
  else
    echo "Prometheus reports api-gateway target up"
  fi
fi

echo "Running api_gateway observability-marked tests..."
(
  cd "${ROOT_DIR}/services/api_gateway"
  uv sync --group dev --quiet
  uv run pytest -q -m integration tests/integration/test_metrics_endpoint.py tests/integration/test_admin_statistics.py
)

echo "Observability integration checks finished OK."
