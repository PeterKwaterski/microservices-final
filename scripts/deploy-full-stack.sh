#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=lib/paths.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/paths.sh"

usage() {
  cat <<'EOF'
Usage: deploy-full-stack.sh [OPTIONS]

Bring up the full local stack with Docker Compose.

Options:
  --no-build   Start without rebuilding images
  --down       Stop stack (docker compose down)
  --logs       Follow compose logs (does not start stack)
  -h, --help   Show this help
EOF
}

ENV_FILE="$(resolve_env_file)"
NO_BUILD=0
ACTION=up

while [[ $# -gt 0 ]]; do
  case "$1" in
    --no-build)
      NO_BUILD=1
      shift
      ;;
    --down)
      ACTION=down
      shift
      ;;
    --logs)
      ACTION=logs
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

cd "$INFRA_DIR"
compose=(docker compose -f docker-compose.dev.yml --env-file "$ENV_FILE")

case "$ACTION" in
  down)
    "${compose[@]}" down
    echo "Stack stopped."
    exit 0
    ;;
  logs)
    "${compose[@]}" logs -f
    exit 0
    ;;
  up)
    if [[ "$NO_BUILD" -eq 1 ]]; then
      "${compose[@]}" up -d
    else
      "${compose[@]}" up --build -d
    fi
    ;;
esac

echo ""
echo "Stack is up:"
echo "  UI:        http://localhost:3000"
echo "  Gateway:   http://localhost:8080"
echo "  Email API: http://localhost:8000"
echo "  Sync:      http://localhost:8001 (webhooks)"
echo "  Agent:     http://localhost:8002"
echo "  Context:   http://localhost:8003"
echo "  Connection http://localhost:8004"
echo "  Teams:     http://localhost:8005"
echo "  GitHub:    http://localhost:8007"
echo "  Kafka:     localhost:9092"
echo ""
echo "Follow logs: docker compose -f docker-compose.dev.yml logs -f (from infrastructure/)"
echo "Stop:        bash scripts/deploy-full-stack.sh --down"
