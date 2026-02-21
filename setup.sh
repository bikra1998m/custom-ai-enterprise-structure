#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

COMPOSE_CMD=()

ok() { echo -e "${GREEN}[OK]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
err() { echo -e "${RED}[FAIL]${NC} $1"; }
info() { echo -e "${BLUE}[INFO]${NC} $1"; }

compose() {
  "${COMPOSE_CMD[@]}" "$@"
}

detect_compose() {
  if docker compose version >/dev/null 2>&1; then
    COMPOSE_CMD=(docker compose)
    ok "Using Docker Compose plugin: docker compose"
  elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE_CMD=(docker-compose)
    ok "Using standalone Docker Compose: docker-compose"
  else
    err "Docker Compose not found"
    return 1
  fi
}

read_env_value() {
  local key="$1"
  local default_value="$2"
  local value=""

  if [ -f ".env" ]; then
    value="$(grep -E "^${key}=" ".env" | tail -n 1 | cut -d'=' -f2- | tr -d '\r')"
  fi

  if [ -n "${value}" ]; then
    printf "%s" "${value}"
  else
    printf "%s" "${default_value}"
  fi
}

load_env() {
  if [ -f ".env" ]; then
    ok "Loaded .env"
  else
    warn ".env not found. Using built-in defaults where possible."
  fi

  POSTGRES_USER="$(read_env_value "POSTGRES_USER" "customai_user")"
  POSTGRES_DB="$(read_env_value "POSTGRES_DB" "customai")"
  OLLAMA_MODEL="$(read_env_value "OLLAMA_MODEL" "qwen2.5:3b")"
}

ask_yes_no() {
  local prompt="$1"
  local default_yes="${2:-true}"
  local answer=""

  if [ "${AUTO_YES:-}" = "1" ] || [ "${AUTO_YES:-}" = "true" ]; then
    if [ "${default_yes}" = "true" ]; then
      return 0
    fi
    return 1
  fi

  if [ "${default_yes}" = "true" ]; then
    read -r -p "${prompt} [Y/n]: " answer
    answer="${answer:-Y}"
  else
    read -r -p "${prompt} [y/N]: " answer
    answer="${answer:-N}"
  fi

  [[ "${answer}" =~ ^[Yy]$ ]]
}

check_prerequisites() {
  info "Checking prerequisites"

  if ! command -v docker >/dev/null 2>&1; then
    err "Docker is not installed"
    return 1
  fi
  ok "Docker is installed"

  if ! docker info >/dev/null 2>&1; then
    err "Docker daemon is not running. Start Docker Desktop first."
    return 1
  fi
  ok "Docker daemon is running"

  detect_compose
}

verify_structure() {
  info "Verifying required files"

  local required_files=(
    "docker-compose.yml"
    ".env"
    "spring-boot-service/pom.xml"
    "spring-boot-service/Dockerfile"
    "spring-boot-service/src/main/java/com/customai/CustomAiApplication.java"
    "python-ai-service/requirements.txt"
    "python-ai-service/Dockerfile"
    "python-ai-service/app/main.py"
    "infra/nginx/nginx.conf"
    "infra/postgres/init.sql"
    "health-check.sh"
    "restore.sh"
  )

  local missing=0
  for file in "${required_files[@]}"; do
    if [ ! -f "${file}" ]; then
      err "Missing required file: ${file}"
      missing=1
    fi
  done

  if [ "${missing}" -ne 0 ]; then
    return 1
  fi

  ok "Project structure verified"
}

create_storage_dirs() {
  info "Ensuring storage directories exist"
  mkdir -p storage/documents storage/embeddings storage/trained-models backups
  ok "Storage directories are ready"
}

validate_compose_config() {
  info "Validating Docker Compose config"
  if compose config >/dev/null; then
    ok "Compose configuration is valid"
  else
    err "Compose configuration is invalid"
    return 1
  fi
}

create_helper_scripts() {
  info "Updating helper scripts"

  cat > quickstart.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
else
  echo "Docker Compose command not found"
  exit 1
fi

MODEL="${OLLAMA_MODEL:-qwen2.5:3b}"

echo "Starting Custom AI services..."
"${COMPOSE[@]}" up -d --build

echo "Ensuring Ollama model is available: ${MODEL}"
if ! "${COMPOSE[@]}" exec -T ollama ollama pull "${MODEL}"; then
  echo "Warning: failed to pull ${MODEL}. Retry manually:"
  echo "  ${COMPOSE[*]} exec ollama ollama pull ${MODEL}"
fi

echo
echo "Running health checks..."
./health-check.sh || true

echo
echo "Service URLs:"
echo "  UI:         http://localhost"
echo "  API:        http://localhost:8080"
echo "  Swagger UI: http://localhost:8080/swagger-ui/index.html"
echo "  Python AI:  http://localhost:8000/docs"
echo "  Ollama:     http://localhost:11434"
EOF

  cat > quickstop.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
else
  echo "Docker Compose command not found"
  exit 1
fi

echo "Stopping Custom AI services..."
"${COMPOSE[@]}" down
echo "Services stopped."
EOF

  cat > health.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${ROOT_DIR}/health-check.sh" "$@"
EOF

  chmod +x setup.sh quickstart.sh quickstop.sh health.sh health-check.sh restore.sh
  ok "Helper scripts updated"
}

build_images() {
  info "Building Docker images (this can take a while on first run)"
  compose build
  ok "Docker images built"
}

wait_for_ollama() {
  info "Waiting for Ollama API to be ready"
  for _ in $(seq 1 90); do
    if curl -sS -f "http://localhost:11434/api/tags" >/dev/null 2>&1; then
      ok "Ollama is reachable"
      return 0
    fi
    sleep 2
  done
  warn "Ollama did not become ready in time"
  return 1
}

start_services() {
  info "Starting services"
  compose up -d
  ok "Services started"
}

pull_ollama_model() {
  if ! compose config --services | grep -qx "ollama"; then
    warn "Ollama service is not defined in compose file"
    return 0
  fi

  compose up -d ollama >/dev/null || true
  wait_for_ollama || true

  info "Pulling Ollama model: ${OLLAMA_MODEL}"
  if compose exec -T ollama ollama pull "${OLLAMA_MODEL}"; then
    ok "Ollama model is ready: ${OLLAMA_MODEL}"
  else
    warn "Could not pull Ollama model automatically"
    echo "      Run manually: ${COMPOSE_CMD[*]} exec ollama ollama pull ${OLLAMA_MODEL}"
  fi
}

print_summary() {
  echo
  echo "Setup completed."
  echo
  echo "Useful commands:"
  echo "  ./quickstart.sh"
  echo "  ./quickstop.sh"
  echo "  ./health-check.sh"
  echo "  ./restore.sh <backup.tar.gz>"
  echo
  echo "Direct compose commands:"
  echo "  ${COMPOSE_CMD[*]} up -d --build"
  echo "  ${COMPOSE_CMD[*]} down"
  echo "  ${COMPOSE_CMD[*]} logs -f"
  echo
}

main() {
  echo "============================================"
  echo "   Custom AI Setup"
  echo "============================================"
  echo

  check_prerequisites
  load_env
  verify_structure
  create_storage_dirs
  validate_compose_config
  create_helper_scripts

  if ask_yes_no "Build Docker images now?" true; then
    build_images
  else
    warn "Skipping image build"
  fi

  if ask_yes_no "Start services now?" true; then
    start_services
    pull_ollama_model
    ./health-check.sh || true
  else
    warn "Skipping service start"
  fi

  print_summary
}

trap 'echo; err "Setup interrupted"; exit 130' INT
main "$@"
