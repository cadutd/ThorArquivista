# Tarefas do projeto

- Atualização: 2026-12-31 — consolidação TDS, etapa 3; revisão de prioridades antes da etapa 4.
- Origem: lacunas de [PROJECT_STATE.md](PROJECT_STATE.md) e objetivos/questões pendentes de [GOALS.md](GOALS.md).

Todos os itens têm situação **proposta, pendente de aprovação**; não há tarefa em execução ou compromisso comprovado. P0 estabelece a linha de base técnica; P1 prioriza o núcleo arquivístico; P2 trata complementação e homologação; P3 indica evolução posterior. Prioridades e dependências são sugestões, não prazos. Dependências indicam precedência preliminar para aceite; análises independentes podem avançar em paralelo. Confirmar cada lacuna com os responsáveis antes de implementar. Critérios abaixo não estão homologados; responsáveis e estimativas não foram aprovados. Os códigos OE, CS e RE remetem a GOALS.md.

## Preparação e estabilização — prioridade P0

Estas atividades são recortes iniciais de TASK-010, TASK-016 e TASK-017. Não substituem a homologação completa nem alteram a política de acesso vigente. Podem ocorrer em paralelo entre si e com a especificação de TASK-001 e TASK-005.

| ID | Descrição e lacuna de origem | Objetivos / sucesso | Dependências | Critério preliminar de aceitação | Aprovação |
|---|---|---|---|---|---|
| TASK-020 | Estabelecer linha de base dos controles de acesso, publicação e auditoria existentes (recorte de TASK-010). | OE-06, OE-09, OE-10; CS-07, CS-10, CS-13 | Nenhuma | Registrar revisão e ambiente isolado; executar amostras positivas e negativas de autorização, publicação, retirada e acesso a registros/imagens; registrar falhas, riscos e medidas corretivas necessárias, sem mudar a política vigente. | Proposta |
| TASK-021 | Estabelecer linha de base de integridade, backup e recuperação dos armazenamentos existentes (recorte de TASK-016). | OE-10, OE-13; CS-13, CS-15 | Nenhuma | Identificar fontes canônicas, referências, objetos e índices; documentar procedimentos existentes e ensaiar recuperação representativa com dados sintéticos em ambiente isolado, registrando limitações e riscos antes de mudanças de persistência. | Proposta |
| TASK-022 | Estabelecer linha de base reproduzível de regressão da revisão atual (recorte de TASK-017). | OE-07, OE-13; CS-08, CS-15 | Nenhuma | Registrar commit, ambiente e comandos; executar testes pertinentes, builds e fluxos críticos existentes em ambiente isolado; registrar resultados, falhas reproduzíveis e limitações, sem reaproveitar resultados históricos como evidência atual. | Proposta |

### Condição para iniciar implementação

Antes da implementação de novos módulos, consolidar TASK-020 a TASK-022 e obter aceite da linha de base pelo responsável, tratando impedimentos críticos de segurança, integridade e regressão. A condição não exige homologação institucional completa, metas finais de carga ou conclusão de TASK-010, TASK-016 e TASK-017. Especificações, planejamento e correções necessárias à estabilização podem avançar antes do aceite. Não utilizar produção nem dados reais para ensaios quando dados sintéticos forem suficientes.

## Núcleo arquivístico — prioridade P1

