# Plano de prontidão para produção — Thor Pesquisador

- Atualização: 2026-12-31
- Escopo: primeira versão operacional, funcionalidades existentes.
- Situação: proposta de homologação; nenhum cenário executado nesta revisão.
- Referências: [GOALS.md](../GOALS.md), [TASKS.md](../TASKS.md), [PLANS.md](../PLANS.md), [PROJECT_STATE.md](../PROJECT_STATE.md) e [DEVELOPMENT.md](../DEVELOPMENT.md).

## 1. Objetivo e limites

Demonstrar, com evidências reproduzíveis, que a versão atual funciona nos seis domínios críticos, protege dados e operações e pode ser implantada, operada, recuperada e revertida com segurança. Não ampliar escopo sem aprovação; capacidades futuras e a substituição integral dos legados não condicionam a primeira liberação. Manter a política vigente: descoberta anônima de instrumentos elegíveis; consulta de registros e imagens exige identidade e elegibilidade.

Antes dos ensaios, inventariar funcionalidades e contratos disponíveis e confirmar o escopo com o responsável. Se um cenário se referir a recurso realmente inexistente ou não aplicável, registrar evidência e obter aceite explícito; não descartar silenciosamente fluxo crítico nem inventar implementação. Falhas que impedem o escopo crítico são bloqueadoras.

## 2. Preparação e linha de base (TASK-020 a TASK-022)

- Identificar commit e versões das imagens, configuração sanitizada, ambientes, responsáveis, critérios de aceite e massa sintética representativa.
- Usar ambiente de testes isolado para regressão e homologação representativa para integrações reais autorizadas. Não usar produção para carga, varredura invasiva ou testes destrutivos.
- Executar testes existentes e builds pertinentes segundo DEVELOPMENT.md; documentar lacunas e resultados, sem reutilizar contagens históricas como evidência atual.
- Identificar procedimentos de recuperação e riscos de consistência; ensaiar em ambiente isolado. Definir metas de desempenho, capacidade, RPO/RTO e janela operacional com o responsável.

## 3. Homologação funcional por domínio

Os IDs abaixo são cenários de aceite, não tarefas adicionais. Status inicial de todos: **pendente**. Confirmar regras existentes, testar resultados esperados e erros, registrar evidência. Executar um domínio por incremento e integrar depois; os testes citados em PROJECT_STATE.md são pontos de partida, não resultados.

| ID / tarefa | Cenário e condição esperada |
|---|---|
| PORT-01 / TASK-023 | Página inicial, identidade, catálogo: instrumentos elegíveis aparecem; rascunhos, retirados e conteúdos privados não são expostos. |
| PORT-02 / TASK-023 | Pesquisa simples/avançada, facetas, filtros, paginação e ordenação existentes: resultados coerentes com a geração publicada e escopo de acesso; casos vazios e inválidos tratados. |
| PORT-03 / TASK-023 | Detalhes, imagens, links, autenticação e retorno à consulta: conteúdos autorizados acessíveis, negativas corretas inclusive por URL direta. |
| PORT-04 / TASK-023 | Navegação, responsividade, acessibilidade e falhas de API/índice: fluxos representativos utilizáveis e sem exposição ou erro não tratado. |
| INST-01 / TASK-024 | Criar, consultar e editar instrumentos; campos, obrigatoriedade, tipos e configuração de filtros/apresentação existentes persistem corretamente. |
| INST-02 / TASK-024 | Capas, imagens e vínculos: operações autorizadas e validação de dados; negar alteração por usuário sem permissão. |
| INST-03 / TASK-024 | Revisar, aprovar, publicar, retirar e reabrir segundo transições existentes; preservar versão aprovada durante edição e garantir consistência de schema, registros e índice. |
| REG-01 / TASK-025 | Cadastro, consulta, edição e exclusão/arquivamento segundo contrato existente; campos e relações validados; operações inválidas ou fora do instrumento negadas. |
| REG-02 / TASK-025 | Operações em lote, imagens e exportações existentes: escopo correto, erros tratados, integridade e acesso a artefatos verificados. |
| REG-03 / TASK-025 | Fluxo editorial, publicação e retirada dos registros; verificar snapshot, referência, busca, detalhe e consistência após atualização/reindexação. |
| IMP-01 / TASK-026 | Selecionar instrumento autorizado e cópia representativa de cada formato suportado (CSV/JSON identificados); validar arquivo, codificação, delimitador e cabeçalhos quando aplicável; rejeitar arquivo inválido, excessivo ou fora do contrato sem comprometer o serviço. |
| IMP-02 / TASK-026 | Prévia e mapeamento de colunas/campos, tipos, obrigatoriedade, valores vazios, datas e caracteres especiais; evitar associação incorreta ou alteração silenciosa do schema. Validar comportamento de linhas inválidas, repetidas e identificadores conforme regras aprovadas. |
| IMP-03 / TASK-026 | Executar os modos suportados, inclusive processamento assíncrono: status e progresso coerentes, resultado acessível apenas a autorizados, contagens de entrada, aceitos, rejeitados, ignorados/atualizados quando aplicável reconciliadas sem perdas silenciosas. |
| IMP-04 / TASK-026 | Interromper em ambiente isolado, simular falha do worker ou armazenamento e verificar retomada/reexecução conforme contrato existente; não gerar duplicação indevida, corrupção ou estado de sucesso enganoso. Registrar limitações de repetição, cancelamento e reversão; se não houver reversão automática, definir procedimento seguro e aprovado para incidentes. |
| IMP-05 / TASK-026 | Negar importação sem permissão ou no instrumento incorreto, inclusive API e consulta de job/artefato; impedir exposição de dados em erros, logs e relatórios; preservar as regras de publicação e indexação. |
| IMP-06 / TASK-026 | Conciliação de uma massa sintética representativa da estrutura da Base Temática Migrantes ou equivalente; comparar contagens e amostras de metadados antes/depois, registrar divergências e tratamento. Não declarar migração institucional integral (TASK-012). |
| CONF-01 / TASK-027 | Inicialização assistida e bootstrap administrativo autorizados; repetir conforme contrato sem criar administrador indevido ou sobrescrever dados/configuração. |
| CONF-02 / TASK-027 | Identidade, parâmetros gerais e persistência após reinício; configurações inválidas rejeitadas; segredos não expostos na interface, logs ou API. |
| CONF-03 / TASK-027 | Isolamento de ambientes, URLs e credenciais; configuração institucional efetiva validada sem atalhos de desenvolvimento. |
| ACC-01 / TASK-028 | Usuários, perfis, concessões e revogação; testar matriz de operações permitidas/negadas, escopo global e por instrumento. |
| ACC-02 / TASK-028 | Login real CyberArk/gov.br em homologação autorizada, retorno, logout, expiração e revogação de sessão; não confundir login simulado com integração real. |
| ACC-03 / TASK-028 | Negativas por API e URL direta, identidade ausente, perfil insuficiente e acesso a outro instrumento; evitar exposição por busca, imagens, importação/jobs, exportações e auditoria. |

