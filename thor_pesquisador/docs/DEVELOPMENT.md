# Ambiente de desenvolvimento

## Requisitos

Referência: inspeção estática em 2026-12-31. Stack e responsabilidades em [ARCHITECTURE.md](ARCHITECTURE.md).

- Docker Engine/Desktop com Compose v2 para o ambiente containerizado; versão mínima exata não estabelecida pelos arquivos consultados.
- Windows: `dev.cmd` pode ser executado pelo PowerShell ou Prompt de Comando; PowerShell é necessário para `scripts/run-tests-with-reports.ps1`. `dev.sh` fornece entrada para shell Unix. Compatibilidade de cada versão de SO não foi testada nesta revisão.
- Para execução fora de containers: Python 3.12 e Node 22, conforme Dockerfiles; npm e dependências dos manifests. Versões instaladas no computador não verificadas.
- PostgreSQL, MongoDB, Redis, Meilisearch e S3/MinIO para os fluxos que dependem desses serviços. A composição local e as imagens estão em `docker-compose.yml`.

## Instalação e configuração

Execute os comandos na raiz de `thor_pesquisador`, salvo indicação. Os comandos abaixo foram conferidos nos arquivos, mas não executados nesta tarefa.

O procedimento assistido existente é `.\dev.cmd` no Windows ou `./dev.sh` em shell Unix. Consulte [configuração inicial](configuracao_inicial.md) e README antes de escolher parâmetros. Esses scripts vão além de construir imagens e podem configurar/inicializar o ambiente.

### Seleção explícita do ambiente Compose

Use os mesmos arquivos Compose, perfis e arquivos de configuração empregados na inicialização para todos os comandos de operação, incluindo `config`, `up`, `exec`, `logs`, `build` e `stop`. O Compose não carrega automaticamente arquivos de `.local/`; o `.env` da raiz e as variáveis do processo podem influenciar a resolução. Não reutilize credenciais entre ambientes.

| Ambiente | Arquivos e procedimentos |
|---|---|
| Desenvolvimento local HTTP | `docker-compose.yml`, `--env-file .local/dev-inicial/.env`, `--profile storage`; gerados/usados por `dev.cmd` e `dev.sh` |
| Desenvolvimento local HTTPS | `-f docker-compose.yml -f docker-compose.govbr-local.yml`, nessa ordem; `--env-file .local/dev-inicial/.env` quando essa for a configuração usada, e `--profile storage` para MinIO. Segredo em `.secrets/govbr_client_secret.txt`, conforme [govbr_local.md](govbr_local.md); não substituir pelo cenário HTTP |
| Testes | `docker-compose.test.yml`, configuração de serviços e bancos de teste isolados; não carregar o env de desenvolvimento ou homologação |
| Homologação e produção | Gerar configurações próprias conforme [configuração inicial](configuracao_inicial.md) e README; em Compose, usar `-f docker-compose.yml` e carregar `config.env`, `secrets.env`, `frontend.env` nessa ordem, no diretório do ambiente real; para OKD, usar overlay, ConfigMap e Secret próprios |

Exemplo somente para um novo ambiente de desenvolvimento local. O procedimento assistido é preferencial; a alternativa manual requer runtime e utilitário de configuração disponíveis no host, arquivo de ambiente gerado e validação de que `APP_ENV=dev` e os destinos são exclusivamente locais.

```powershell
cd backend
python -m app.scripts.configurar_sistema gerar-config --ambiente dev --destino ../.local/dev-inicial
cd ..
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage config --quiet
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage up -d --build minio backend frontend index_worker export_worker import_worker
# Após o backend e MinIO iniciarem:
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage exec backend python -m app.scripts.init_storage
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage exec backend python -m app.scripts.configurar_sistema administrador --ambiente dev --local --operador "Operador local / DEV-001" --confirmar
```

O perfil `storage` inclui MinIO; `init_storage` inicializa o armazenamento configurado. O backend aplica Alembic antes de iniciar o Uvicorn. O bootstrap do administrador local é uma operação explícita para desenvolvimento, não um procedimento de homologação/produção. Não execute seeds indiscriminadamente. Para ambiente institucional, consulte README e o guia; use configurações, credenciais e identidade reais, sem atalhos dev. O comando assistido dispensa Python no host e valida a configuração antes de subir os serviços.

Exemplo de validação do cenário HTTPS local já configurado (não inicia serviços):