| ID | Descrição e lacuna de origem | Objetivos / sucesso | Dependências | Critério preliminar de aceitação | Aprovação |
|---|---|---|---|---|---|
| TASK-001 | Validar matriz de cobertura e especificar modelo conceitual de fundo, coleção, unidade de descrição, instrumento de pesquisa como produto intelectual, registro catalográfico, registro de autoridade, vocabulário controlado e objeto digital; perfis normativos, identificadores e limites de integração. Módulos próprios não identificados. | OE-01, OE-02, OE-03, OE-05, OE-13; CS-01, CS-02, CS-05, CS-16 | Nenhuma | Matriz e modelo conceitual aprovados, com entidades, relações, cardinalidades, identificadores, regras de integridade e mapeamento ao modelo existente, distinguindo recursos reutilizáveis e lacunas; avaliar compatibilidade e migração. Registrar decisões de modelo e ratificação/revisão das escolhas observadas em DECISIONS.md antes de modificar persistência. | Proposta |
| TASK-002 | Implementar descrição multinível, distinguindo fundos e coleções, com níveis, códigos de referência, proveniência, vínculos, reorganização e navegação interna. | OE-01, OE-03; CS-01 | TASK-001 | Representar fundo e coleção com múltiplos níveis; criar, editar e reorganizar unidades preservando contexto, identificadores e relações conforme regras aprovadas. | Proposta |
| TASK-003 | Implementar autoridades de pessoas, famílias, entidades, custodiadores e funções, com formas autorizadas, variantes, papéis e relações reutilizáveis. Gestão integrada não identificada. | OE-03; CS-02 | TASK-001 | Reutilizar autoridade em descrições distintas, distinguir papéis e consultar variantes e relações sem duplicar a entidade. | Proposta |
| TASK-004 | Implementar vocabulários controlados e pontos de acesso: termos, hierarquia, variantes e equivalências compartilhados. | OE-03, OE-07; CS-02, CS-08 | TASK-001 | Cadastrar e relacionar termos, reutilizá-los entre acervos e recuperar descrições por pontos de acesso conforme perfil aprovado. | Proposta |
| TASK-005 | Especificar instrumentos como produtos intelectuais: tipos, autoria, abrangência, seleção, relações com descrições, versões e formatos. Cadastro configurável não comprova esse modelo. | OE-05, OE-06; CS-05, CS-06, CS-07 | TASK-001 | Aprovar cenários de guia, inventário, catálogo e índice, regras de seleção/atualização e distinção entre coleção, formulário e instrumento publicado. | Proposta |
| TASK-006 | Elaborar e gerar instrumentos navegáveis e documentos consolidados para download/impressão, reutilizando editorial e snapshots. | OE-05, OE-06; CS-05, CS-07 | TASK-002, TASK-003, TASK-004, TASK-005 | Publicar inventário ou catálogo com abrangência, autoria, versão e vínculos; gerar documento autorizado; revisar preservando edição aprovada e sinalizar necessidade de atualização. | Proposta |
| TASK-007 | Incorporar instrumentos preexistentes como produtos editoriais associados ao acervo. Fluxo completo não identificado. | OE-05, OE-08; CS-06, CS-10 | TASK-005 | Incorporar arquivo autorizado, registrar autoria/edição/abrangência e vínculo ao acervo; localizar no catálogo e permitir ou negar acesso conforme política. | Proposta |

## Complementação e homologação — prioridade sugerida P2

| ID | Descrição e lacuna de origem | Objetivos / sucesso | Dependências | Critério preliminar de aceitação | Aprovação |
|---|---|---|---|---|---|
| TASK-008 | Completar catalogação configurável: tipos/relacionamentos necessários, edição em lote, qualidade e deduplicação; confirmar limites do CRUD atual. | OE-02, OE-04; CS-03, CS-04 | TASK-001 | Configurar duas coleções distintas sem alterar código; validar campos e relações; executar lote e tratar duplicidades com relatório conforme regras aprovadas. | Proposta |
| TASK-009 | Ampliar descoberta com navegação hierárquica/contextual, autoridades, termos e visualizações adequadas. Busca e facetas atuais são parciais. | OE-07; CS-08 | TASK-002, TASK-003, TASK-004 | Consultas conhecidas recuperam resultados e contexto corretos; navegar entre níveis e relacionados respeitando acesso; validar visualizações acordadas. | Proposta |
| TASK-010 | Após a linha de base TASK-020, homologar acesso, direitos, curadoria, auditoria e retenção; decidir eventual consulta anônima ampliada e verificar não exposição em todos os canais. | OE-06, OE-08, OE-09, OE-10; CS-07, CS-10, CS-13 | TASK-020 | Matriz institucional aprovada e testes positivos/negativos em APIs, busca, imagens, derivados, exportações e documentos; demonstrar retirada e auditoria. Preservar política vigente até decisão expressa. | Proposta |
| TASK-011 | Ampliar representações além de imagens/capas: documentos textuais, áudio, vídeo, derivados e referências preservacionais; definir contratos entre sistemas. | OE-08, OE-12; CS-09, CS-10, CS-12 | TASK-001, TASK-010 | Vincular e consultar amostras dos formatos aprovados, validar visualização/download e negativa por URL direta; documentar integração sem assumir funções de RDC-Arq. | Proposta |
| TASK-012 | Executar migração piloto da Base Temática Migrantes ou equivalente com conciliação, exceções, hierarquias, autoridades, termos, objetos e identificadores. Importação genérica não comprova migração institucional. | OE-04, OE-12; CS-04, CS-11 | TASK-002, TASK-003, TASK-004, TASK-008, TASK-010 | Conciliar contagens, identificadores, hierarquias, relações e amostras; relatar perdas/exceções, demonstrar reversão segura e obter aceite do piloto. | Proposta |
| TASK-013 | Especificar e validar intercâmbio, exportação estruturada, APIs e coleta; formatos e protocolos dependem de definição. | OE-12; CS-11, CS-12 | TASK-001, TASK-010 | Contratos e mapeamentos aprovados; intercâmbio representativo preserva identificadores, metadados e relações e impede saída de informação restrita. | Proposta |
| TASK-014 | Completar difusão com páginas/exposições e narrativas configuráveis, além da identidade e portal existentes. | OE-11; CS-14 | TASK-010 | Configurar outra identidade institucional e publicar página/exposição que referencie somente conteúdo elegível sem alteração de código. | Proposta |
| TASK-015 | Homologar CyberArk e implantação OKD ou alternativa aprovada, incluindo TLS, segredos, sessões, migrações e isolamento. Manifests não comprovam rollout. | OE-09, OE-13; CS-10, CS-15 | TASK-010 | Registrar ambiente e revisão; demonstrar login real, retorno seguro, revogação, autorização e saúde dos serviços com atalhos dev/test desligados, sem divulgar segredos. | Proposta |
| TASK-016 | Definir e ensaiar recuperação consistente SQL/MongoDB/S3, reconciliação de índices e retomada de jobs, com RPO/RTO e responsabilidades. | OE-10, OE-13; CS-13, CS-15 | TASK-021 | Metas aprovadas; restaurar massa isolada e comprovar referências, snapshots, objetos, reindexação e retomada sem exposição indevida; registrar resultados e limites. | Proposta |
| TASK-017 | Reproduzir validação da revisão atual: suíte isolada, builds, fluxos representativos, acessibilidade, carga e múltiplas réplicas com metas acordadas. Relatos históricos não validam a árvore atual. | OE-07, OE-13; CS-08, CS-15 | TASK-022 | Relatório com revisão, ambiente, dados sintéticos, metas e resultados; registrar falhas e evidências de acessibilidade, capacidade e controles em múltiplas réplicas. Não reutilizar contagens históricas. | Proposta |
| TASK-018 | Consolidar aceite institucional e plano de transição dos legados, sem desativação antecipada. | OE-01 a OE-13; CS-01 a CS-16 | TASK-001 a TASK-017, TASK-020 a TASK-022 | Matriz homologada, pilotos aprovados, continuidade demonstrada e pendências residuais aceitas formalmente antes da autorização de transição. | Proposta |

