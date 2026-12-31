# Validação documental integrada e rastreabilidade — Thor Pesquisador

- Padrão: Thor Development Standard (TDS) 1.0, etapa 5.
- Data: 2026-12-31.
- Base consultada: commit `ddc7acb66bec820bd7256fa84436a3f062e0ff5c` da branch main; revisão documental desta etapa.
- Parecer: documentação coerente para iniciar a preparação P0, com aceite de execução e parâmetros pendentes. Não constitui homologação funcional, auditoria de segurança, autorização de implantação nem aprovação de substituição dos legados.

## 1. Escopo e método

Revisão cruzada de [AGENTS.md](../AGENTS.md), [GOALS.md](GOALS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [PROJECT_STATE.md](PROJECT_STATE.md), [DECISIONS.md](DECISIONS.md), [TASKS.md](TASKS.md), [PLANS.md](PLANS.md), [DEVELOPMENT.md](DEVELOPMENT.md) e [PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md). Conferência de identificadores, intervalos de IDs, dependências de aceite, cobertura dos marcos, referências Markdown documentais e coerência de escopo. As evidências estáticas de implementação permanecem em PROJECT_STATE.md e ARCHITECTURE.md; não houve nova inspeção integral de código, execução de testes, avaliação de vulnerabilidades, configuração ou implantação.

A matriz é uma fotografia de rastreabilidade documental, não um novo backlog nem matriz de cobertura funcional homologada. TASK-001 ainda deverá confirmar a cobertura real, lacunas e modelo conceitual para a evolução arquivística. Para executar tarefas, consultar o trecho pertinente de TASKS.md e PRODUCTION_READINESS.md, não carregar este documento integralmente a cada interação. Atualizar a matriz apenas quando objetivos, critérios, decisões ou vínculos de planejamento relevantes mudarem.

## 2. Resultado da conferência

| Elemento | Resultado documental |
|---|---|
| Objetivos específicos OE-01 a OE-13 | 13/13 associados a tarefas, incluindo expansão |
| Critérios CS-01 a CS-16 | 16/16 associados a tarefas; nenhum declarado cumprido |
| Requisitos estratégicos RE-01 a RE-12 | 12/12 vinculados a diretrizes, decisões ou tarefas |
| Decisões DEC-001 a DEC-010 | 10 IDs únicos; escolhas observadas e diretrizes confirmadas distinguidas |
| Tarefas principais | 33/33 vinculadas a marcos, diretamente ou por subtarefas; 14 P0 |
| Subtarefas | 10/10 vinculadas aos marcos por IDs |
| Marcos M-00 a M-09 | 4 P0 e 6 de expansão |
| Cenários funcionais | 22 em seis domínios; importação possui seis |
| Controles transversais, auditoria e smoke tests | 5 controles, 6 cenários de auditoria e 6 de smoke; todos pendentes |
| Dependências | IDs válidos, sem ciclo de precedência de aceite após explicitar preparação e revalidação |
| Referências documentais | Links Markdown locais entre os documentos e arquivos de referência conferidos; não implica conferência de todos os caminhos de código citados |

## 3. Rastreabilidade dos objetivos específicos

As associações abaixo derivam de TASKS.md (intervalos expandidos). A tarefa TASK-018 consolida o aceite dos 13 objetivos e dos 16 critérios no ciclo de expansão, por isso não foi repetida em todas as linhas. Um vínculo P0 indica recorte do escopo existente, não cobertura integral do objetivo estratégico.

| Objetivo (GOALS.md) | P0 — versão existente | P1 a P3 — expansão |
|---|---|---|
| OE-01 — Descrição multinível | — | TASK-001, TASK-002 |
| OE-02 — Configuração de instrumentos/coleções | TASK-024, TASK-025, TASK-026, TASK-030 | TASK-001, TASK-008 |
| OE-03 — Autoridades e vocabulários | — | TASK-001, TASK-002, TASK-003, TASK-004 |
| OE-04 — Catalogação e importação | TASK-025, TASK-026, TASK-030 | TASK-008, TASK-012, TASK-019 |
| OE-05 — Instrumentos de pesquisa | TASK-023, TASK-024 | TASK-001, TASK-005, TASK-006, TASK-007 |
| OE-06 — Curadoria e publicação | TASK-020, TASK-024, TASK-025, TASK-026, TASK-028, TASK-030, TASK-033 | TASK-005, TASK-006, TASK-010 |
| OE-07 — Pesquisa e descoberta | TASK-022, TASK-023, TASK-030, TASK-031, TASK-033 | TASK-004, TASK-009, TASK-017, TASK-019 |
| OE-08 — Representações digitais | TASK-023, TASK-025, TASK-030 | TASK-007, TASK-010, TASK-011 |
| OE-09 — Usuários e acesso | TASK-020, TASK-026, TASK-027, TASK-028, TASK-029, TASK-030, TASK-032, TASK-033 | TASK-010, TASK-015 |
| OE-10 — Auditoria e qualidade | TASK-020, TASK-021, TASK-026, TASK-028, TASK-029, TASK-030, TASK-031, TASK-032, TASK-033 | TASK-010, TASK-016 |
| OE-11 — Identidade e difusão | TASK-023, TASK-027, TASK-030 | TASK-014 |
| OE-12 — Migração e interoperabilidade | TASK-026 | TASK-011, TASK-012, TASK-013 |
| OE-13 — Sustentabilidade e acessibilidade | TASK-021, TASK-022, TASK-027, TASK-029, TASK-030, TASK-031, TASK-032, TASK-033 | TASK-001, TASK-015, TASK-016, TASK-017, TASK-019 |

## 4. Rastreabilidade dos critérios de sucesso

| Critério | P0 — recorte associado | Expansão | Limite de aceite |
|---|---|---|---|
| CS-01 | — | TASK-001, TASK-002 | Futuro: hierarquia e distinção entre fundo e coleção. |
| CS-02 | — | TASK-001, TASK-003, TASK-004 | Futuro: autoridades, funções e vocabulários. |
| CS-03 | TASK-024, TASK-025, TASK-030 | TASK-008 | P0: configuração e registros existentes; P2: completar modelos e relações. |
| CS-04 | TASK-026, TASK-030 | TASK-008, TASK-012 | P0: importação representativa e conciliação; P2: migração piloto. |
| CS-05 | — | TASK-001, TASK-005, TASK-006 | Futuro: produto intelectual, versão navegável e documento consolidado; publicação atual não equivale a esse resultado. |
| CS-06 | — | TASK-005, TASK-007 | Futuro: incorporação de instrumentos preexistentes. |
| CS-07 | TASK-020, TASK-023, TASK-024, TASK-025, TASK-026, TASK-028, TASK-030, TASK-033 | TASK-005, TASK-006, TASK-010 | P0: regras editoriais vigentes; revalidar expansão. |
| CS-08 | TASK-022, TASK-023, TASK-030, TASK-031, TASK-033 | TASK-004, TASK-009, TASK-017 | P0: busca e navegação disponíveis; P1/P2: ampliar contexto arquivístico. |
| CS-09 | TASK-025, TASK-030 | TASK-011 | P0: imagens e objetos existentes; P2: documentos e audiovisual. |
| CS-10 | TASK-020, TASK-023, TASK-024, TASK-025, TASK-026, TASK-027, TASK-028, TASK-029, TASK-030, TASK-032, TASK-033 | TASK-007, TASK-010, TASK-011, TASK-015 | P0: todos os canais existentes; P2: revalidar novos canais. |
| CS-11 | — | TASK-012, TASK-013 | Futuro: conciliação integral de migração/exportação e relações. |
| CS-12 | — | TASK-011, TASK-013 | Futuro: intercâmbio e coleta estruturada. |
| CS-13 | TASK-020, TASK-021, TASK-026, TASK-028, TASK-029, TASK-030, TASK-031, TASK-032, TASK-033 | TASK-010, TASK-016 | P0: auditoria dos fluxos existentes; P2: novos fluxos. |
| CS-14 | TASK-027, TASK-030 | TASK-014 | P0: identidade institucional existente; P2: exposição temática. |
| CS-15 | TASK-021, TASK-022, TASK-027, TASK-029, TASK-030, TASK-031, TASK-032, TASK-033 | TASK-015, TASK-016, TASK-017 | P0: capacidade, acessibilidade e operação aceitas para o escopo atual; revalidar expansão. |
| CS-16 | — | TASK-001, TASK-018 | Futuro: substituição integral dos legados; não condiciona P0. |

CS-01, CS-02, CS-05, CS-06, CS-11, CS-12 e CS-16 não são condições de liberação P0 como resultados estratégicos integrais. Os mecanismos de publicação, exportação e importação já existentes continuam sujeitos aos cenários P0. Os demais critérios também não estão automaticamente cumpridos após os ensaios da primeira versão: aplica-se o escopo homologado.

## 5. Rastreabilidade dos requisitos estratégicos

| Requisito | Decisão/diretriz e evidência de planejamento |
|---|---|
| RE-01 — Software livre | DEC-009; LICENSE e NOTICE existentes; conferência documental do candidato em TASK-032.02 e portão de liberação |
| RE-02 — Autonomia tecnológica | DEC-001, DEC-008, DEC-009; AGENTS.md; TASK-013, TASK-017 |
| RE-03 — Cobertura funcional | DEC-010; M-00 a M-03 para primeira versão, TASK-001 e TASK-018 para cobertura e transição integral |
| RE-04 — Aderência arquivística | TASK-001 a TASK-005, M-04 e M-05; especificações e critérios futuros |
| RE-05 — Flexibilidade | TASK-024 a TASK-026 para o existente; TASK-008 para ampliar configuração |
| RE-06 — Interoperabilidade | TASK-026 para importação existente; TASK-011 a TASK-013 para integração e migração futura |
| RE-07 — Segurança e privacidade | DEC-005, DEC-006, DEC-007; TASK-020, TASK-028 a TASK-029, TASK-032 e TASK-033; revalidar TASK-010 |
| RE-08 — Acessibilidade e usabilidade | TASK-023, TASK-031.01, parâmetros e gate de PRODUCTION_READINESS.md; TASK-009 e TASK-017 |
| RE-09 — Escalabilidade e confiabilidade | DEC-002 a DEC-004 e DEC-008; TASK-021, TASK-026, TASK-031, TASK-032; TASK-016 a TASK-017 |
| RE-10 — Sustentabilidade do desenvolvimento | AGENTS.md, DEVELOPMENT.md, DEC-010; TASK-022, TASK-030 e revisão TDS |
| RE-11 — IA complementar | DEC-010, TASK-019 e M-09; não exigida na liberação atual |
| RE-12 — Adoção institucional | DEC-006, DEC-010; TASK-027, TASK-028, TASK-032 e TASK-033 para primeira versão; TASK-013 a TASK-015 e TASK-018 para expansão |

## 6. Matriz de prontidão P0

A fonte de verdade dos cenários e condições de aceite é PRODUCTION_READINESS.md. A situação atual de todos os domínios é pendente de homologação.

| Domínio | Tarefa / cenários de aceite | Decisões relacionadas | Marco |
|---|---|---|---|
| Portal | TASK-023; PORT-01 a PORT-04 | DEC-003, DEC-005 a DEC-007 | M-01/M-02 |
| Instrumentos | TASK-024; INST-01 a INST-03 | DEC-002, DEC-003, DEC-006, DEC-007 | M-01/M-02 |
| Registros | TASK-025; REG-01 a REG-03 | DEC-002 a DEC-007 | M-01/M-02 |
| Importação | TASK-026; IMP-01 a IMP-06 | DEC-002 a DEC-006 | M-01/M-02 |
| Configuração geral | TASK-027; CONF-01 a CONF-03 | DEC-001, DEC-006, DEC-008 | M-01/M-02 |
| Usuários, permissões e acesso | TASK-028; ACC-01 a ACC-03 | DEC-006, DEC-007 | M-01/M-02 |
| Linhas de base e preparação | TASK-020 a TASK-022; TASK-032.01; seção 2 do plano | DEC-001 a DEC-008 | M-00 |
| Segurança e auditoria | TASK-029; SEC-01, AUD-01 a AUD-06 | DEC-003 a DEC-007 | M-01/M-02 |
| Correções e regressão | TASK-030.01 a TASK-030.03; FIX-01 | DEC-010 | M-01/M-02 |
| Capacidade e continuidade | TASK-031.01, TASK-031.02; PERF-01, REC-01 | DEC-002 a DEC-005, DEC-008 | M-02 |
| Aceite operacional do ambiente | TASK-032.02; OPS-01 e seção 4.2 | DEC-008, DEC-009 | M-03 |
| Autorização, implantação e estabilização | TASK-033.01 a TASK-033.03; seção 5, SMK-01 a SMK-06 | DEC-008 a DEC-010 | M-03 |

## 7. Ajustes e pendências

Ajustes documentais da etapa 5:
- Distinguir execução inicial dos cenários em M-01 e aceite após correções em M-02; dependências de TASK-030 não exigem aprovação antecipada de cenários reprovados.
- Explicitar a independência de TASK-032.01 da conclusão da tarefa-pai, anterior à integração real TASK-028; manter aceite operacional em TASK-032.02.
- Tornar rastreável a conferência de licença, autoria e documentação de distribuição no candidato, sem presumir cumprimento jurídico.
- Registrar esta matriz sem substituir o backlog, a fotografia do estado atual ou a futura matriz de cobertura funcional.

Pendências não resolvidas pela revisão documental:
- Aprovar escopo crítico, candidato inicial, topologia, ambientes e responsáveis; aprovar parâmetros dos ensaios antes de executá-los.
- Executar linhas de base, cenários, correções e retestes P0; comprovar segurança, capacidade, recuperação e operação.
- Autorizar implantação somente após portão de liberação comprovado; registrar aceite operacional após estabilização. Não há autorização neste documento.
- Ratificar decisões arquiteturais observadas quando pertinente, sem retomar a expansão antes do aceite P0 salvo autorização expressa.

## 8. Encaminhamento

Etapa 5 concluída no âmbito documental. O próximo passo é preparar M-00, confirmar com o responsável as condições de execução e iniciar TASK-020, TASK-021 e TASK-022 em incrementos autorizados, juntamente com a preparação antecipada TASK-032.01. Não iniciar os seis domínios em uma única interação. A conclusão documental de TDS 1.0 não significa que o software esteja pronto para produção.