```powershell
docker compose -f docker-compose.yml -f docker-compose.govbr-local.yml --env-file .local/dev-inicial/.env --profile storage config --quiet
```

Preservar esses dois arquivos também em `build`, `up`, `exec` e `logs`; o overlay define proxy Caddy, origem HTTPS e montagem do segredo. A preparação do certificado e o cadastro do callback estão em [govbr_local.md](govbr_local.md).

Exemplo de **validação** da configuração de homologação já gerada (não inicia serviços):

```powershell
docker compose -f docker-compose.yml `
  --env-file .local/config-homolog/config.env `
  --env-file .local/config-homolog/secrets.env `
  --env-file .local/config-homolog/frontend.env `
  config --quiet
```

Para os demais comandos nesse ambiente, preservar exatamente os mesmos parâmetros e arquivos. Para produção, identificar o diretório e a configuração efetivamente aprovados; não usar os arquivos de homologação como substitutos. Não publicar a saída expandida de `config`, que pode conter segredos.

Para configuração personalizada, usar o gerador `python -m app.scripts.configurar_sistema` e os exemplos descritos no guia. `.env.example` é referência parcial de autenticação e URLs; `backend/app/core/config.py` e `docker-compose.yml` contêm outras opções. Não copiar valores locais como credenciais de produção.

## Variáveis de ambiente

Os nomes abaixo são os usados no Compose/configuração externa; Settings também é configurado com nomes em minúsculas pelo Compose. “Obrigatória” indica necessidade funcional, mesmo quando existe default local. Ao executar fora de containers, substituir os hosts de serviço por endereços acessíveis ao processo.

| Nome | Finalidade | Obrigatória? |
|---|---|---|
| `APP_ENV` | Selecionar dev/test/homolog/prod e validações | Definir explicitamente fora do desenvolvimento padrão |
| `DATABASE_URL` | Conexão PostgreSQL | Sim; default apenas local |
| `MONGODB_URL`, `MONGODB_DATABASE` | Conexão e banco de registros/snapshots | Sim; defaults locais |
| `REDIS_URL`, `INDEXACAO_QUEUE_NAME` | Fila de indexação | Para indexação assíncrona |
| `MEILISEARCH_URL`, `MEILISEARCH_API_KEY` | Serviço e credencial de busca | Para busca indexada |
| `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_REGION` | Destino do armazenamento | Para imagens e artefatos; endpoint conforme provedor |
| `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_FORCE_PATH_STYLE` | Acesso e compatibilidade S3 | Conforme armazenamento configurado |
| `PUBLIC_APP_URL`, `CORS_ORIGINS` | URL pública e origens aceitas; origens em lista JSON | Ajustar ao ambiente |
| `NEXT_PUBLIC_API_BASE_URL` | URL da API acessível pelo navegador | Sim; incorporada no build frontend |
| `APP_SESSION_SECRET`, `SESSION_COOKIE_SECURE` | Proteção da sessão e cookie HTTPS | Segredo adequado em homolog/prod; Secure obrigatório em prod |
| `GOVBR_AUTHENTICATION_URL`, `GOVBR_AUTHORIZE_URL`, `GOVBR_TOKEN_URL`, `GOVBR_USERINFO_URL` | Endpoints CyberArk | Para autenticação institucional |
| `GOVBR_APPKEY`, `GOVBR_CUSTOMER_ID`, `GOVBR_USERNAME`, `GOVBR_CLIENT_ID` | Identificação da integração | Homolog/prod |
| `GOVBR_CLIENT_SECRET_FILE` ou `GOVBR_CLIENT_SECRET` | Segredo do cliente; arquivo tem precedência | Homolog/prod; montagem/repasse conforme guia |
| `GOVBR_REDIRECT_URI` | Callback registrado no provedor | Para login institucional |
| `GOVBR_DEV_LOGIN`, `DEV_ADMIN_ENABLED`, `AUTH_DISABLED_FOR_TESTS` | Atalhos controlados de dev/test | Não; devem estar desativados em homolog/prod |
| `IMPORTACAO_MAX_BYTES`, `IMPORTACAO_MAX_REGISTROS`, `IMPORTACAO_BATCH_SIZE`, `IMPORTACAO_RETENCAO_DIAS` | Limites e retenção da importação | Não; há defaults e limites em Settings |
| `JOBS_LEASE_SEGUNDOS`, `JOBS_POLL_SEGUNDOS` | Reserva e polling de jobs | Não; defaults em Settings |

