# Estado atual do projeto

- Atualização: 2026-12-31
- Versão/commit de referência: `897d40174dad9381d58cea2f7559c861c4ae2d6c`, base do repositório compartilhado; documentação refere-se à árvore de trabalho inspecionada, não a uma release homologada.
- Responsável pela atualização: Codex, na documentação técnica inicial; revisão complementar documental em 2026-12-31, sobre o commit `28e6c01abe097fbfc59fd3423c374d3f8569693a`, conforme solicitação do responsável pelo projeto.

## Resumo

Existe uma implementação de catalogação configurável, administração, publicação editorial e portal, com serviços assíncronos e testes no repositório. Isso representa uma base parcial para o produto mais amplo definido em [GOALS.md](GOALS.md), sem comprovar substituição funcional dos sistemas institucionais. Arquitetura em [ARCHITECTURE.md](ARCHITECTURE.md); preparação e comandos em [DEVELOPMENT.md](DEVELOPMENT.md).

Nesta fotografia, “implementada” significa presença de código e interfaces correspondentes na análise estática; não significa aprovação dos testes ou homologação. “Parcial” indica cobertura de apenas parte do objetivo. “Não identificada” significa que não foi encontrada implementação na estrutura e componentes examinados, sujeita à validação dos responsáveis. Essa classificação não comprova inexistência no repositório nem equivale a reprovação em teste. Quando uma capacidade não foi demonstrada de ponta a ponta, usa-se “cobertura não comprovada”; quando existe mas falta aceite, usa-se “pendente de homologação”.

## Prontidão para a primeira entrada em produção

A prioridade imediata é a homologação do escopo existente. A matriz abaixo usa as evidências estáticas já documentadas; os resultados de execução ainda são desconhecidos. O commit de referência da documentação não é um candidato homologado de produção.

| Domínio crítico | Evidência existente (não executada nesta revisão) | Tarefa | Situação |
|---|---|---|---|
| Portal | API público, portal-home/portal-records, testes de portal | TASK-023 | Pendente de homologação |
| Instrumentos | Modelos e formulários configuráveis, CRUD e fluxo editorial | TASK-024 | Pendente de homologação |
| Registros | Serviço de registros, formulários, imagens e publicação | TASK-025 | Pendente de homologação |
| Importação de registros | Importação CSV/JSON, prévia, mapeamento, workers e testes de importação | TASK-026 | Pendente de homologação |
| Configuração geral | API de configuração, identidade e bootstrap | TASK-027 | Pendente de homologação |
| Usuários, permissões e acesso | Serviços de usuários, concessões, sessões e integração CyberArk/gov.br | TASK-028 | Pendente de homologação |
| Segurança e operação transversal | Controles, manifests, scripts e testes já descritos; sem ensaio de produção | TASK-020 a TASK-022, TASK-029 a TASK-033 | Não comprovada |

O registro dos cenários e critérios está em [plans/PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md). Nenhuma das seis homologações foi concluída nesta atualização. A autorização de implantação está pendente. A validação integrada da documentação (etapa 5 do TDS) está registrada em [TRACEABILITY.md](TRACEABILITY.md); não representa execução ou aceite das tarefas P0.

## Funcionalidades implementadas

| Capacidade observada | Evidência de implementação | Referência de testes existentes, não executados |
|---|---|---|
| Instrumentos e campos configuráveis; registros com validação e consulta paginada | `backend/app/models/instrumento.py`, `services/registro_service.py`, `api/v1/instrumentos.py`; `frontend/components/instrumento-form.tsx`, `registro-form.tsx` | `backend/app/tests/functional/test_crud_instrumentos_registros.py`, `test_registros_crud_consulta.py` |
| Fluxo editorial, snapshots e separação do conteúdo publicado | `backend/app/services/editorial_service.py`, `publicacao_service.py`, `models/editorial.py` | `backend/app/tests/functional/test_editorial.py` |
| Portal institucional, catálogo, pesquisa de registros publicados e facetas | `backend/app/api/v1/publico.py`, `services/portal_service.py`, `publicacao_service.py`; `frontend/components/portal-home.tsx`, `portal-records.tsx` | `backend/app/tests/functional/test_portal.py`, `test_instrumentos_portal.py` |
| Imagens, capas, armazenamento privado e projeções de acesso | `backend/app/services/imagem_service.py`, `capa_instrumento_service.py`, `armazenamento_service.py` | `backend/app/tests/functional/test_imagens.py` |
| Importação CSV/JSON, prévia/mapeamento e processamento assíncrono | `backend/app/services/importacao_service.py`, `importacao_async_service.py`, `importacao_async_worker.py`; `frontend/components/importacao-mapeamento.tsx` | `backend/app/tests/functional/test_importacoes.py`, `test_importacoes_assincronas.py` |
| Usuários, perfis e concessões por operação/escopo | `backend/app/services/usuario_service.py`, `permissao_service.py`, `acesso_service.py`; `frontend/components/usuario-acessos.tsx` | `backend/app/tests/functional/test_usuarios.py`, `test_permissoes_crud.py`, `test_concessoes_independentes.py` |
| Auditoria, exportações, relatórios, retenção e recuperação de jobs | `backend/app/services/auditoria_service.py`, `exportacao_service.py`, `relatorio_service.py`, `retencao_service.py` | `backend/app/tests/functional/test_conformidade.py`, `test_conformidade_recuperacao.py` |
| Configuração de identidade e bootstrap administrativo | `backend/app/api/v1/configuracao.py`, `backend/app/scripts/configurar_sistema.py`, `frontend/components/system-branding.tsx` | `backend/app/tests/functional/test_configuracao_sistema.py`, `test_bootstrap_inicial.py` |

