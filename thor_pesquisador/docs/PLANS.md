# Planejamento de evolução

- Atualização: 2026-12-31
- Horizonte: primeira entrada em produção e expansão subsequente, sem datas definidas.
- Situação: prioridade imediata validada pelo responsável; marcos, critérios detalhados e execução sujeitos a aceite.

## Ciclo 1 — Estabilização e primeira entrada em produção (P0)

Este ciclo é a prioridade imediata. Não exige entregar todos os objetivos de longo prazo ou desativar sistemas legados. Os seis domínios críticos, incluindo importação de registros, são tratados separadamente. O plano detalhado de homologação é [plans/PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md).

| Marco | Resultado esperado | Dependências / tarefas | Situação |
|---|---|---|---|
| M-00 | Linha de base reproduzível, inventário e riscos iniciais registrados | TASK-020 a TASK-022 | Proposto |
| M-01 | Homologação de portal, instrumentos, registros, importação, configuração e usuários/permissões/acesso; achados de segurança registrados | M-00; TASK-023 a TASK-029 | Proposto |
| M-02 | Candidato corrigido, regressão integrada, desempenho e recuperação comprovados | M-01; TASK-030, TASK-031 | Proposto |
| M-03 | Ambiente alvo homologado, critérios de liberação satisfeitos, autorização, implantação controlada e estabilização inicial | M-02; TASK-032, TASK-033 | Proposto |

Os marcos indicam precedência de aceite. Diagnósticos, correções e testes podem ser iterativos e parcialmente paralelos; mudanças no candidato exigem revalidação proporcional ao impacto. A autorização de produção é decisão explícita do responsável.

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

- Fixar candidato, ambiente de homologação representativo, responsáveis, massa de dados de teste, capacidade esperada e metas de recuperação antes do aceite P0.
- O estado atual não comprova aprovação dos testes, integração institucional, recuperação nem implantação. Riscos de acesso, importação, consistência e regressão são prioritários.
- Registrar e tratar bloqueadores; não reduzir critérios para liberar uma versão. Pendências não bloqueadoras exigem aceite explícito, responsável e prazo acordado.
- Manter política de acesso vigente e arquitetura existente. Mudanças relevantes exigem decisão registrada.

## Planos detalhados

- [PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md): escopo crítico, cenários, evidências e portão de liberação P0.
- [TASKS.md](TASKS.md): backlog único, dependências e critérios preliminares.
- [PROJECT_STATE.md](PROJECT_STATE.md): fotografia de prontidão e limites das evidências.
