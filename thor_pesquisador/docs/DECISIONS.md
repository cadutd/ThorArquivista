# Registro de decisões arquiteturais

- Atualização: 2026-12-31 — consolidação TDS, etapas 3 e 4.
- Fontes: [GOALS.md](GOALS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [PROJECT_STATE.md](PROJECT_STATE.md) e [README](../README.md).

“Confirmada documentalmente” indica diretriz expressa nas fontes; “observada” registra a implementação, com ratificação arquitetural pendente. A data é a do registro, não a data histórica da escolha. Não foram identificadas evidências de alternativas anteriormente avaliadas nem justificativas históricas; não são reconstruídas aqui. Consequências abaixo são implicações atuais, não motivos atribuídos aos autores. Os caminhos técnicos são relativos à raiz do projeto.

## DEC-001 — Arquitetura tecnológica web

- Situação: observada; ratificação pendente.
- Contexto e escolha: frontend Next.js/React/TypeScript consome API FastAPI/Python; serviços do backend concentram regras e integrações, com workers separados.
- Evidências: ARCHITECTURE.md, Tecnologias e Estrutura; `frontend/package.json`, `backend/requirements.txt`, `docker-compose.yml`.
- Consequências: preservar contratos HTTP e separação de responsabilidades; builds e operação abrangem frontend, API e workers. Preservação da arquitetura existente é diretriz expressa em [AGENTS.md](../AGENTS.md).

## DEC-002 — PostgreSQL e MongoDB

- Situação: observada; ratificação pendente.
- Contexto e escolha: PostgreSQL mantém instrumentos, campos, usuários, permissões, sessões, controles editoriais, referências e jobs; MongoDB mantém registros flexíveis canônicos e snapshots de publicação.
- Evidências: ARCHITECTURE.md, Dados e armazenamento; `backend/app/models/`, `backend/app/db/mongo.py`; README, apresentação.
- Consequências: migrações SQL e índices Mongo têm ciclos distintos; recuperação requer consistência entre bases. Atomicidade global não comprovada: validar integridade, falhas de importação e recuperação em P0 (TASK-021, TASK-026, TASK-031.02); revalidar capacidades futuras em TASK-016.

## DEC-003 — Registros canônicos, versões publicadas e índices derivados

- Situação: mecanismo observado; separação editorial confirmada documentalmente por GOALS.md, OE-06 e CS-07.
- Contexto e escolha: edição corrente separada de snapshots MongoDB; controles e ponteiros SQL determinam publicação; Meilisearch guarda projeções reconstruíveis, não registros canônicos.
- Evidências: ARCHITECTURE.md, Dados e Fluxos críticos; `backend/app/services/editorial_service.py`, `publicacao_service.py`, `indexacao_service.py`; README, Busca avançada.
- Consequências: editar não equivale a publicar. Busca publicada exige geração vigente e pode retornar 503 durante defasagem; detalhes leem snapshot elegível. Reconciliação não deve presumir transação distribuída.

## DEC-004 — Indexação e processamento assíncronos

- Situação: observada; ratificação pendente.
- Contexto e escolha: Redis transporta eventos de indexação; worker atualiza Meilisearch. Jobs de publicação e reindexação têm controles SQL; importação, exportação e retenção usam processos próprios e estado durável conforme serviço.
- Evidências: ARCHITECTURE.md, componentes e fluxos; `backend/app/worker.py`, `import_worker.py`, `export_worker.py`, `retention_worker.py`, serviços correspondentes e Compose.
- Consequências: monitorar workers, erros, checkpoints e defasagem. Redis não substitui estado durável; não se declara entrega exatamente uma vez nem recuperação operacional homologada. Validar checkpoints, retomada, conciliação de importação e disponibilidade dos workers em P0 (TASK-026, TASK-031.02, TASK-032.02); revalidar expansão em TASK-016.

## DEC-005 — Objetos digitais em armazenamento privado S3

- Situação: mecanismo observado; limite de atuação confirmado em GOALS.md, Fora do escopo.
- Contexto e escolha: S3 guarda imagens, capas e artefatos; MinIO é opção local. Referências e autorização ficam na aplicação; uploads não têm armazenamento final no filesystem do pod. A plataforma não substitui RDC-Arq.
- Evidências: ARCHITECTURE.md, Dados; README, Armazenamento local e Acesso; `backend/app/services/armazenamento_service.py` e Compose.
- Consequências: bucket privado, autorização do conteúdo e backup de objetos integram operação. Referências externas dependem do provedor. Ampliação de formatos e integração preservacional em TASK-011.

## DEC-006 — Autenticação e autorização

- Situação: política vigente confirmada em GOALS.md; mecanismos observados, integração real pendente.
- Contexto e escolha: gov.br via CyberArk, sessões por cookie e RBAC efetivo no backend, por operação e concessão global ou por instrumento. Descoberta de instrumentos elegíveis é anônima; consulta de registros e imagens exige identidade e elegibilidade. Publicação não dispensa autorização.
- Evidências: GOALS.md, Política de acesso; README, Permissões e Sessão; `backend/app/services/auth_service.py`, `permissao_service.py`, `backend/app/api/v1/publico.py`; ARCHITECTURE.md, Segurança.
- Consequências: interface não substitui proteção da API; atalhos dev/test não são configuração institucional. Homologar política vigente, integração real CyberArk/gov.br, revogação e proteção dos canais em P0 (TASK-020, TASK-028, TASK-029 e TASK-032). Consulta anônima ampliada depende de decisão institucional futura (TASK-010); revalidação da integração ampliada em TASK-015.

## DEC-007 — Fluxo editorial e versionamento

- Situação: separação entre elaboração e publicação confirmada por OE-06; estados e mecanismo observados.
- Contexto e escolha: RASCUNHO → EM_REVISAO → APROVADO → PUBLICADO, com devolução, arquivamento e reabertura autorizados. Publicação versiona schema do instrumento e snapshots dos registros; aprovação e referências precisam continuar válidas.
- Evidências: `backend/app/services/editorial_service.py`, tabela `TRANSICOES`; `publicacao_service.py`; diagrama e ressalvas em ARCHITECTURE.md.
- Consequências: preservar versão aprovada durante revisões; invalidar projeções conforme ações editoriais. Isso não comprova geração de guias/inventários consolidados como produtos intelectuais (TASK-005 a TASK-007).

## DEC-008 — Implantação containerizada

- Situação: observada nos arquivos; implantação institucional não comprovada.
- Contexto e escolha: Compose local e testes isolados; manifests Kubernetes/OKD e overlay dev disponíveis. Configuração, segredos e URL incorporada no frontend variam por ambiente.
- Evidências: [DEVELOPMENT.md](DEVELOPMENT.md), README, arquivos Compose, `deploy/base/`, `deploy/overlays/dev/`, `dev.cmd`, `dev.sh`.
- Consequências: manifests não equivalem a rollout; TLS, segredos, migrações, restauração, disponibilidade das dependências e capacidade precisam de homologação P0 (TASK-027 a TASK-029, TASK-031, TASK-032.01 e TASK-032.02), incluindo múltiplas réplicas se adotadas na topologia inicial; TASK-015 a TASK-017 revalidam a expansão.

## DEC-009 — Software livre e licenciamento

- Situação: confirmada documentalmente.
- Contexto e decisão: manter GNU AGPL-3.0-or-later e créditos existentes, conforme RE-01.
- Evidências: GOALS.md, RE-01; README, Licença; [NOTICE.md](../NOTICE.md) e [LICENSE](../LICENSE).
- Consequências: observar condições da licença na distribuição e operação de versões modificadas em rede, preservando avisos e disponibilização do código correspondente nos termos aplicáveis. Não há avaliação histórica de outras licenças registrada aqui.

## DEC-010 — Estabilização e primeira entrada em produção antes da expansão

- Situação: diretriz estratégica confirmada pelo responsável em 2026-12-31; aceite técnico e autorização de implantação pendentes.
- Contexto e decisão: priorizar a homologação e correção das capacidades existentes, incluindo portal, instrumentos, registros, importação de registros, configuração geral e usuários/permissões/acesso, com segurança e operação verificadas. Separar a primeira versão operacional da substituição integral dos sistemas legados.
- Alternativa: prosseguir com a expansão funcional antes da liberação inicial; postergada a fim de reduzir riscos de regressão e concentrar esforço em capacidade já implementada.
- Consequências: P0 inclui diagnóstico, homologação, correções, testes integrados, segurança, desempenho, recuperação, ambiente e autorização explícita de implantação. P1 a P3 ficam para o ciclo de expansão, salvo autorização expressa. Preservar a política de acesso vigente e a arquitetura aprovada, sem converter lacunas futuras em requisitos automáticos da primeira versão.
- Evidências e critérios: [GOALS.md](GOALS.md), [TASKS.md](TASKS.md), [PLANS.md](PLANS.md) e [plans/PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md). A decisão não constitui certificação de segurança nem homologação.

## Validações pendentes

Ratificar as escolhas observadas DEC-001 a DEC-008 sem atribuir retrospectivamente aprovação; definir modelo multinível, autoridades, vocabulários e instrumentos intelectuais antes de alterar persistência (TASK-001 a TASK-007). Na primeira versão, homologar acesso e integração institucional (TASK-020, TASK-028, TASK-029 e TASK-032), consistência, importação e recuperação (TASK-021, TASK-026 e TASK-031.02), regressão e capacidade (TASK-022, TASK-030 e TASK-031.01), operação e liberação (TASK-032 e TASK-033). TASK-010 e TASK-015 a TASK-017 permanecem para revalidação das capacidades futuras. O ciclo P0 (TASK-020 a TASK-033) deve anteceder a implementação de novos módulos, salvo autorização expressa; a homologação inicial do escopo existente não substitui a homologação das capacidades futuras. As tarefas permanecem propostas em [TASKS.md](TASKS.md); a revisão de prioridades não implica ratificação das decisões observadas.
