# Planejamento de evolução

- Atualização: 2026-12-31
- Horizonte: primeira entrada em produção e expansão subsequente, sem datas definidas.
- Situação: prioridade imediata validada pelo responsável; marcos, critérios detalhados e execução sujeitos a aceite.

## Ciclo 1 — Estabilização e primeira entrada em produção (P0)

Este ciclo é a prioridade imediata. Não exige entregar todos os objetivos de longo prazo ou desativar sistemas legados. Os seis domínios críticos, incluindo importação de registros, são tratados separadamente. O plano detalhado de homologação é [plans/PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md).

| Marco | Resultado esperado | Dependências / tarefas | Situação |
|---|---|---|---|
| M-00 | Escopo, candidato, ambiente, responsáveis e parâmetros definidos; linha de base reproduzível, inventário e riscos iniciais; preparação antecipada do ambiente | TASK-020 a TASK-022; TASK-032.01 | Proposto |
| M-01 | Execução inicial dos cenários dos seis domínios, integração real em ambiente representativo, achados de segurança e evidências de auditoria; resultados e falhas registrados | M-00; TASK-027, TASK-028, TASK-024 a TASK-026, TASK-023 e TASK-029 | Proposto |
| M-02 | Candidato corrigido por achado; aceite dos fluxos críticos após regressão integrada; desempenho, capacidade e recuperação comprovados | M-01; TASK-030.01 a TASK-030.03, TASK-031.01 e TASK-031.02 | Proposto |
| M-03 | Aceite operacional do ambiente e topologia efetiva; autorização explícita, implantação controlada, smoke tests, gatilhos de reversão e monitoramento pelo período acordado; aceite operacional final registrado | M-02; TASK-032.02, TASK-033.01 a TASK-033.03 | Proposto |

Os marcos indicam precedência de aceite. Diagnósticos, correções e testes podem ser iterativos e parcialmente paralelos; mudanças no candidato exigem revalidação proporcional ao impacto. A preparação TASK-032.01 se inicia antes da integração institucional TASK-028 e não implica aceite operacional. Correções TASK-030.01 e TASK-030.02 começam desde o diagnóstico. M-01 requer resultados registrados, não aprovação antecipada de cenários que dependem de correções; M-02 exige o aceite integrado do candidato. O aceite de segurança e acesso integra os canais ao final, sem criar bloqueio circular entre domínios. A autorização de produção é decisão explícita do responsável, distinta do aceite operacional após implantação e estabilização.

## Ciclo 2 — Expansão funcional (P1 a P3)

Não iniciar implementação de novos módulos antes do aceite e estabilização inicial em produção, salvo autorização expressa. Especificações futuras podem avançar quando autorizadas sem prejudicar P0. A primeira versão não implica substituição integral dos legados.

| Marco | Resultado esperado | Dependências / tarefas | Situação |
|---|---|---|---|
| M-04 | Modelo conceitual e cobertura funcional aprovados | M-03 para implantação; TASK-001, TASK-005 | Proposto |
| M-05 | Núcleo arquivístico multinível, autoridades e vocabulários | M-04; TASK-002 a TASK-004 | Proposto |
| M-06 | Instrumentos de pesquisa como produtos intelectuais e catalogação ampliada | M-05; TASK-006 a TASK-008 | Proposto |
| M-07 | Descoberta, objetos, difusão, integrações e controles ampliados | M-05, M-06; TASK-009 a TASK-011, TASK-013 a TASK-017 | Proposto |
| M-08 | Migração institucional e aceite para transição dos legados | M-07; TASK-012, TASK-018 | Proposto |
| M-09 | Avaliação de funcionalidades complementares, incluindo IA | M-03; TASK-019; aprovação específica | Proposto |

## Riscos e decisões pendentes

- Fixar candidato, ambiente de homologação representativo, responsáveis, massa de dados de teste, capacidade esperada, topologia inicial, metas de desempenho, recuperação e acessibilidade, período de estabilização e gatilhos de reversão conforme PRODUCTION_READINESS.md; aprovar os parâmetros antes dos respectivos ensaios e confirmar no aceite P0.
- O estado atual não comprova aprovação dos testes, integração institucional, recuperação nem implantação. Riscos de acesso, importação, consistência e regressão são prioritários.
- Registrar e tratar bloqueadores; não reduzir critérios para liberar uma versão. Pendências não bloqueadoras exigem aceite explícito, responsável e prazo acordado.
- Manter política de acesso vigente e arquitetura existente. Mudanças relevantes exigem decisão registrada.

## Planos detalhados

- [PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md): escopo crítico, cenários, evidências e portão de liberação P0.
- [TASKS.md](TASKS.md): backlog único, dependências e critérios preliminares.
- [PROJECT_STATE.md](PROJECT_STATE.md): fotografia de prontidão e limites das evidências.
- [TRACEABILITY.md](TRACEABILITY.md): validação integrada da etapa 5 e rastreabilidade dos objetivos e critérios; não é backlog nem aceite funcional.