Os caminhos abreviados `services/`, `models/` e `scripts/` na tabela pertencem a `backend/app/`. Código de autenticação CyberArk/gov.br existe em `backend/app/services/auth_service.py` e `api/v1/auth.py`; a integração real permanece pendente de homologação. Catálogo anônimo não significa registros anônimos: `publico.py` exige identidade para busca/detalhes de registros e suas imagens.

## Em desenvolvimento

Não há tarefa ativa verificável com ID aprovado: [TASKS.md](TASKS.md) registra propostas com IDs estáveis, prioridades sugeridas e aprovação pendente. Não foi inferida atividade de desenvolvimento a partir de nomes de arquivos ou históricos. A cobertura parcial dos objetivos, independentemente de haver trabalho ativo, é:

| Objetivos de GOALS.md | Situação e limite observado |
|---|---|
| OE-02 e OE-04 — configuração e catalogação/importação | Parcial: campos, validação, CRUD e importação existem; conciliação institucional, migração da Base Temática Migrantes, deduplicação abrangente e todos os tipos/relacionamentos previstos têm cobertura não comprovada e homologação pendente |
| OE-05 e OE-06 — instrumentos e fluxo editorial | Parcial: publicação navegável e snapshots existem. O instrumento configurável atual não comprova geração de guia/inventário/catálogo/índice como produto intelectual completo, com abrangência, autoria, vínculos e documento consolidado |
| OE-07 — descoberta | Parcial: busca, filtros, facetas e paginação presentes; navegação arquivística multinível e demais visualizações/contextos do objetivo com cobertura não comprovada |
| OE-08 — objetos digitais | Parcial: imagens e capas presentes; documentos textuais, áudio, vídeo, derivados e integração preservacional com cobertura não comprovada como fluxo completo |
| OE-09 e OE-10 — acesso e rastreabilidade | Parcial no escopo-alvo: permissões, sessões, auditoria e retenção implementadas; políticas institucionais e testes de não exposição em todos os canais ainda precisam de homologação |
| OE-11 — identidade e difusão | Parcial: identidade e portal configuráveis; editor de exposições/narrativas temáticas não identificado |
| OE-12 — interoperabilidade | Parcial: API e importação/exportação existem; contratos de coleta e migração preservando hierarquias, autoridades e relações com cobertura não comprovada |
| OE-13 — sustentabilidade | Parcial: documentação, containers, manifests e testes disponíveis; reprodução atual, acessibilidade, capacidade e operação institucional pendentes |

## Limitações e impedimentos

- **Não identificada na análise realizada:** não foram identificados módulos próprios para descrição arquivística multinível de fundos/coleções (OE-01), gestão integrada de autoridades/funções/vocabulários (OE-03), geração de instrumentos consolidados para impressão/download ou incorporação editorial de instrumentos preexistentes (partes de OE-05). Confirmar a cobertura com os responsáveis antes de especificar desenvolvimento; campos configuráveis e exportação de dados não comprovam essas funções.
- **Sem aceite institucional:** critérios CS-01 a CS-16 de GOALS.md não foram homologados nesta revisão. Publicação, autenticação, direitos e migrações precisam de fluxos representativos e aprovação institucional.
- **Operação não verificada:** manifests não demonstram implantação OKD; integração CyberArk, gestão de segredos, backup/restauração, metas de disponibilidade, RPO/RTO e desempenho atual estão pendentes.
- **Estado persistido desconhecido:** nenhuma consulta a bancos, objetos ou filas foi realizada. A presença de migrações até `20261230_000021_identidade_sistema.py` não prova aplicação no ambiente.
- **Governança documental:** [DECISIONS.md](DECISIONS.md) distingue diretrizes confirmadas de escolhas observadas; estas aguardam ratificação. [TASKS.md](TASKS.md) registra TASK-001 a TASK-033 como propostas, sem aprovação individual de execução ou dos critérios de aceite. A prioridade estratégica P0 foi confirmada pelo responsável (GOALS.md e DEC-010); isso não representa homologação técnica ou autorização de implantação.