Nunca registre segredos reais. Nem toda opção de Settings é repassada automaticamente pelo Compose; conferir seu bloco `environment` ao configurar novos valores. Evitar divulgar a saída expandida de `docker compose config`, pois pode conter segredos; usar `config --quiet` para validação estrutural.

## Execução e testes

Ambiente local padrão: frontend em `http://localhost:3000`, API em `http://localhost:8000/api/v1`. `/health` confirma resposta da API; `/ready` verifica SQL, revisão Alembic e MongoDB. Portas podem ser alteradas no Compose.

### Rotina rápida de operação local (PowerShell)

Na raiz de `thor_pesquisador`, com o Docker Desktop iniciado e a configuração local correta:

```powershell
.\dev.cmd
# Depois da inicialização, abrir http://localhost:3000/login
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage ps
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage logs --tail 100 backend
# Para interromper sem remover volumes:
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage stop
```

Use `logs --tail 100 index_worker` (com os mesmos parâmetros Compose) para investigar indexação; consulte o serviço pertinente para os demais jobs. `stop` preserva os containers e volumes; não usar `down -v` como rotina.

### Execução nativa

Para desenvolvimento nativo do frontend, dentro de `frontend/`:

```powershell
npm ci
npm run dev
```

Para API nativa, em ambiente Python isolado, dentro de `backend/`:

