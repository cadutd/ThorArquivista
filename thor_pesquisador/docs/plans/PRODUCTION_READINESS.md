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

### 2.1. Matriz de escopo e preparação do ambiente

Antes da execução, confirmar cada domínio com o responsável, usando PROJECT_STATE.md como inventário inicial e as referências de implementação e testes existentes. A matriz de trabalho deverá registrar por fluxo: domínio, ID do cenário, recurso/contrato verificado, escopo aprovado (incluído ou não aplicável com justificativa e aceite), caso positivo/negativo, revisão, responsável e evidência. Todos os seis domínios são obrigatórios; não excluir um fluxo crítico apenas por falta de teste.

A TASK-032.01 começa em M-00, paralelamente às linhas de base. Identificar topologia pretendida (componentes, quantidade de réplicas por serviço, dependências e integrações), recursos e diferenças entre teste, homologação e produção. Preparar ambiente representativo isolado, dados sintéticos, identidades de teste, configuração e credenciais próprias, TLS e integração institucional autorizada antes dos testes reais de TASK-028. Registrar as limitações e tratar discrepâncias impeditivas antes da homologação; não confundir a preparação com aceite operacional TASK-032.02. Não implantar em produção nessa fase.

### 2.2. Parâmetros objetivos de aceite

O responsável pelo projeto, com os responsáveis técnicos e operacionais, deverá aprovar os valores e condições abaixo antes dos respectivos ensaios. Não inferir metas a partir de resultados históricos nem ajustar critérios após o teste para acomodar falhas. Registrar unidade, método, massa/carga, ambiente, tolerância, fonte de evidência, responsável, data e decisão. Os valores não estão definidos nesta revisão.

| Indicador | Meta / condição de aceite | Método de verificação a acordar |
|---|---|---|
| Tempo de resposta do portal | A definir | Latência em fluxos representativos, percentis e carga acordados |
| Tempo de resposta das pesquisas | A definir | Consultas, filtros, massa e concorrência representativos |
| Usuários simultâneos | A definir | Carga concorrente, taxa de erros e estabilidade dos serviços |
| Volume de registros por instrumento | A definir | Massa sintética representativa e consistência de consulta/publicação |
| Volume de registros por importação | A definir | Quantidade e tamanho de arquivos, tipos e distribuição de dados |
| Tempo de processamento da importação | A definir | Duração, vazão, contagens conciliadas e consumo de recursos |
| Tempo de atualização dos índices | A definir | Defasagem entre publicação e geração consultável |
| Limites de recursos, erros e disponibilidade | A definir | CPU, memória, armazenamento, filas, taxa de falhas e sondagens por serviço |
| RPO — perda máxima aceitável de dados | A definir | Idade do ponto recuperável e conciliação após restauração |
| RTO — tempo máximo de recuperação | A definir | Ensaio cronometrado de recuperação e verificação dos fluxos |
| Acessibilidade | A definir | Critérios aplicáveis, escopo de avaliação e método com evidências |
| Período de estabilização operacional | A definir | Intervalo de monitoramento e recorrência de verificações após implantação |
| Gatilhos quantitativos de reversão | A definir | Limites e janela de observação para erros, indisponibilidade e desempenho |

As condições qualitativas de segurança e integridade do portão de liberação continuam obrigatórias. A aprovação das metas não constitui aprovação da implantação.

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

A ordem inicial é configuração (TASK-027), identidade e permissões (TASK-028, começando pelos mecanismos e regras), instrumentos (TASK-024), registros (TASK-025) e importação (TASK-026), concluindo portal integrado (TASK-023). Completar os testes de acesso nos canais efetivamente exercitados após os domínios, incluindo importação e publicação. Os diagnósticos e correções podem ocorrer em paralelo, sem dispensar o aceite integrado.

## 4. Validações transversais e correções

| Controle | Tarefa | Evidência esperada |
|---|---|---|
| SEC-01 — Segurança | TASK-029 | Revisão dos controles de identidade, autorização, sessões, entradas e uploads, configurações, dependências/imagens, segredos, comunicação e exposição de dados; achados classificados com medidas corretivas e reteste autorizado. |
| FIX-01 — Correções/regressão | TASK-030.01 a TASK-030.03 | Backlog rastreável dos erros, testes de reprodução, correção e validação de regressão. Executar novamente fluxos críticos integrados no candidato final; mudanças posteriores exigem reteste proporcional. |
| PERF-01 — Capacidade | TASK-031.01 | Metas previamente aprovadas de volume, latência, concorrência e recursos; medir portal e importação representativa, filas, worker, indexação e comportamento sob falhas/carga, sem esgotar produção. |
| REC-01 — Continuidade | TASK-031.02 | Backup/restauração coerentes de PostgreSQL, MongoDB e S3, referências, snapshots, índices reconstruídos e jobs recuperáveis; verificar RPO/RTO aprovados e integridade após restauração. Ensaiar falhas entre checkpoints e gravações, conciliar contagens e referências e verificar retomada sem perda silenciosa, corrupção ou duplicação indevida conforme contrato. |
| OPS-01 — Ambiente | TASK-032.01 e TASK-032.02 | Implantação de homologação representativa com identidade, TLS, configurações e segredos próprios, migrações, serviços/healthchecks, monitoramento, alertas e responsáveis; plano de reversão ensaiado com dados isolados. Confirmar topologia inicial e disponibilidade efetiva de cada dependência. |

