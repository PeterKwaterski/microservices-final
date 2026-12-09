#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=lib/paths.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/paths.sh"

TIMEOUT_SEC="${WAIT_TIMEOUT_SEC:-300}"
INTERVAL_SEC="${WAIT_INTERVAL_SEC:-3}"

WAIT_PROMETHEUS=0

usage() {
  echo "Usage: wait-for-stack.sh [--timeout SEC] [--wait-prometheus]" >&2
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --wait-prometheus)
      WAIT_PROMETHEUS=1
      shift
      ;;
    --timeout)
      TIMEOUT_SEC="$2"
      shift 2
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 1
      ;;
  esac
done

wait_http() {
  local name="$1"
  local url="$2"
  local expect="${3:-200}"
  local start=$SECONDS
  local code
  while true; do
    code="$(curl -s -o /dev/null -w "%{http_code}" "$url" 2>/dev/null || echo "000")"
    if [[ "$code" == "$expect" ]]; then
      echo "  OK  ${name} (${url})"
      return 0
    fi
    if (( SECONDS - start >= TIMEOUT_SEC )); then
      echo "  FAIL ${name} (${url}) — last HTTP ${code}" >&2
      echo "  Hint: docker compose -f infrastructure/docker-compose.dev.yml ps" >&2
      echo "        docker compose -f infrastructure/docker-compose.dev.yml logs ${name} --tail 40" >&2
      return 1
    fi
    sleep "$INTERVAL_SEC"
  done
}

wait_http_json_healthy() {
  local name="$1"
  local url="$2"
  local start=$SECONDS
  while true; do
    if curl -sf "$url" | grep -q '"healthy"'; then
      echo "  OK  ${name} (${url})"
      return 0
    fi
    if (( SECONDS - start >= TIMEOUT_SEC )); then
      echo "  FAIL ${name} (${url}) — expected JSON status healthy" >&2
      echo "  Hint: docker compose -f infrastructure/docker-compose.dev.yml ps" >&2
      echo "        docker compose -f infrastructure/docker-compose.dev.yml logs email-api context-service frontend --tail 50" >&2
      return 1
    fi
    sleep "$INTERVAL_SEC"
  done
}

echo "Waiting for stack (timeout ${TIMEOUT_SEC}s)..."

wait_http_json_healthy "Gateway" "http://localhost:8080/emails/health"
wait_http_json_healthy "Email API" "http://localhost:8000/emails/health"
wait_http_json_healthy "Email sync" "http://localhost:8001/health"
wait_http_json_healthy "Agent" "http://localhost:8002/health"
wait_http_json_healthy "Context" "http://localhost:8003/health"
wait_http_json_healthy "Connection" "http://localhost:8004/health"
wait_http_json_healthy "Teams API" "http://localhost:8005/health"
wait_http_json_healthy "GitHub" "http://localhost:8007/health"
wait_http "Frontend" "http://localhost:3000/" "200"

ENV_FILE_RESOLVED="$(resolve_env_file)"
CRON_SECRET="$(load_cron_secret "$ENV_FILE_RESOLVED")"
cron_code="$(curl -s -o /dev/null -w "%{http_code}" \
  -X POST "http://localhost:8080/cron/workflows/run" \
  -H "Authorization: Bearer ${CRON_SECRET}" 2>/dev/null || echo "000")"
if [[ "$cron_code" != "200" && "$cron_code" != "204" ]]; then
  echo "  WARN cron/workflows/run returned HTTP ${cron_code} (check CRON_SECRET and orchestrator)" >&2
else
  echo "  OK  cron/workflows/run (HTTP ${cron_code})"
fi

if [[ "$WAIT_PROMETHEUS" -eq 1 ]]; then
  wait_http "Prometheus" "http://localhost:9090/-/ready"
fi

echo "Stack ready."