## 4. Validações transversais e correções

| Controle | Tarefa | Evidência esperada |
|---|---|---|
| SEC-01 — Segurança | TASK-029 | Revisão dos controles de identidade, autorização, sessões, entradas e uploads, configurações, dependências/imagens, segredos, comunicação e exposição de dados; achados classificados com medidas corretivas e reteste autorizado. |
| FIX-01 — Correções/regressão | TASK-030 | Backlog rastreável dos erros, testes de reprodução, correção e validação de regressão. Executar novamente fluxos críticos integrados no candidato final; mudanças posteriores exigem reteste proporcional. |
| PERF-01 — Capacidade | TASK-031 | Metas previamente aprovadas de volume, latência, concorrência e recursos; medir portal e importação representativa, filas, worker, indexação e comportamento sob falhas/carga, sem esgotar produção. |
| REC-01 — Continuidade | TASK-031 | Backup/restauração coerentes de PostgreSQL, MongoDB e S3, referências, snapshots, índices reconstruídos e jobs recuperáveis; verificar RPO/RTO aprovados e integridade após restauração. |
| OPS-01 — Ambiente | TASK-032 | Implantação de homologação representativa com identidade, TLS, configurações e segredos próprios, migrações, serviços/healthchecks, monitoramento, alertas e responsáveis; plano de reversão ensaiado com dados isolados. |

Testes em ambientes conectados e auditorias ativas exigem escopo e autorização adequados. Não registrar credenciais ou dados pessoais em evidências. Não declarar ausência absoluta de vulnerabilidades com base em uma única ferramenta ou conjunto de testes.

## 5. Portão de liberação (TASK-033)

Todos os critérios são pendentes até apresentação e aceite de evidências sobre o candidato final. A autorização é do responsável pelo projeto; o Codex não aprova a própria liberação.

- [ ] Os seis domínios críticos, incluindo importação de registros, foram homologados no escopo existente e aprovado.
- [ ] Todos os testes críticos e de regressão pertinentes foram executados e aprovados no candidato.
- [ ] Não há erros bloqueadores, vulnerabilidades altas/críticas abertas ou riscos impeditivos de segurança, integridade e acesso.
- [ ] Identidade institucional, permissões, sessões e proteção de conteúdo não autorizado foram verificadas em todos os canais disponíveis.
- [ ] Metas acordadas de desempenho e capacidade foram atendidas.
- [ ] Backup, restauração, recuperação de jobs e reversão foram ensaiados e aceitos.
- [ ] A configuração do ambiente alvo, migrações, monitoramento e alertas foram validados; responsáveis operacionais identificados.
- [ ] Pendências residuais não bloqueadoras têm impacto, mitigação, responsável e prazo aprovados; nenhum critério crítico foi dispensado.
- [ ] Candidato (commit, imagens e configuração sanitizada) identificado, evidências e plano de implantação aceitos; autorização explícita registrada antes da implantação.

Após autorização, executar implantação controlada, smoke tests não destrutivos e monitoramento inicial. Em caso de falha bloqueadora, interromper e aplicar o procedimento aprovado de reversão/recuperação. Registrar resultado e aceite operacional antes de considerar TASK-033 concluída. Não há autorização de implantação neste documento.

## 6. Registro mínimo de evidência

Para cada cenário/controle, registrar: ID; tarefa; revisão/imagem; ambiente e massa; comando ou passos; resultado esperado e observado; situação (pendente, aprovado, reprovado, bloqueado ou não aplicável com justificativa aprovada); referência ao relatório sanitizado; responsável e data do aceite. Em falha, registrar severidade, reprodução, tarefa de correção e resultado do reteste. Manter PROJECT_STATE.md como resumo e TASKS.md como backlog único; evitar duplicar logs extensos.
