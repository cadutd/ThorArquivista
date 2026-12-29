#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

COMPOSE=(docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage)
SERVICES=(minio backend frontend index_worker export_worker import_worker)

fail() {
  echo "Falha na inicializacao do ambiente DEV." >&2
  exit 1
}
trap fail ERR

if ! docker info >/dev/null 2>&1; then
  echo "Docker indisponivel. Inicie o Docker Desktop e tente novamente." >&2
  exit 1
fi

if [[ ! -f .local/dev-inicial/.env ]]; then
  mkdir -p .local
  echo "Preparando a configuracao local de desenvolvimento..."
  docker run --rm \
    --mount "type=bind,source=$ROOT/backend,target=/app,readonly" \
    --mount "type=bind,source=$ROOT/.local,target=/config" \
    --workdir /app \
    python:3.12-slim \
    python -m app.scripts.configurar_sistema gerar-config \
      --ambiente dev --destino /config/dev-inicial
fi

echo "Construindo as imagens de desenvolvimento..."
"${COMPOSE[@]}" config --quiet
"${COMPOSE[@]}" build "${SERVICES[@]}"

echo "Verificando a configuracao de desenvolvimento..."
"${COMPOSE[@]}" run --rm --no-deps backend python -c \
  "from app.core.config import settings; from app.scripts.configurar_sistema import validar_ambiente; validar_ambiente(settings, 'dev', local=True)"

echo "Iniciando os containers..."
"${COMPOSE[@]}" up -d "${SERVICES[@]}"

echo "Aguardando backend e MinIO..."
ready=false
for _ in $(seq 1 60); do
  if "${COMPOSE[@]}" exec -T backend python -c \
    "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2); urlopen('http://minio:9000/minio/health/live', timeout=2)" \
    >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 2
done

if [[ "$ready" != true ]]; then
  echo "Backend ou MinIO nao ficaram prontos. Verifique os logs dos containers." >&2
  "${COMPOSE[@]}" logs --tail=80 backend minio >&2 || true
  exit 1
fi

echo "Preparando o armazenamento e o administrador local..."
"${COMPOSE[@]}" exec -T backend python -m app.scripts.init_storage
"${COMPOSE[@]}" exec -T backend python -m app.scripts.configurar_sistema \
  administrador --ambiente dev --local \
  --operador "Inicializacao local / dev.sh" --confirmar
"${COMPOSE[@]}" exec -T backend python -c \
  "from app.core.config import settings; print('Acesse ' + settings.public_app_url.rstrip('/') + '/login e escolha Entrar em desenvolvimento.')"
