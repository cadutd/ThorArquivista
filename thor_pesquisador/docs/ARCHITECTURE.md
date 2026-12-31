# Arquitetura do sistema

- Revisão: 2026-12-31
- Evidência: árvore de trabalho de `thor_pesquisador`, sobre o commit `897d40174dad9381d58cea2f7559c861c4ae2d6c` do repositório compartilhado; inspeção estática, sem execução da aplicação. Complementação documental: revisão do commit `28e6c01abe097fbfc59fd3423c374d3f8569693a` e dos serviços de publicação, indexação e configuração, em 2026-12-31.

## Visão geral

Plataforma web com área administrativa e portal de consulta. A implementação atual organiza instrumentos com campos configuráveis, registros, imagens e publicação editorial. O escopo-alvo de descrição arquivística e difusão é definido em [GOALS.md](GOALS.md); a cobertura efetiva está em [PROJECT_STATE.md](PROJECT_STATE.md).

O navegador usa o frontend Next.js, que consome a API FastAPI. A API coordena persistência e autorização; processos separados executam indexação, importação, exportação e retenção. O armazenamento de acesso não constitui um repositório de preservação digital.

### Diagrama de componentes

Visão lógica da implementação atual (não representa topologia física de produção). As setas indicam comunicação funcional entre componentes; os workers compartilham a lógica e as configurações do backend.

```mermaid
flowchart TD
    U["Usuários internos e consulentes"] --> F["Frontend Next.js / React"]
    F -->|"API HTTP"| B["Backend FastAPI"]
    B -->|"Autenticação institucional"| G["CyberArk / gov.br"]
    B --> P[("PostgreSQL: controles e jobs")]
    B --> M[("MongoDB: registros e snapshots")]
    B --> R[("Redis: fila de indexação")]
    B --> S[("S3 / MinIO: objetos de acesso")]
    B --> I[("Meilisearch: índices derivados")]
    R --> W["Worker de indexação"]
    P -->|"Jobs de publicação e reindexação"| W
    M -->|"Registros e snapshots"| W
    W --> I
    P -->|"Estado dos jobs"| J["Workers de importação, exportação e retenção"]
    J --> P
    J --> M
    J --> S
```

Evidências: `docker-compose.yml`, `backend/app/worker.py`, `backend/app/services/indexacao_service.py`, `publicacao_service.py` e os serviços de importação, exportação e retenção. O diagrama descreve componentes observados, sem acrescentar os módulos arquivísticos pretendidos em GOALS.md. Redis atende mensagens de indexação; os jobs duráveis de publicação são consultados no SQL pelo worker, não dependem exclusivamente da fila Redis.

## Tecnologias e versões

Versões declaradas, sem confirmação dos runtimes instalados:

| Camada | Tecnologia | Evidência |
|---|---|---|
| Frontend | Next.js 15.5.28, React 19.0.1, TypeScript 5.7.2; Node 22 na imagem | `frontend/package.json`, `frontend/package-lock.json`, `frontend/Dockerfile` |
| API | Python 3.12 na imagem, FastAPI 0.143.3, Uvicorn 0.34.0, SQLAlchemy 2.0.36, Alembic 1.14.0 | `backend/Dockerfile`, `backend/requirements.txt` |
| Persistência e busca | PostgreSQL 16, MongoDB 7, Redis 7, Meilisearch v1.11 | `docker-compose.yml` |
| Objetos | S3 via boto3 1.43.108; MinIO no desenvolvimento | `backend/requirements.txt`, `deploy/dev/minio/Dockerfile` |
| Testes | pytest 9.0.3, Node test runner, Playwright 1.60.0 | manifests acima; `frontend/tests/` |

O backend fixa dependências diretas em requirements; isso não equivale a um lock completo de dependências transitivas.

## Estrutura e componentes

| Caminho | Responsabilidade | Interfaces/dependências |
|---|---|---|
| `frontend/app/`, `frontend/components/` | Rotas, formulários, administração e portal | `frontend/lib/api.ts`, API HTTP |
| `backend/app/main.py`, `api/v1/router.py` | Inicialização, middleware e montagem de rotas | FastAPI, prefixo `/api/v1` |
| `backend/app/api/v1/`, `schemas/` | Contratos e validação das entradas/saídas | Dependências de identidade, sessão SQL e serviços |
| `backend/app/services/` | Regras de registros, editorial, permissões e operação | SQLAlchemy, MongoDB, Redis, HTTP e S3 |
| `backend/app/models/`, `db/`, `backend/alembic/` | Entidades relacionais, conexões, índices e migrações | PostgreSQL e MongoDB |
| `backend/app/worker.py` | Indexação assíncrona | `services/indexacao_service.py`, Redis e Meilisearch |
| `backend/app/import_worker.py`, `export_worker.py`, `retention_worker.py` | Jobs de importação, exportação e retenção | Serviços correspondentes, estado durável e S3 conforme operação |
| `deploy/base/`, `deploy/overlays/dev/` | Manifests Kubernetes/OKD e overlay de desenvolvimento | Recursos, rotas, rede e workers |
| `scripts/`, `backend/app/tests/`, `frontend/tests/` | Validação e utilitários operacionais | Compose isolado, pytest, contratos e smoke E2E |

