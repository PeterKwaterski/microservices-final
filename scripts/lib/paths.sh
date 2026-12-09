# shellcheck shell=bash
_LIB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS_DIR="$(dirname "$_LIB_DIR")"
ROOT_DIR="$(dirname "$SCRIPTS_DIR")"
INFRA_DIR="${ROOT_DIR}/infrastructure"
ENV_FILE="${ROOT_DIR}/.env"
ENV_EXAMPLE="${INFRA_DIR}/.env.example"
COMPOSE_FILE="${INFRA_DIR}/docker-compose.dev.yml"

resolve_env_file() {
  if [[ -f "$ENV_FILE" ]]; then
    echo "$ENV_FILE"
    return 0
  fi
  echo "Using ${ENV_EXAMPLE} (copy to repo root .env and customize)" >&2
  echo "$ENV_EXAMPLE"
}

load_cron_secret() {
  local file="${1:-$ENV_FILE}"
  if [[ ! -f "$file" ]]; then
    echo "dev-cron-secret"
    return 0
  fi
  local line
  line="$(grep -E '^CRON_SECRET=' "$file" | tail -n1 || true)"
  if [[ -z "$line" ]]; then
    echo "dev-cron-secret"
    return 0
  fi
  echo "${line#CRON_SECRET=}" | tr -d '\r"' | tr -d "'"
}

# Export KEY=value lines without expanding $ in values (safe with set -u).
export_env_from_dotenv() {
  local file="$1"
  [[ -f "$file" ]] || return 0
  local line key val
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    [[ "$line" =~ ^[A-Za-z_][A-Za-z0-9_]*= ]] || continue
    key="${line%%=*}"
    val="${line#*=}"
    if (( ${#val} >= 2 )) && [[ "${val:0:1}" == '"' && "${val: -1}" == '"' ]]; then
      val="${val:1:${#val}-2}"
    elif (( ${#val} >= 2 )) && [[ "${val:0:1}" == "'" && "${val: -1}" == "'" ]]; then
      val="${val:1:${#val}-2}"
    fi
    export "${key}=${val}"
  done <"$file"
}