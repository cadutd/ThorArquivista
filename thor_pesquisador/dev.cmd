@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 exit /b 1

set "THOR_DEV_COMPOSE=docker compose -f docker-compose.yml --env-file .local\dev-inicial\.env --profile storage"
set "THOR_DEV_SERVICES=minio backend frontend index_worker export_worker import_worker"

docker info >nul 2>&1
if errorlevel 1 goto docker_unavailable

if exist ".local\dev-inicial\.env" goto build
if not exist ".local" mkdir ".local"
if errorlevel 1 goto failed

echo Preparando a configuracao local de desenvolvimento...
docker run --rm --mount "type=bind,source=%cd%\backend,target=/app,readonly" --mount "type=bind,source=%cd%\.local,target=/config" --workdir /app python:3.12-slim python -m app.scripts.configurar_sistema gerar-config --ambiente dev --destino /config/dev-inicial
if errorlevel 1 goto failed

:build
echo Construindo as imagens de desenvolvimento...
%THOR_DEV_COMPOSE% config --quiet
if errorlevel 1 goto failed
%THOR_DEV_COMPOSE% build %THOR_DEV_SERVICES%
if errorlevel 1 goto failed

echo Verificando a configuracao de desenvolvimento...
%THOR_DEV_COMPOSE% run --rm --no-deps backend python -c "from app.core.config import settings; from app.scripts.configurar_sistema import validar_ambiente; validar_ambiente(settings, 'dev', local=True)"
if errorlevel 1 goto failed

echo Iniciando os containers...
%THOR_DEV_COMPOSE% up -d %THOR_DEV_SERVICES%
if errorlevel 1 goto failed

set "THOR_DEV_TRIES=0"
:wait_ready
%THOR_DEV_COMPOSE% exec -T backend python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2); urlopen('http://minio:9000/minio/health/live', timeout=2)" >nul 2>&1
if not errorlevel 1 goto initialize
set /a THOR_DEV_TRIES+=1 >nul
if %THOR_DEV_TRIES% GEQ 60 goto startup_timeout
%THOR_DEV_COMPOSE% exec -T backend python -c "import time; time.sleep(2)" >nul 2>&1
goto wait_ready

:initialize
echo Preparando o armazenamento e o administrador local...
%THOR_DEV_COMPOSE% exec -T backend python -m app.scripts.init_storage
if errorlevel 1 goto failed
%THOR_DEV_COMPOSE% exec -T backend python -m app.scripts.configurar_sistema administrador --ambiente dev --local --operador "Inicializacao local / dev.cmd" --confirmar
if errorlevel 1 goto failed
%THOR_DEV_COMPOSE% exec -T backend python -c "from app.core.config import settings; print('Acesse ' + settings.public_app_url.rstrip('/') + '/login e escolha Entrar em desenvolvimento.')"
if errorlevel 1 goto failed
popd
endlocal
exit /b 0

:docker_unavailable
echo Docker indisponivel. Inicie o Docker Desktop e tente novamente.
goto failed

:startup_timeout
echo O backend ou o MinIO nao ficaram prontos. Verifique os logs dos containers.
goto failed

:failed
echo Nao foi possivel concluir a inicializacao. Verifique o erro acima.
popd
endlocal
exit /b 1