## Última entrega validada

Não foi possível estabelecer a última entrega funcional validada para a árvore atual. README.md e backend/README.md contêm relatos históricos de testes, builds e ensaios de volume, mas esses relatos não foram reexecutados nem seus artefatos auditados nesta tarefa. Há inclusive referências históricas a heads anteriores à migração mais recente encontrada.

A entrega desta tarefa é exclusivamente documental: preenchimento de ARCHITECTURE.md, DEVELOPMENT.md e PROJECT_STATE.md conforme os templates existentes, com referências à implementação e revisão cruzada de stack, acessos, cobertura funcional e limites de validação. A etapa 3 consolidou DECISIONS.md e TASKS.md e atualizou suas referências. A revisão anterior à etapa 4 introduziu atividades P0 de linha de base técnica e explicitou a precedência da especificação conceitual e a execução incremental; nenhuma atividade P0 foi executada nesta revisão. A prioridade foi ampliada para homologar e liberar a versão existente, com importação de registros como domínio crítico independente. A revisão complementar incluiu diagramas da arquitetura e do fluxo editorial observado, revisão dos comandos por ambiente e padronização da classificação de lacunas, sem mudança funcional.

## Situação dos testes

- Testes funcionais backend, contratos frontend e smoke E2E estão presentes nos caminhos citados; a existência dos testes não comprova aprovação.
- Nesta tarefa não foram executados pytest, contratos Node, E2E, typecheck, builds, migrações ou testes de integração/carga. Não houve chamada a serviços pagos.
- Verificação documental: conferência dos títulos dos templates, referências locais, ausência de marcadores de preenchimento e alterações da etapa 3 restritas a ARCHITECTURE.md, DEVELOPMENT.md, PROJECT_STATE.md, DECISIONS.md e TASKS.md. Nenhum resultado funcional novo é declarado. Na revisão complementar, as referências dos diagramas foram conferidas nos serviços editorial, publicação e indexação, e os comandos foram comparados aos arquivos Compose, README, guia de configuração e scripts de inicialização/testes. Não foram executados os comandos nem os testes.
- Execução futura: usar os procedimentos de DEVELOPMENT.md e bancos isolados; a fixture exige nomes `_test` e a suíte modifica dados.

## Próximos passos

A prioridade estratégica P0 está confirmada; a execução, os parâmetros e os critérios de aceite detalhados permanecem pendentes de aprovação. O backlog e as subtarefas ficam em TASKS.md:

- Fixar escopo, candidato, ambiente, responsáveis e parâmetros de aceite; estabelecer a linha de base (TASK-020 a TASK-022) e preparar antecipadamente o ambiente (TASK-032.01). Validar configuração e acesso, instrumentos, registros e importação, concluindo o portal integrado; avaliar segurança e auditoria, corrigir achados e revalidar o candidato (TASK-023 a TASK-030).
- Validar capacidade, recuperação, disponibilidade das dependências e topologia adotada; concluir o aceite operacional do ambiente (TASK-031 e TASK-032.02).
- Liberar a versão somente após aceite verificável dos critérios de produção e autorização expressa. Não há evidência atual de prontidão. Os ajustes da etapa 4 são documentais: nenhum cenário ou subtarefa foi executado; métricas, gatilhos de reversão e período de estabilização ainda precisam de aprovação.
- Após a estabilização inicial da versão em produção, avançar com a expansão funcional; TASK-001 e TASK-005 podem ser especificadas em paralelo quando autorizado, sem desviar recursos do ciclo imediato. Ratificar decisões de modelo antes de alterar persistência.
- Homologar as capacidades futuras e a migração institucional antes da substituição integral dos legados, conforme TASK-018.

Mantenha este arquivo como fotografia do estado atual; use Git e CHANGELOG para o histórico.