## Dados e armazenamento

PostgreSQL mantém instrumentos e seus campos, usuários, perfis/concessões, sessões, estado editorial, referências de imagens, configurações e jobs. Evidências: `models/instrumento.py`, `user.py`, `editorial.py`, `imagem.py`, `portal.py`, `conformidade.py` e `importacao_async.py`, sob `backend/app/`.

MongoDB contém os registros flexíveis canônicos em `instrumento_registros` e versões de publicação em `registro_snapshots`; os índices são assegurados na inicialização por `db/mongo.py`. Não confundir esses registros com os documentos derivados do Meilisearch. Redis atende a fila de indexação; jobs de importação assíncrona têm estado durável em PostgreSQL (`services/importacao_async_worker.py`).

S3 privado guarda imagens, capas e artefatos de importação/exportação. `services/armazenamento_service.py` centraliza acesso e URLs temporárias. Restrições relacionais, validação de campos e versões editoriais distribuem-se entre modelos e serviços; não foi comprovada atomicidade global entre SQL, MongoDB, índice e S3.

Para orientar decisões arquiteturais futuras, manter explícitos os limites de responsabilidade: SQL é a fonte de autoridade dos controles e ponteiros de publicação; MongoDB guarda o conteúdo dos registros e snapshots; Meilisearch é reconstruível a partir das fontes, não a base canônica; Redis é infraestrutura de mensagens, não registro de custódia; S3 guarda objetos e artefatos, com referências e autorização controladas pela aplicação. A motivação histórica da escolha dessas tecnologias não foi verificada e deverá ser registrada em DECISIONS.md somente com evidência.

Alembic versiona o esquema SQL; a revisão mais recente identificada é `20261230_000021_identidade_sistema.py`. Backups devem abranger SQL, MongoDB e objetos de forma consistente, conforme README. Recuperação, RPO e RTO permanecem pendentes de validação operacional.

## Interfaces e integrações

- API HTTP em `/api/v1`, com módulos de autenticação, instrumentos/registros, imagens, editorial, público, administração, importações, conformidade e configuração (`api/v1/router.py`).
- Autenticação gov.br intermediada pelo CyberArk: início, autorização, token e userinfo (`services/auth_service.py`, `api/v1/auth.py`). Integração institucional não foi exercitada nesta revisão.
- Importação CSV/JSON, incluindo processamento assíncrono; exportações CSV/JSON/pacote (`services/importacao_arquivo.py`, `importacao_async_worker.py`, `exportacao_service.py`). Não equivalem a intercâmbio arquivístico completo.
- Catálogo e configuração pública em `api/v1/publico.py`; consulta de registros e suas imagens exige `current_identity`. A existência de endpoints públicos não implica acesso anônimo a todo o acervo.
- Saúde em `/api/v1/health`; prontidão em `/api/v1/ready`, verificando SQL, revisão Alembic e MongoDB. Esta última não cobre todas as dependências. Métricas operacionais exigem usuário e permissão (`api/v1/health.py`).

## Fluxos críticos

1. **Cadastro e consulta interna:** identidade e permissão por operação/escopo → validação do schema do instrumento → registro canônico MongoDB e controles SQL → consulta paginada ou indexação. Referências: `api/v1/instrumentos.py`, `services/registro_service.py`, `permissao_service.py`, `indexacao_service.py`.
2. **Revisão e publicação:** ações editoriais → versão de schema e snapshots → projeção somente de campos autorizados → índice público por geração. `services/editorial_service.py` e `publicacao_service.py` separam o conteúdo publicado da edição corrente; a consulta revalida condições de publicação, restringindo exposição quando as referências não são válidas.
3. **Importação assíncrona:** upload privado → validação/mapeamento → job SQL → worker com leitura streaming, lotes e checkpoints → registros e acompanhamento do processamento. Falhas e retomada são tratadas pelo serviço de jobs; não há publicação automática (`services/importacao_async_service.py`, `importacao_async_worker.py`).
4. **Exportação e retenção:** solicitação autorizada → job acompanhado pelo worker → artefato temporário ou execução de política. Estados, cancelamento e repetição são tratados nos serviços; políticas de retenção incluem simulação e impedimentos (`services/exportacao_service.py`, `retencao_service.py`).

### Diagrama de fluxo editorial e publicação

Ações de instrumento e registro compartilham o fluxo de estados; a publicação do registro depende de schema do instrumento publicado e de conteúdo aprovado ainda válido. A projeção publicada não se confunde com o registro corrente em edição.