```powershell
python -m pip install -r requirements.txt
alembic -c alembic.ini upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Configurar conexões antes da migração e da inicialização; serviços auxiliares e workers continuam necessários conforme o fluxo. Os comandos nativos são derivados dos manifests/Dockerfiles e não foram ensaiados nesta tarefa.

Testes funcionais backend limpam dados e exigem PostgreSQL e MongoDB exclusivos com nomes terminados em `_test` (`backend/app/tests/functional/conftest.py`). Não apontar testes aos bancos operacionais.

### Testes direcionados e suíte

Os comandos de teste utilizam exclusivamente `docker-compose.test.yml`; ele define as configurações e serviços de teste. Não reutilizar arquivos `.env` de ambientes operacionais; conferir isolamento dos bancos e as variáveis do processo antes de iniciar. Se o worker de indexação E2E estiver em execução, interrompê-lo no ambiente de teste antes do pytest (o script de suíte também o faz).

Exemplo direcionado, após preparar o Compose de testes:

```powershell
docker compose -f docker-compose.test.yml up -d --build backend storage_init
docker compose -f docker-compose.test.yml exec -T backend python -m pytest -q -p no:cacheprovider app/tests/functional/test_instrumentos_portal.py
```

Para a suíte backend e contratos frontend com relatórios, na raiz:

```powershell
.\scripts\run-tests-with-reports.ps1
```

O script usa `docker-compose.test.yml`, interrompe o worker de indexação de teste durante pytest e gera JUnit e resumos em `test-reports/`. Ele não representa execução de todos os smoke E2E. Verificar recursos locais antes de iniciar a stack.

Dentro de `frontend/`, `npm run test:functional` executa contratos pelo Node test runner; `npm run typecheck` verifica TypeScript. Smoke E2E estão em `frontend/tests/e2e/`, com scripts nomeados no package.json para imagens, registros/busca e editorial. Exigem stack adequada e dados sintéticos autorizados; conferir cada cenário antes de executar. Integração institucional não deve ser confundida com login simulado.

## Banco de dados e migrações

Conferir estado antes de alterar um ambiente existente. Exemplo somente para a stack de desenvolvimento local gerada:

```powershell
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage exec backend alembic -c alembic.ini current
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage exec backend alembic -c alembic.ini heads
```

Em outros ambientes, usar os arquivos e parâmetros da inicialização correspondente; confirmar a identidade do banco destino antes de aplicar qualquer migração.

O arquivo mais recente identificado é `backend/alembic/versions/20261230_000021_identidade_sistema.py`; confirmar o head efetivo pelos comandos acima. Referências antigas a head nos históricos do README não são o estado do banco atual.

Antes de `alembic -c alembic.ini upgrade head`, preparar backup consistente de PostgreSQL, MongoDB e objetos e registrar revisão/imagens. Não presumir que downgrade seja reversível com dados existentes. Índices MongoDB são assegurados pela aplicação, fora do versionamento SQL. Seeds são utilitários explícitos para dev/test e podem modificar dados; não são requisito geral de inicialização. Procedimentos de restauração e continuidade têm referência em `scripts/testar_continuidade.ps1` e README, sem ensaio nesta revisão.

## Build e publicação

Exemplo de build para desenvolvimento local:

```powershell
docker compose -f docker-compose.yml --env-file .local/dev-inicial/.env --profile storage build backend frontend
```

Build não inicializa os serviços. Para outros ambientes, utilizar as configurações correspondentes, especialmente a URL pública incorporada no frontend.

No frontend, `npm run build` produz o build Next.js, e `npm run start` inicia o servidor nativo. O Dockerfile usa saída standalone e usuário sem privilégios. Alterar `NEXT_PUBLIC_API_BASE_URL` requer reconstrução do frontend.

`deploy/base/` e `deploy/overlays/dev/` contêm manifests Kubernetes/OKD; o README descreve implantação e configuração institucional. Imagens, secrets, rotas, TLS, backups e migrações devem ser preparados para o ambiente de destino. Nenhuma publicação ou rollout foi realizado nesta tarefa.

## Solução de problemas

| Sintoma | Verificação e ação |
|---|---|
| `/ready` retorna 503 | Verificar conectividade SQL/Mongo e revisão Alembic; não concluir que Redis/S3/Meilisearch estejam saudáveis apenas pelo readiness |
| API recusa iniciar em homolog/prod | Conferir validações de `core/config.py`: atalhos desligados, segredo, endpoints/credenciais e HTTPS; não remover validações |
| Busca publicada não acompanha alterações | Conferir worker e gerações de indexação; publicação é distinta de edição. Utilitário explícito: `app.scripts.reindexar_instrumentos`; avaliar escopo antes de executar |
| Imagens/artefatos indisponíveis | Conferir bucket privado, endpoint e credenciais; inicialização de MinIO por `app.scripts.init_storage` no ambiente correto |
| Navegador consulta URL antiga | Conferir variável pública usada no build e reconstruir frontend |
| Teste backend recusa banco | Usar Compose isolado e nomes `_test`; não contornar a fixture de proteção |
| Callback ou sessão falha | Conferir callback registrado, URL pública, origens, HTTPS e cookies; consultar `docs/govbr_local.md` para cenário local |

São orientações derivadas do código/configuração; não constituem falhas reproduzidas nesta revisão.

## Homologação e liberação operacional

O procedimento prioritário é validar o candidato atual em ambiente isolado e representativo de produção. Consultar [plans/PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md) apenas para o domínio ou controle em execução.

- Fixar commit, versões das imagens, configuração e conjunto de dados sintéticos de teste; registrar comandos, resultados, falhas e evidências sanitizadas. Não reaproveitar resultados históricos como comprovação do candidato.
- Executar testes dos seis domínios críticos, incluindo importação de registros CSV/JSON (formatos confirmados na implementação), prévia, mapeamento, validação e processamento assíncrono. Testar erros, autorização, recuperação e conciliação; usar bases isoladas e nomes de teste exigidos pela fixture.
- Validar a integração real de autenticação em homologação autorizada, sem atalhos dev/test; verificar controles de segurança, dependências, exposição de dados, configuração, desempenho e monitoramento.
- Ensaiar backup/restauração coerentes e reversão de implantação em ambiente isolado, incluindo migrações e integridade de referências; não presumir downgrade seguro.
- Preparar candidato reproduzível e checklist de liberação; não executar implantação em produção sem aceite explícito do responsável. Após autorização, realizar implantação controlada, smoke tests não destrutivos, monitoramento e reversão se os critérios aprovados não forem satisfeitos.

Não executar testes destrutivos, varreduras invasivas ou carga em produção; não publicar segredos, dados pessoais ou resultados que os exponham. A primeira liberação não exige implementar o escopo estratégico futuro.

## Verificação

Em 2026-12-31 foi feita inspeção estática dos manifests, Compose, Dockerfiles, scripts e componentes descritos. Os comandos apresentados foram conferidos quanto à existência dos serviços, módulos e scripts; sua execução permanece pendente. Não foram iniciados serviços, instaladas dependências ou executados testes funcionais, E2E, builds, migrações ou chamadas pagas. A revisão complementar conferiu os parâmetros de `dev.cmd`, README, `docs/configuracao_inicial.md`, os dois arquivos Compose e `scripts/run-tests-with-reports.ps1`, sem executá-los. A validação documental e suas limitações estão em [PROJECT_STATE.md](PROJECT_STATE.md).