Dependências de TASK-010 em outros itens significam aprovação prévia das regras de acesso e dos controles aplicáveis ao respectivo escopo; a verificação integrada de todos os canais, incluindo os que serão implementados, permanece exigida para concluir TASK-010 e TASK-018. Dessa forma a homologação final não bloqueia a própria construção dos canais a homologar.

## Evolução posterior — prioridade sugerida P3

| ID | Descrição e origem | Objetivos | Dependências | Critério preliminar de aceitação | Aprovação |
|---|---|---|---|---|---|
| TASK-019 | Avaliar IA complementar conforme questão pendente 9 de GOALS.md; não há compromisso de implantação nem lacuna funcional comprovada nesta revisão. | OE-04, OE-07, OE-13; RE-11 | TASK-001, TASK-010 | Parecer sobre caso de uso, custos, privacidade, avaliação e supervisão profissional; implementação exige aprovação específica e não condiciona substituição inicial. | Proposta |

## Decomposição e execução incremental

- [GOALS.md](GOALS.md) define objetivos e critérios de sucesso; [PLANS.md](PLANS.md) organizará os marcos de evolução na etapa 4, sem repetir este backlog.
- TASK-001 precede alterações de esquema, migrações ou mudanças no modelo de persistência relativas ao núcleo arquivístico. O modelo deverá distinguir os conceitos de negócio e mapear a estrutura existente antes de decidir sua implementação física. TASK-005 detalha as regras dos instrumentos de pesquisa.
- Antes de implementar uma tarefa ampla, detalhar somente a especificação pertinente em `docs/specifications/` e, quando a complexidade justificar, o plano de implementação em `docs/plans/`. Dividir a execução em entregas pequenas, verificáveis e rastreáveis ao ID original, preservando contratos e funcionalidades existentes.
- Cada incremento deve ter escopo, dependências, critérios de aceite e testes pertinentes delimitados; atualizar apenas os documentos afetados. Não reanalisar todo o sistema para cada incremento.

## Controle de aprovação

Não foram identificados itens aprovados, impedimentos de tarefas em execução ou entregas funcionais concluídas que devam ser criados retrospectivamente. Ao aprovar, registrar responsável, data, escopo e referência de aceite mantendo o ID. A conclusão desta consolidação documental não significa conclusão das tarefas propostas. Decisões existentes e limites de evidência estão em [DECISIONS.md](DECISIONS.md).