### 4.1. Auditoria (TASK-020, TASK-028 e TASK-029)

Cenários transversais adicionais, todos pendentes. Verificar as operações do escopo existente e o contrato de auditoria: vinculação ao ator autenticado ou processo de serviço, ação, alvo, resultado, data/hora e identificador correlacionável quando aplicável. Registrar discrepâncias, proteger dados pessoais e segredos e tratar ausência de rastreabilidade crítica como achado de segurança. Não registrar cargas de dados sensíveis desnecessárias.

| ID | Cenário e resultado esperado |
|---|---|
| AUD-01 | Operações administrativas e configuração: evidência correlacionável das mudanças e autoria; acesso conforme permissão. |
| AUD-02 | Alterações de instrumentos e registros: identificar ação, objeto e resultado, preservando rastreabilidade. |
| AUD-03 | Importação: correlacionar operador, instrumento, job, resultado e contagens; rastrear falhas e retomadas sem expor conteúdo restrito. |
| AUD-04 | Revisão, aprovação, publicação e retirada: correlacionar transições, versão e responsável. |
| AUD-05 | Alterações de usuários, concessões e revogação: identificar autor, alvo, ação e resultado; validar negativas conforme política existente. |
| AUD-06 | Proteção dos registros de auditoria: negar consulta e alterações indevidas; verificar acesso, integridade e retenção conforme política aprovada, sem disponibilizar segredos ou dados pessoais desnecessários. |

### 4.2. Disponibilidade dos componentes e topologia (TASK-032.02)

A resposta de `/ready` isoladamente não comprova disponibilidade funcional. Verificar os mecanismos existentes e executar sondagens e fluxos autorizados para cada dependência, registrando evidências e lacunas. Criar funcionalidades ou endpoints novos somente se um achado justificar e houver autorização.

| Componente | Evidência mínima em homologação |
|---|---|
| Frontend | Navegação e comunicação com API no endereço esperado. |
| FastAPI | Disponibilidade e operações críticas, negativas e tratamento de falhas. |
| PostgreSQL | Conectividade, persistência e consistência de controles/referências. |
| MongoDB | Armazenamento e recuperação de registros e snapshots coerentes. |
| Redis | Comunicação e processamento das mensagens conforme contrato. |
| Meilisearch | Busca, geração publicada e atualização/reconciliação de índices. |
| S3/MinIO | Armazenamento e recuperação de objetos autorizados; negativa de acesso indevido. |
| Workers | Execução e recuperação de jobs existentes, filas e erros observáveis. |
| CyberArk/gov.br | Autenticação real, sessão, retorno e revogação em ambiente autorizado. |

Registrar resultado por componente e testar fluxos dependentes. Se a topologia inicial adotar múltiplas réplicas, validar em ambiente representativo a concorrência, sessões e autorização consistentes, publicação/indexação, processamento de jobs, ausência de duplicação indevida e recuperação após falha de réplica. Se não adotar, registrar a topologia aprovada, justificar a não aplicabilidade e não alegar validação de múltiplas réplicas.

Testes em ambientes conectados e auditorias ativas exigem escopo e autorização adequados. Não registrar credenciais ou dados pessoais em evidências. Não declarar ausência absoluta de vulnerabilidades com base em uma única ferramenta ou conjunto de testes.

## 5. Portão de liberação e estabilização (TASK-033)

### 5.1. Autorização prévia (TASK-033.01)

Todos os critérios são pendentes até apresentação e aceite de evidências sobre o candidato final. A autorização é do responsável pelo projeto; o Codex não aprova a própria liberação.

