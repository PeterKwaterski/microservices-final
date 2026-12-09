#!/usr/bin/env bash
# Build every service image for linux/amd64 and push it to GHCR.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: GHCR_OWNER=<github-user-or-org> [TAG=<tag>] scripts/k8s/build-and-push.sh [image ...]

Builds and pushes ghcr.io/$GHCR_OWNER/<image>:$TAG (linux/amd64) using the same
build contexts/Dockerfiles as infrastructure/docker-compose*.yml.

Images: api-gateway email-service agent-orchestrator context-service
        connection-service teams-service github-service frontend
        (default: all). email-service is used by email-api + email-sync,
        teams-service by teams-api + teams-sync.

Env:
  GHCR_OWNER  required. GitHub user/org that owns the packages.
  TAG         image tag (default: short git SHA, or "latest" outside git).
  PUSH        set to 0 to build without pushing (default: 1).

Log in first:  gh auth token | docker login ghcr.io -u <github-user> --password-stdin
(the token needs the write:packages scope: gh auth refresh -s write:packages)

The frontend needs no build args: PUBLIC_* values are served at runtime from
/env.js by the Bun server, so they come from the k8s ConfigMap, not the image.
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi
if [[ -z "${GHCR_OWNER:-}" ]]; then usage >&2; echo "error: GHCR_OWNER is not set" >&2; exit 1; fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OWNER="$(printf '%s' "$GHCR_OWNER" | tr '[:upper:]' '[:lower:]')"
TAG="${TAG:-$(git -C "$ROOT_DIR" rev-parse --short HEAD 2>/dev/null || echo latest)}"
PUSH="${PUSH:-1}"

# image | build context (relative to repo root) | Dockerfile (relative to repo root)
IMAGES=(
  "api-gateway|.|services/api_gateway/Dockerfile"
  "email-service|.|services/email_service/Dockerfile"
  "agent-orchestrator|.|services/agent_orchistrator/Dockerfile"
  "context-service|.|services/context-service/Dockerfile"
  "connection-service|.|services/connection_service/Dockerfile"
  "teams-service|.|services/teams_service/Dockerfile"
  "github-service|.|services/github_service/Dockerfile"
  "frontend|frontend|frontend/Dockerfile"
)

selected=("$@")
want() {
  [[ ${#selected[@]} -eq 0 ]] && return 0
  local s
  for s in "${selected[@]}"; do [[ "$s" == "$1" ]] && return 0; done
  return 1
}

output_flag="--push"
[[ "$PUSH" == "0" ]] && output_flag="--load"

built=0
for entry in "${IMAGES[@]}"; do
  IFS='|' read -r name context dockerfile <<<"$entry"
  want "$name" || continue
  ref="ghcr.io/${OWNER}/${name}:${TAG}"
  echo ">>> building ${ref}"
  docker buildx build \
    --platform linux/amd64 \
    --file "${ROOT_DIR}/${dockerfile}" \
    --tag "$ref" \
    --tag "ghcr.io/${OWNER}/${name}:latest" \
    --label "org.opencontainers.image.source=https://github.com/${OWNER}/$(basename "$ROOT_DIR")" \
    "$output_flag" \
    "${ROOT_DIR}/${context}"
  built=$((built + 1))
done

if [[ $built -eq 0 ]]; then echo "error: no matching images: $*" >&2; exit 1; fi
echo "Done: ${built} image(s) tagged ${TAG} under ghcr.io/${OWNER}/"
echo "Deploy with: GHCR_OWNER=${GHCR_OWNER} TAG=${TAG} scripts/k8s/deploy.sh"
