#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=lib/paths.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/paths.sh"

KEEP_GOING=0
STRICT=0

usage() {
  cat <<'EOF'
Usage: run-service-tests.sh [OPTIONS]

Run pytest (unit + integration) in each Python microservice via uv.

Options:
  --keep-going   Continue after a service fails
  --strict       Fail if a service has no tests collected
  -h, --help     Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --keep-going)
      KEEP_GOING=1
      shift
      ;;
    --strict)
      STRICT=1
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

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required on PATH: https://docs.astral.sh/uv/" >&2
  exit 1
fi

SERVICES=(
  packages/observability
  services/api_gateway
  services/email_service
  services/agent_orchistrator
  services/context-service
  services/connection_service
  services/teams_service
  services/github_service
)

FAILURES=0
SKIPPED=0
PASSED=0

run_service() {
  local rel="$1"
  local dir="${ROOT_DIR}/${rel}"
  local name
  name="$(basename "$rel")"

  if [[ ! -f "${dir}/pyproject.toml" ]]; then
    echo "[SKIP] ${rel} — no pyproject.toml"
    SKIPPED=$((SKIPPED + 1))
    return 0
  fi

  if [[ ! -d "${dir}/tests" ]]; then
    echo "[SKIP] ${rel} — no tests/ directory"
    SKIPPED=$((SKIPPED + 1))
    if [[ "$STRICT" -eq 1 ]]; then
      FAILURES=$((FAILURES + 1))
    fi
    return 0
  fi

  echo ""
  echo "=== ${rel} ==="
  (
    cd "$dir"
    uv sync --group dev --quiet
    pytest_args=(-q)
    if [[ -f pytest.ini || -f pyproject.toml ]]; then
      if grep -q 'unit: isolated unit tests' pyproject.toml 2>/dev/null; then
        pytest_args=(-q -m "unit or integration")
      fi
    fi
    count="$(uv run pytest --collect-only -q 2>/dev/null | tail -n1 || true)"
    if echo "$count" | grep -qE 'no tests collected|0 tests'; then
      echo "[SKIP] ${rel} — 0 tests collected"
      if [[ "$STRICT" -eq 1 ]]; then
        exit 2
      fi
      exit 0
    fi
    uv run pytest "${pytest_args[@]}"
  )
  local code=$?
  if [[ $code -eq 0 ]]; then
    PASSED=$((PASSED + 1))
    echo "[PASS] ${rel}"
  elif [[ $code -eq 2 && "$STRICT" -eq 1 ]]; then
    SKIPPED=$((SKIPPED + 1))
    FAILURES=$((FAILURES + 1))
    echo "[FAIL] ${rel} — strict: no tests"
  else
    FAILURES=$((FAILURES + 1))
    echo "[FAIL] ${rel} (exit ${code})"
    if [[ "$KEEP_GOING" -eq 0 ]]; then
      return "$code"
    fi
  fi
  return 0
}

for svc in "${SERVICES[@]}"; do
  if ! run_service "$svc"; then
    exit 1
  fi
done

echo ""
echo "Summary: ${PASSED} passed, ${FAILURES} failed, ${SKIPPED} skipped"
if [[ "$FAILURES" -gt 0 ]]; then
  exit 1
fi
