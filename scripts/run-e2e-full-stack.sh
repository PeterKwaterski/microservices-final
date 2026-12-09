#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=lib/paths.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/paths.sh"

SKIP_DEPLOY=0
HEADED=0
PLAYWRIGHT_ARGS=()

usage() {
  cat <<'EOF'
Usage: run-e2e-full-stack.sh [OPTIONS] [-- PLAYWRIGHT_ARGS...]

Deploy the Docker stack, wait for health, run Playwright e2e tests.

Options:
  --skip-deploy    Do not run deploy-full-stack.sh (stack already up)
  --headed         Pass --headed to Playwright
  -h, --help       Show this help

Environment:
  STACK_ALREADY_UP=1   Same as --skip-deploy
  E2E_MANUAL_CONNECT=1 Include @manual OAuth specs (use with --headed)
  E2E_RUN_SLOW=1        Include @slow specs (OpenAI / mail-dependent)

Playwright arguments after -- are forwarded (e.g. -- --grep @authenticated).
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-deploy)
      SKIP_DEPLOY=1
      shift
      ;;
    --headed)
      HEADED=1
      shift
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    --)
      shift
      PLAYWRIGHT_ARGS+=("$@")
      break
      ;;
    *)
      PLAYWRIGHT_ARGS+=("$1")
      shift
      ;;
  esac
done

if [[ "${STACK_ALREADY_UP:-}" == "1" ]]; then
  SKIP_DEPLOY=1
fi

if [[ "$SKIP_DEPLOY" -eq 0 ]]; then
  bash "${SCRIPTS_DIR}/deploy-full-stack.sh"
fi

bash "${SCRIPTS_DIR}/wait-for-stack.sh"

export_env_from_dotenv "$ENV_FILE"
export_env_from_dotenv "${ROOT_DIR}/e2e/.env"

E2E_DIR="${ROOT_DIR}/e2e"
cd "$E2E_DIR"

if [[ ! -d node_modules ]]; then
  if [[ -f package-lock.json ]]; then
    npm ci
  else
    npm install
  fi
  npx playwright install chromium
else
  npx playwright install chromium 2>/dev/null || true
fi

pw_args=(test)
if [[ "$HEADED" -eq 1 ]]; then
  pw_args+=(--headed)
fi
if [[ ${#PLAYWRIGHT_ARGS[@]} -gt 0 ]]; then
  pw_args+=("${PLAYWRIGHT_ARGS[@]}")
fi

set +e
npx playwright "${pw_args[@]}"
code=$?
set -e

if [[ "$code" -ne 0 ]]; then
  echo ""
  echo "E2e failed (exit ${code}). Open report: cd e2e && npx playwright show-report" >&2
  exit "$code"
fi

echo ""
echo "E2e passed. Report: cd e2e && npx playwright show-report"
