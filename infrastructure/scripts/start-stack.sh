#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(dirname "$SCRIPT_DIR")"
ROOT_DIR="$(dirname "$INFRA_DIR")"
ENV_FILE="${ROOT_DIR}/.env"
if [[ ! -f "$ENV_FILE" ]]; then
  ENV_FILE="${INFRA_DIR}/.env.example"
  echo "Using ${ENV_FILE} (copy to repo root .env and customize)"
fi

cd "$INFRA_DIR"
docker compose -f docker-compose.dev.yml --env-file "$ENV_FILE" up --build -d

echo ""
echo "Stack is up:"
echo "  UI:        http://localhost:3000"
echo "  Gateway:   http://localhost:8080"
echo "  Email API: http://localhost:8000"
echo "  Sync:      http://localhost:8001 (webhooks)"
echo "  Agent:     http://localhost:8002"
echo "  Kafka:     localhost:9092"
echo ""
echo "Follow logs: docker compose -f docker-compose.dev.yml logs -f"