```mermaid
flowchart TD
    A["RASCUNHO"] -->|"enviar revisão"| B["EM_REVISAO"]
    B -->|"aprovar"| C["APROVADO"]
    B -->|"devolver com justificativa"| A
    C -->|"devolver com justificativa"| A
    C -->|"publicar com permissão e versão válidas"| D{"Objeto editorial"}
    D -->|"Instrumento"| E["SQL: schema versionado e ponteiro de publicação"]
    D -->|"Registro"| F["Validar schema publicado e assinatura da aprovação"]
    F --> G["MongoDB: snapshot de inserção única"]
    G --> H["SQL: ponteiro do snapshot e referências de imagens"]
    E --> I["PUBLICADO: nova geração pública e job SQL"]
    H --> I
    I --> J["Worker: projetar somente campos autorizados"]
    J --> K["Meilisearch: índice da geração"]
    K --> L{"Geração publicada = indexada?"}
    L -->|"Sim"| M["Busca de registros: sessão e visibilidade verificadas"]
    L -->|"Não"| N["Busca temporariamente indisponível: HTTP 503"]
    A -->|"arquivar com justificativa"| O["ARQUIVADO"]
    B -->|"arquivar com justificativa"| O
    C -->|"arquivar com justificativa"| O
    I -->|"arquivar com justificativa"| O
    O -->|"reabrir"| A
```

O arquivamento remove o ponteiro de publicação correspondente; arquivar ou reabrir invalida a geração pública e produz job de atualização. Snapshots MongoDB órfãos não são publicados sem o ponteiro SQL. A consulta direta dos detalhes lê o snapshot referenciado e revalida a elegibilidade e os campos autorizados; não depende de recuperar o registro corrente nem de consultar o índice. A busca exige geração indexada vigente. Falhas de indexação exigem tratamento e eventual reconciliação; o diagrama não implica atomicidade entre SQL, MongoDB e Meilisearch.

Evidências: `services/editorial_service.py` (TRANSICOES, transicionar, invalidar_publicacao), `services/publicacao_service.py` (publico, projecao, obter_registro, buscar, processar_pendente) e `services/indexacao_service.py` (run_worker_once), sob `backend/app/`.

## Segurança e operação

Autorização no backend por operação e escopo (`core/permissions.py`, `services/permissao_service.py`, `api/deps.py`); componentes de interface não substituem essas verificações. Sessões usam cookies HttpOnly/SameSite e configuração Secure; os tokens têm hash no armazenamento (`api/v1/auth.py`, `services/auth_service.py`).

`core/config.py` valida requisitos de homologação/produção, incluindo bloqueio de atalhos de autenticação, segredo de sessão e endpoints HTTPS do provedor; produção exige cookie seguro e URLs públicas HTTPS. `core/security.py` aplica controles de origem, limites de requisição e cabeçalhos; `core/observability.py` e `services/auditoria_service.py` apoiam logs, métricas e rastreabilidade. A eficácia em múltiplas réplicas e sob carga precisa de homologação.

Compose fornece ambiente local; manifests de implantação não comprovam rollout. Instruções e cuidados de ambiente estão em [DEVELOPMENT.md](DEVELOPMENT.md). A licença declarada do frontend é AGPL-3.0-or-later; consultar também `LICENSE` e `NOTICE.md` para distribuição e créditos.

## Escopo operacional prioritário

A primeira entrada em produção abrange o portal, a gestão de instrumentos e registros, a importação de registros, a configuração geral e usuários/permissões/acesso. A homologação deverá percorrer frontend, API, persistência, armazenamento, índices, autenticação e workers envolvidos, incluindo falhas e recuperação, sem pressupor que todos os componentes estejam operacionais.

Em especial, a importação existente (CSV/JSON, prévia, mapeamento e processamento assíncrono conforme PROJECT_STATE.md) deve ser validada como fluxo crítico próprio: autorização do instrumento de destino, regras do schema, execução e estado do job, conciliação de registros, retomada e separação entre edição e publicação. Não presumir atomicidade distribuída, reversão integral ou entrega exatamente uma vez; verificar os contratos existentes e corrigir riscos impeditivos antes da liberação. Os critérios ficam em [plans/PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md).

## Restrições e decisões

Preservar separação entre registro canônico, versão editorial e índice derivado. A arquitetura descrita foi observada no código; suas justificativas históricas não foram reconstruídas. [DECISIONS.md](DECISIONS.md) consolida as diretrizes confirmadas documentalmente e as escolhas observadas, cuja ratificação permanece pendente. O modelo futuro e as validações estão propostos em [TASKS.md](TASKS.md), sem compromisso aprovado.

## Lacunas

Pendentes: topologia institucional efetiva; versões instaladas; contrato homologado do CyberArk; gestão operacional de segredos; atomicidade/recuperação entre armazenamentos; backups e restauração atuais; capacidade, disponibilidade e acessibilidade. As lacunas funcionais em relação a GOALS.md estão concentradas em PROJECT_STATE.md. O modelo conceitual de fundos, coleções, unidades de descrição, instrumentos de pesquisa, registros catalográficos, autoridades, vocabulários e objetos digitais deverá ser especificado e aprovado na TASK-001, com mapeamento da estrutura existente e avaliação de compatibilidade e migração antes de mudanças de persistência. A TASK-005 detalha os instrumentos como produtos intelectuais. O modelo futuro não representa uma estrutura já implementada; a implementação de novos módulos deverá aguardar a liberação e estabilização inicial da versão existente (P0 em TASKS.md), salvo autorização expressa.
