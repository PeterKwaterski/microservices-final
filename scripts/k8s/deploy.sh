#!/usr/bin/env bash
# Apply the DigitalOcean overlay to the current kubectl context and wait for rollout.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: GHCR_OWNER=<owner> [TAG=<tag>] [APP_HOST=<host>] [GHCR_USER=.. GHCR_TOKEN=..] scripts/k8s/deploy.sh

Renders deploy/k8s/overlays/digitalocean with your image owner/tag and public host,
runs `kubectl apply -k`, waits for every workload, and prints the URL.

Env:
  GHCR_OWNER  required. Owner used in scripts/k8s/build-and-push.sh.
  TAG         image tag (default: short git SHA, or "latest").
  APP_HOST    public host (default: <ingress LB IP>.nip.io).
  GHCR_USER / GHCR_TOKEN
              optional. Creates the `ghcr-pull` image pull secret for private
              packages (token needs read:packages). Skip if packages are public.
  OVERLAY     overlay name under deploy/k8s/overlays (default: digitalocean)
  TIMEOUT     rollout timeout per workload (default: 600s)

Prerequisite: deploy/k8s/base/secrets.env (copy from secret.example.env).
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi
if [[ -z "${GHCR_OWNER:-}" ]]; then usage >&2; echo "error: GHCR_OWNER is not set" >&2; exit 1; fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
K8S_DIR="${ROOT_DIR}/deploy/k8s"
OVERLAY_NAME="${OVERLAY:-digitalocean}"
OVERLAY="${K8S_DIR}/overlays/${OVERLAY_NAME}"
NS=workplace-assistant
OWNER="$(printf '%s' "$GHCR_OWNER" | tr '[:upper:]' '[:lower:]')"
TAG="${TAG:-$(git -C "$ROOT_DIR" rev-parse --short HEAD 2>/dev/null || echo latest)}"
TIMEOUT="${TIMEOUT:-600s}"

command -v kubectl >/dev/null || { echo "error: kubectl not found" >&2; exit 1; }
[[ -d "$OVERLAY" ]] || { echo "error: overlay not found: $OVERLAY" >&2; exit 1; }
[[ -f "${K8S_DIR}/base/secrets.env" ]] || {
  echo "error: ${K8S_DIR}/base/secrets.env missing; copy secret.example.env and fill it in" >&2
  exit 1
}

if [[ -z "${APP_HOST:-}" ]]; then
  LB_IP="$(kubectl -n ingress-nginx get svc ingress-nginx-controller \
    -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || true)"
  [[ -n "$LB_IP" ]] || { echo "error: set APP_HOST (no ingress-nginx LB IP found)" >&2; exit 1; }
  APP_HOST="${LB_IP}.nip.io"
fi
echo ">>> host=${APP_HOST} images=ghcr.io/${OWNER}/*:${TAG}"
printf 'APP_HOST=%s\n' "$APP_HOST" > "${OVERLAY}/app-host.env"

kubectl create namespace "$NS" --dry-run=client -o yaml | kubectl apply -f -

if [[ -n "${GHCR_TOKEN:-}" ]]; then
  kubectl -n "$NS" create secret docker-registry ghcr-pull \
    --docker-server=ghcr.io \
    --docker-username="${GHCR_USER:-$GHCR_OWNER}" \
    --docker-password="$GHCR_TOKEN" \
    --dry-run=client -o yaml | kubectl apply -f -
fi

# Jobs are immutable; the topic script is idempotent, so just recreate it.
kubectl -n "$NS" delete job kafka-init --ignore-not-found

# Thin wrapper kustomization that pins owner/tag without editing tracked files.
# It lives under deploy/k8s so the overlay can be referenced by a relative path.
RENDER_DIR="$(mktemp -d "${K8S_DIR}/.render.XXXXXX")"
trap 'rm -rf "$RENDER_DIR"' EXIT
{
  echo "apiVersion: kustomize.config.k8s.io/v1beta1"
  echo "kind: Kustomization"
  echo "resources:"
  echo "  - ../overlays/${OVERLAY_NAME}"
  echo "images:"
  for img in api-gateway email-service agent-orchestrator context-service \
             connection-service teams-service github-service frontend; do
    echo "  - name: ghcr.io/OWNER/${img}"
    echo "    newName: ghcr.io/${OWNER}/${img}"
    echo "    newTag: \"${TAG}\""
  done
} > "${RENDER_DIR}/kustomization.yaml"

echo ">>> kubectl apply -k"
kubectl apply -k "$RENDER_DIR"

echo ">>> waiting for stateful services"
for sts in email-db context-db connections-db orchestrator-db teams-db github-db redpanda; do
  kubectl -n "$NS" rollout status "statefulset/${sts}" --timeout="$TIMEOUT"
done
kubectl -n "$NS" wait --for=condition=complete job/kafka-init --timeout="$TIMEOUT"

echo ">>> waiting for deployments"
for dep in connection-service context-service email-api email-sync teams-api teams-sync \
           github-service agent-orchestrator api-gateway frontend \
           otel-collector jaeger prometheus grafana; do
  kubectl -n "$NS" rollout status "deployment/${dep}" --timeout="$TIMEOUT"
done

kubectl -n "$NS" get pods -o wide
kubectl -n "$NS" get hpa

cat <<EOF

Deployed.
  App      : https://${APP_HOST}/
  API      : https://${APP_HOST}/api/emails/health
  Webhooks : https://${APP_HOST}/webhooks/{microsoft/graph,google/pubsub,microsoft/teams,github}
  Grafana  : kubectl -n ${NS} port-forward svc/grafana 3001:3000   -> http://localhost:3001
  Jaeger   : kubectl -n ${NS} port-forward svc/jaeger 16686:16686  -> http://localhost:16686
EOF