- [ ] Os seis domínios críticos, incluindo importação de registros, foram homologados no escopo existente e aprovado.
- [ ] Todos os testes críticos e de regressão pertinentes foram executados e aprovados no candidato.
- [ ] Não há erros bloqueadores, vulnerabilidades altas/críticas abertas ou riscos impeditivos de segurança, integridade e acesso.
- [ ] Identidade institucional, permissões, sessões e proteção de conteúdo não autorizado foram verificadas em todos os canais disponíveis.
- [ ] Metas acordadas de desempenho, capacidade e acessibilidade foram atendidas.
- [ ] Auditoria crítica e proteção dos seus registros foram comprovadas; disponibilidade dos componentes e topologia efetiva foram verificadas.
- [ ] Backup, restauração, recuperação de jobs e reversão foram ensaiados e aceitos.
- [ ] A configuração do ambiente alvo, migrações, monitoramento e alertas foram validados; responsáveis operacionais identificados.
- [ ] Licença, avisos de autoria e documentação de distribuição do candidato foram conferidos conforme RE-01 e DEC-009; pendências impeditivas encaminhadas aos responsáveis antes da autorização.
- [ ] Pendências residuais não bloqueadoras têm impacto, mitigação, responsável e prazo aprovados; nenhum critério crítico foi dispensado.
- [ ] Candidato (commit, imagens e configuração sanitizada) identificado, evidências e plano de implantação aceitos; responsáveis, janela, gatilhos de reversão e período de estabilização acordados; autorização explícita registrada antes da implantação.

### 5.2. Implantação e smoke tests (TASK-033.02)

Após a autorização, implantar somente o candidato identificado, seguindo a janela e o procedimento aprovados. Registrar responsáveis e resultados. Smoke tests de produção devem ser não destrutivos: usar apenas consulta, identidades e fixtures autorizadas/preparadas, sem importar arquivos reais, editar, publicar ou excluir acervos como teste. Validar operações de escrita e falhas em homologação representativa antes da liberação.

| ID | Verificação pós-implantação | Resultado esperado |
|---|---|---|
| SMK-01 | Frontend, API e disponibilidade por dependência | Serviços e fluxos críticos respondem; sem depender apenas de `/ready`. |
| SMK-02 | Portal, catálogo, pesquisa e detalhes de referência | Conteúdo publicado autorizado recuperado corretamente; rascunho/restrito não exposto. |
| SMK-03 | Login, sessão e negativas com identidades autorizadas | Integração real funciona, permissões observadas e acesso indevido negado. |
| SMK-04 | Consultas administrativas de instrumentos, registros e configuração | Dados e parâmetros esperados disponíveis conforme autorização; sem alterações. |
| SMK-05 | Consulta autorizada de status de importação/jobs, workers, índices e objetos de referência | Estados coerentes, sem falhas impeditivas ou exposição de artefatos; processamento disruptivo somente em homologação. |
| SMK-06 | Logs, auditoria, alertas e indicadores operacionais | Sinais disponíveis e correlacionáveis, sem segredos; limites acordados respeitados. |

Se qualquer resultado crítico falhar, interromper o avanço e acionar os responsáveis. Gatilhos de reversão: indisponibilidade de fluxo crítico, exposição ou acesso indevido, corrupção/perda ou inconsistência não controlada de dados, falha impeditiva de migração/integração/importação, falha de smoke test crítico ou violação dos limites e janelas acordados de erros, latência ou disponibilidade. Conter incidentes imediatamente; executar a reversão/recuperação aprovada quando indicada, preservando dados e evidências, sem presumir reversão automática segura de migração. Registrar decisão e resultado; nova tentativa exige revalidação e autorização.

### 5.3. Monitoramento e encerramento da estabilização (TASK-033.03)

Antes da implantação, nomear responsável pelo projeto (aceite/autorização), responsável técnico (candidato e evidências), responsável operacional (implantação, monitoramento, incidentes e reversão) e responsáveis por segurança e pelos fluxos funcionais (validação dos controles e aceite). Nomes, contatos operacionais, suplências, janela e período permanecem a definir pelo projeto; não incluir segredos no documento.

Durante o período acordado, acompanhar disponibilidade por componente e fluxo, erros, desempenho, filas/jobs de importação, índice, integridade, auditoria, alertas, incidentes e continuidade. Registrar verificações recorrentes e pendências com impacto, mitigação e responsável. Encerrar somente com smoke tests aprovados, metas atendidas no período, ausência de bloqueadores, vulnerabilidades altas/críticas abertas e gatilhos ativos, riscos residuais não impeditivos aceitos e evidências revisadas pelos responsáveis. O responsável pelo projeto deve registrar aceite operacional explícito; se não houver condições, manter estabilização aberta ou executar reversão/revalidação conforme decisão registrada.

Não há autorização de implantação nem aceite operacional neste documento.

## 6. Registro mínimo de evidência

Para cada cenário/controle, registrar: ID; tarefa; revisão/imagem; ambiente e massa; comando ou passos; resultado esperado e observado; situação (pendente, aprovado, reprovado, bloqueado ou não aplicável com justificativa aprovada); referência ao relatório sanitizado; responsável e data do aceite. Em falha, registrar severidade, reprodução, tarefa de correção e resultado do reteste. Manter PROJECT_STATE.md como resumo e TASKS.md como backlog único; evitar duplicar logs extensos.
