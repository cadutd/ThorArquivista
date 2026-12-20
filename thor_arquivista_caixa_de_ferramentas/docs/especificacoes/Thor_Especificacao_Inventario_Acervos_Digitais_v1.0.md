# Thor Arquivista - Caixa de Ferramentas de Preservação Digital
## Especificação funcional e técnica: Inventário de Acervos Digitais

| Identificação | Descrição |
| --- | --- |
| Versão da especificação | 1.0 |
| Data | 20/12/2026 |
| Projeto | Thor Arquivista - Caixa de Ferramentas de Preservação Digital |
| Autor do software | Carlos Eduardo Carvalho Amand |
| Destinatário | Codex - implementação no repositório existente |
| Repositório | https://github.com/cadutd/ThorArquivista |
| Licença | Manter a licença e os avisos de autoria vigentes no repositório (AGPL v3 ou posterior, conforme cabeçalhos consultados). |

## 1. Instruções ao Codex

Implementar um novo módulo de inventário persistente, integrado ao aplicativo desktop existente, sem criar uma aplicação independente e sem substituir a arquitetura atual. Antes de modificar o código, ler os AGENTS.md aplicáveis, os README, os testes, as configurações, os padrões de checkpoint já utilizados pelo projeto, o Worker e os painéis existentes.

A especificação toma como referência os arquivos do repositório consultados na elaboração: `thor_arquivista_caixa_de_ferramentas/core/worker.py`, `core/jobstore.py`, `core/scripts_map.py`, `ui/panels/duplicate_analysis.py`, `scripts/duplicate_finder.py` e `README.md` (caminhos relativos à pasta da aplicação). Conferir o estado efetivo da branch local antes de implementar.

Reutilizar componentes existentes quando compatíveis. Os nomes de novos módulos, tabelas e flags indicados neste documento são um contrato proposto e podem ser ajustados aos padrões atuais do projeto, desde que o comportamento e os critérios de aceitação sejam preservados e as alterações sejam documentadas.

Manter Python 3.13.5 como referência do ambiente de desenvolvimento, Windows 11 e ttkbootstrap 1.18.1 (conferir requisitos efetivos da branch); preservar funcionamento em Linux. Não introduzir um serviço de banco de dados, dependências pesadas ou aplicação web. Preservar compatibilidade com scripts executados autonomamente por CLI e via Worker. Utilizar UTF-8, nomes de identificadores e mensagens de log sem emojis ou glifos especiais; não descaracterizar nomes originais dos arquivos, inclusive Unicode.

## 2. Contexto e objetivo

O módulo será utilizado para inventariar grandes volumes de arquivos digitais existentes em storages de instituições arquivísticas, particularmente projetos de digitalização acumulados ao longo dos anos, em que o mesmo conteúdo pode existir com nomes diferentes e em diretórios distintos.

O inventário deverá constituir uma base persistente de informações sobre o acervo digital. Na geração inicial, cada arquivo regular elegível será lido integralmente para calcular SHA-256. As informações obtidas serão armazenadas em SQLite, permitindo consultas, exportações e análises posteriores sem acesso ao storage original.

A arquitetura deve separar:

1. Inventário: coleta de metadados e hashes na origem.
2. Análise: consultas realizadas sobre o banco de dados, inclusive futura identificação de duplicatas.
3. Planejamento: seleção e simulação de ações futuras de tratamento.
4. Execução: eventual intervenção no storage, sujeita a autorização e revalidação independente.

O escopo de implementação deste documento é exclusivamente o item 1, incluindo a consulta e a portabilidade da base do inventário. Não implementar um mecanismo de exclusão, quarentena, deduplicação física, dashboard de duplicatas ou planejamento de tratamento nesta entrega. O inventário não autoriza eliminação de documentos arquivísticos nem classifica o valor arquivístico das cópias.

## 3. Princípios

- O storage de origem é somente leitura para este módulo: não criar arquivos auxiliares, renomear, mover, excluir ou modificar objetos originais. A leitura pode produzir efeitos de acesso decorrentes do próprio sistema de arquivos, como atualização de atime.
- Banco, logs, checkpoints e exportações ficam fora das raízes inventariadas, preferencialmente em SSD local.
- SHA-256 completo é obrigatório para todo arquivo elegível no inventário inicial e no modo completo. Não usar hash parcial ou apenas tamanho como substituto.
- Identificar cada ocorrência pelo identificador da raiz e pelo caminho relativo, nunca apenas pelo hash ou pelo nome.
- Tratar falta de acesso, leitura incompleta, alteração durante o processamento e falha de rede como situações explícitas, nunca como ausência confirmada de arquivos.
- Consultas ao inventário e exportações usam somente o SQLite; não devem validar, abrir ou resolver caminhos da origem.
- A data e a cobertura do inventário precisam acompanhar os resultados. Inventário não equivale a um snapshot transacional do sistema de arquivos.
- Preservar o histórico de inclusões, alterações, remoções observadas e verificações, sem transformar a base no repositório dos próprios documentos.

## 4. Arquitetura

```text
Storage(s) de origem (somente leitura)
        |
        | enumeracao, metadados, SHA-256
        v
Script inventory_acervos.py <--- Worker / JobStore JSON
        |
        | transacoes e checkpoint persistente
        v
Inventario SQLite (disco local)
        |
        +--> Consulta e resumo de cobertura (offline)
        +--> Exportacao CSV / copia SQLite (offline)
        +--> Futuro modulo de analise de duplicatas (offline)
```

### 4.1. Componentes propostos

| Componente | Responsabilidade |
| --- | --- |
| `scripts/inventory_acervos.py` | CLI autônoma: criação, atualização, verificação, resumo, exportação e backup. |
| `scripts/inventory/` ou pacote de domínio equivalente | Serviços reutilizáveis de persistência, migrações, varredura, cálculo de hash, histórico, exportação e consultas. Garantir importação também pela CLI direta. |
| `ui/panels/acervo_inventory.py` | Painel ttkbootstrap seguindo a assinatura existente `create_panel(parent, enqueue_cb, close_cb=None)`, se confirmada na branch. |
| `core/scripts_map.py` | Mapear o novo tipo de job `ACERVO_INVENTORY` ao script e construir argv. |
| `core/worker.py` / controle do Worker | Integrar retomada, interrupção, progresso, logs, estados e tratamento de erros ao fluxo existente. |
| `core/config.py` | Configuração de diretório local de inventários e parâmetros padrão, respeitando compatibilidade com configurações anteriores. |
| `ui/main_window.py` | Incluir acesso ao módulo no menu Tarefas. |
| `tests/` | Testes unitários, de integração, regressão e escala. |

O SQLite será exclusivamente o banco dos inventários. Não migrar o JobStore JSON para SQLite. Cada banco representa um inventário lógico independente, com uma ou mais raízes cadastradas.

Usar `sqlite3`, `hashlib`, `os.scandir`, `pathlib`, `csv`, `argparse`, `uuid`, `datetime` e outras bibliotecas padrão. Reutilizar rotinas de hashing/checkpoint existentes quando atenderem às regras desta especificação.

## 5. Requisitos funcionais

| ID | Requisito | Prioridade |
| --- | --- | --- |
| RF-01 | Criar inventário SQLite com identificação, descrição e uma ou mais raízes. | Obrigatória |
| RF-02 | Inventariar recursivamente os arquivos regulares de cada raiz, coletar metadados e calcular SHA-256 completo. | Obrigatória |
| RF-03 | Atualizar inventário incrementalmente, distinguindo inclusões, alterações, ausências e erros. | Obrigatória |
| RF-04 | Executar nova varredura completa, sem reutilizar hashes de execuções anteriores. | Obrigatória |
| RF-05 | Executar inventário de verificação, comparando o SHA-256 recalculado com o último hash válido registrado, mantendo evidência anterior. | Obrigatória |
| RF-06 | Enfileirar tarefas longas no Worker, controlar pausa, retomada, cancelamento e recuperação após interrupção. | Obrigatória |
| RF-07 | Configurar exclusões, limites de leitura e parâmetros de processamento. | Obrigatória |
| RF-08 | Consultar e filtrar registros, histórico e cobertura sem acesso à origem. | Obrigatória |
| RF-09 | Exportar inventário em CSV, inclusive formato de compatibilidade com o atual `duplicate_finder.py`. | Obrigatória |
| RF-10 | Abrir um inventário SQLite existente e gerar uma cópia portátil consistente. | Obrigatória |
| RF-11 | Registrar os resultados de todas as execuções, erros e mudanças observadas. | Obrigatória |
| RF-12 | Disponibilizar uma interface de consulta documentada para módulos futuros, exclusivamente baseada em SQLite. | Obrigatória |

### 5.1. Cadastro do inventário e raízes

O cadastro deve permitir informar nome do inventário, descrição opcional, código ou nome do storage, raiz e rótulo do diretório/projeto. Um inventário pode reunir diversas raízes do mesmo storage ou de storages diferentes. Cada raiz recebe UUID persistente. A identificação do storage nesta versão é declarada pelo operador, não presumida a partir de letras de unidade ou nomes de montagem.

Exemplos:

| Storage | Raiz | Rótulo |
| --- | --- | --- |
| STORAGE-01 | `B:/Digitalizacao/Projetos_2010_2015` | Projetos 2010 a 2015 |
| STORAGE-01 | `B:/Digitalizacao/Projetos_2016_2020` | Projetos 2016 a 2020 |
| STORAGE-02 | `//servidor/acervo/Projetos_2021_2026` | Projetos 2021 a 2026 |

Aceitar caminhos locais, unidades mapeadas, UNC no Windows e pontos de montagem no Linux. Não armazenar credenciais. Antes de iniciar, verificar acessibilidade e alertar sobre raízes repetidas, aninhadas ou aparentemente equivalentes. Impedir sobreposição detectável; aliases que a plataforma não permita confirmar exigem conferência pelo operador. Não contabilizar o mesmo diretório duas vezes por configuração.

O caminho relativo é armazenado de forma independente do computador de leitura. Não alterar nomes reais, normalizar Unicode destrutivamente ou converter para minúsculas o caminho exibido. Definir chave de comparação conforme a semântica da raiz (sensibilidade a maiúsculas/minúsculas), conservar caminho original e tratar ambiguidades como erro. A chave deve impedir colisões silenciosas mesmo em volumes com comportamento de caixa não usual. Usar barras '/' como separadores lógicos, preservando caracteres literais válidos de cada plataforma. Rejeitar caminhos relativos que escapem da raiz. Não confundir barra invertida literal em nomes Linux com separador Windows.

Permitir acrescentar novas raízes. Não permitir alteração silenciosa da origem, política de exclusão ou identidade de uma raiz já publicada. Para alterar a seleção, cadastrar outra raiz em escopo não sobreposto, ou criar novo inventário. Para remapear uma raiz para outra montagem do mesmo storage, exigir confirmação explícita da identidade, manter caminho anterior no histórico e iniciar varredura completa. Não marcar removidos tendo por base um remapeamento cuja identidade não foi confirmada.

### 5.2. Opções de varredura

- Incluir subdiretórios recursivamente por padrão.
- Incluir arquivos ocultos por padrão; ignorá-los somente se configurado (atributo oculto no Windows e nomes iniciados por ponto, conforme semântica documentada).
- Permitir padrões de exclusão de nomes, caminhos relativos e extensões, documentando sintaxe glob e comportamento de caixa. Ex.: `*.tmp`, `cache/**`, `Thumbs.db`.
- Por padrão não seguir links simbólicos, junctions ou pontos de reanálise/montagens internas que possam atravessar a raiz, recursar indefinidamente ou acessar outro volume. Registrar ocorrências ignoradas; não abrir FIFO, dispositivos e outros objetos não regulares.
- Incluir arquivos de tamanho zero com SHA-256 válido.
- Não deduplicar caminhos que sejam hard links: representar as ocorrências, registrando identificador de arquivo e quantidade de links quando disponível. O volume contabilizado é lógico, não espaço físico efetivamente ocupado.
- Rejeitar banco, arquivos auxiliares, logs ou saídas do módulo dentro das raízes inventariadas. Usar validação de caminho capaz de detectar equivalências, quando possível.
- Registrar a configuração utilizada em cada execução para reprodutibilidade.

### 5.3. Modalidades

| Modo | Comportamento |
| --- | --- |
| Completo | Enumerar a raiz inteira e calcular novamente SHA-256 de todos os arquivos elegíveis, inclusive os já catalogados. |
| Incremental | Enumerar a raiz inteira; calcular hash de arquivos novos, alterados ou sem hash confiável; reutilizar hash anterior quando a assinatura de metadados for compatível. |
| Verificação | Enumerar a raiz inteira, recalcular SHA-256 de cada arquivo elegível e comparar com o último hash válido, registrando divergências, inclusões e ausências de forma explícita. |

O modo inicial será completo. O incremental será o padrão para atualizações. O modo verificação não é um processo completo de auditoria ou certificação de preservação: registra comparação com o inventário anterior, que pode não ser um manifesto de referência aprovado. Não interpretar divergência como corrupção confirmada (pode decorrer de alteração legítima). Não substituir o hash anterior sem preservar valor e data anteriores na trilha de mudanças. A publicação contém a última observação, não uma declaração de autenticidade. Para procedimentos futuros de verificação contra uma referência imutável, usar manifesto ou snapshot próprio.

A reutilização de hashes é uma otimização baseada em metadados e não prova fixidade. Registrar a origem do hash (calculado ou reutilizado) e a data da leitura integral. Jamais promover uma data de reutilização para data de cálculo.

## 6. Modelo de dados lógico

Usar tabelas com chaves primárias e estrangeiras, constraints, índices e versão do esquema (`PRAGMA user_version` ou migrações equivalentes). Os IDs de inventário, raízes e execuções devem ser UUIDs; registros de arquivos podem usar INTEGER PRIMARY KEY local, sempre associados ao UUID do inventário ao serem exportados. Datas de eventos em UTC ISO 8601 com precisão suficiente; timestamps do sistema de arquivos em nanossegundos INTEGER, quando disponíveis. Metadados de origem desconhecidos devem permanecer NULL. Não usar valores fictícios para datas ou tamanhos. SHA-256 em hexadecimal minúsculo com 64 caracteres, validado; nulo quando não houver hash utilizável.

### 6.1. inventario

Uma linha identificadora por banco.

| Campo | Tipo | Descrição |
| --- | --- | --- |
| id | TEXT PK | UUID do inventário. |
| nome | TEXT | Nome amigável. |
| descricao | TEXT | Observações. |
| criado_em | TEXT | Data de criação. |
| versao_thor | TEXT | Versão do programa criador. |

### 6.2. raizes

| Campo | Tipo | Descrição |
| --- | --- | --- |
| id | TEXT PK | UUID da raiz. |
| id_inventario | TEXT FK | Inventário proprietário. |
| storage | TEXT | Código ou nome atribuído ao storage. |
| rotulo | TEXT | Nome do escopo ou projeto. |
| caminho_raiz | TEXT | Caminho absoluto declarado. |
| plataforma_origem | TEXT | Windows ou Linux, conforme origem da configuração. |
| politica_json | TEXT | Exclusões e regras de comparação de caminhos. |
| criado_em | TEXT | Cadastro. |
| id_ultima_publicacao | TEXT FK NULL | Última execução publicada para esta raiz. |

Uma execução pode englobar várias raízes selecionadas. Para reduzir complexidade, adotar subexecução individual por raiz, agrupada pelo mesmo ID de job/operação. Uma raiz não selecionada não tem seus registros alterados. Registrar remapeamentos como eventos administrativos com caminho anterior e novo.

### 6.3. execucoes

| Campo | Tipo | Descrição |
| --- | --- | --- |
| id | TEXT PK | UUID da execução da raiz. |
| id_raiz | TEXT FK | Raiz processada. |
| id_operacao | TEXT | Identificação do agrupamento de raízes. |
| id_job | TEXT NULL | Associação opcional com JobStore. |
| modo | TEXT | completo, incremental ou verificacao. |
| status | TEXT | pendente, executando, interrompida, cancelada, concluida, concluida_com_erros ou falhou. |
| parametros_json | TEXT | Configuração congelada, inclusive caminho, política e versão. |
| iniciado_em | TEXT | Início. |
| atualizado_em | TEXT | Último checkpoint. |
| encerrado_em | TEXT NULL | Encerramento, quando aplicável. |
| publicado_em | TEXT NULL | Momento de publicação. |
| enumeracao_completa | INTEGER | 0/1; todas as áreas abrangidas foram enumeradas sem lacunas conhecidas. |
| contadores_json | TEXT | Resumo por status e ação, arquivos, bytes, erros, duração, taxa observada. |

Pausa do Worker é um estado do controle de processos. Pode não ser observada imediatamente pelo script. Uma execução abandonada em executando, após confirmação de que não existe processo proprietário ativo, deve ser recuperável como interrompida.

### 6.4. arquivos

Representa o estado publicado de cada ocorrência, mantendo registros de ocorrências desaparecidas para fins históricos.

| Campo | Tipo | Descrição |
| --- | --- | --- |
| id | INTEGER PK | Identificador local estável da ocorrência. |
| id_raiz | TEXT FK | Raiz associada. |
| caminho_relativo | TEXT | Caminho original relativo à raiz. |
| chave_caminho | TEXT | Chave de unicidade da ocorrência. |
| diretorio_relativo | TEXT | Diretório pai; vazio na raiz. |
| nome_arquivo | TEXT | Nome original. |
| extensao | TEXT | Último sufixo, sem ponto, normalizado para pesquisa. |
| tamanho_bytes | INTEGER NULL | Tamanho lógico observado. |
| mtime_ns | INTEGER NULL | Data de modificação da origem. |
| ctime_ns | INTEGER NULL | Timestamp ctime da plataforma; não denominar criação no Linux. |
| data_criacao_ns | INTEGER NULL | Data de criação quando realmente disponibilizada. |
| id_dispositivo | TEXT NULL | Identificador de dispositivo/volume, quando confiável. |
| id_arquivo_origem | TEXT NULL | Inode/ID equivalente quando disponível e confiável. |
| quantidade_links | INTEGER NULL | Número de hard links quando informado. |
| sha256 | TEXT NULL | Hash da última observação válida ou NULL quando a ocorrência atual não estiver confirmada. |
| origem_hash | TEXT NULL | calculado, reutilizado. |
| hash_calculado_em | TEXT NULL | Momento em que o conteúdo associado ao hash foi integralmente lido. |
| primeira_observacao_em | TEXT | Primeira observação. |
| ultima_observacao_em | TEXT | Última coleta efetiva no caminho. |
| id_execucao_publicacao | TEXT FK | Execução que publicou o estado atual. |
| status | TEXT | presente, removido, inacessivel, instavel ou nao_verificado. |

UNIQUE (`id_raiz, chave_caminho`). Para registros removidos, inacessíveis, instáveis e não verificados, preservar evidências anteriores na trilha de mudanças; limpar o hash utilizável da observação corrente, sem apagar suas versões históricas. O caminho não constitui identidade permanente de um documento: se um arquivo for substituído no mesmo caminho, registrar mudança; não deduzir continuidade arquivística.

### 6.5. observacoes_execucao

Área de trabalho persistente (staging/checkpoint), isolada do estado publicado. Deve conter o ID da execução, raiz, chave do caminho, os mesmos metadados observados em arquivos, hash válido, origem do hash, timestamps, status e identificador da passagem de enumeração. UNIQUE (`id_execucao, chave_caminho`).

Pode ser mantida temporariamente até a publicação e descartada transacionalmente depois, desde que a trilha de mudanças, contadores e erros permaneçam. Em execução interrompida, preservar para retomada. Não utilizar staging para consultas oficiais de duplicatas.

### 6.6. ocorrencias_execucao

| Campo | Tipo | Descrição |
| --- | --- | --- |
| id | INTEGER PK | Identificador local. |
| id_execucao | TEXT FK | Execução. |
| caminho_relativo | TEXT | Caminho afetado (vazio para a raiz). |
| etapa | TEXT | enumeracao, metadados, hash, publicacao, remapeamento etc. |
| categoria | TEXT | erro_permissao, erro_rede, desapareceu_durante_coleta, arquivo_instavel, link_ignorado, exclusao_configurada etc. |
| codigo_erro | TEXT NULL | errno/winerror ou classificação equivalente. |
| mensagem | TEXT | Detalhe legível, sem credenciais. |
| registrado_em | TEXT | Timestamp UTC. |
| id_passagem | TEXT NULL | Passagem em que ocorreu. |

Registrar erros de acesso e diretórios não enumerados; exclusões intencionais podem ser agregadas por regra para reduzir volume, mas devem constar das métricas. Em retomadas, distinguir ocorrências antigas das pendências da passagem final. Não contar erros recuperados como falhas atuais.

### 6.7. historico_alteracoes

| Campo | Tipo | Descrição |
| --- | --- | --- |
| id | INTEGER PK | Identificador local. |
| id_execucao | TEXT FK | Execução que observou a mudança. |
| id_arquivo | INTEGER FK | Ocorrência afetada. |
| tipo | TEXT | incluido, alterado, removido, reaparecido, status_alterado, divergencia_hash. |
| registrado_em | TEXT | Data UTC. |
| antes_json | TEXT NULL | Estado anterior relevante, inclusive hash, tamanho, data de cálculo, mtime e status. |
| depois_json | TEXT NULL | Novo estado observado. |

Não gravar uma cópia integral de todos os registros em toda varredura. Registrar apenas mudanças substantivas, evitando inflar o banco em milhões de linhas a cada atualização. O histórico fornece rastreabilidade de alterações e resumos, mas não precisa reconstruir integralmente todos os snapshots antigos. Um snapshot portátil deve ser gerado explicitamente quando precisar congelar uma versão completa.

### 6.8. Índices e contrato de consulta

Criar e medir ao menos:

- UNIQUE em arquivos(id_raiz, chave_caminho);
- índice em arquivos(status, sha256, tamanho_bytes);
- índices em arquivos(id_raiz, diretorio_relativo), arquivos(id_raiz, extensao);
- índice em arquivos(id_execucao_publicacao), execucoes(id_raiz, iniciado_em);
- índices de ocorrências/histórico por execução e por arquivo, conforme FKs;
- índice em staging(id_execucao, id_passagem).

Criar a view `vw_arquivos_analisaveis`, contendo apenas arquivos com status presente, tamanho não nulo, SHA-256 válido, vinculados à última publicação da respectiva raiz. Expor id_inventario, id_raiz, storage, rotulo, id_arquivo, caminho_relativo, diretorio_relativo, nome_arquivo, extensao, tamanho_bytes, sha256, origem_hash, hash_calculado_em, ultima_observacao_em, id_execucao_publicacao, publicado_em, status_execucao e enumeracao_completa. Documentar que podem coexistir datas de publicação diferentes por raiz e hashes reutilizados. Não confundir resultados de cobertura parcial com inventário integral.

Exemplo de consumo pelo futuro módulo (não implementar sua interface nesta entrega):

```sql
SELECT sha256, tamanho_bytes, COUNT(*) AS ocorrencias,
       (COUNT(*) - 1) * tamanho_bytes AS redundancia_logica_bytes
FROM vw_arquivos_analisaveis
GROUP BY sha256, tamanho_bytes
HAVING COUNT(*) > 1
ORDER BY redundancia_logica_bytes DESC;
```

A consulta não acessa a origem e identifica ocorrências binariamente idênticas segundo a evidência do inventário; redundância lógica não representa liberação física nem autorização de exclusão. Hard links, cópias de segurança, contextos documentais distintos e cobertura parcial devem ser considerados pelo futuro módulo.

## 7. Fluxo operacional

### 7.1. Criação

1. Usuário informa nome, descrição, caminho local do banco e raiz(es).
2. Validar formato, destino, acessibilidade, política e sobreposição de escopos.
3. Criar esquema versionado em SQLite, sem sobrescrever banco existente.
4. Cadastrar raízes, gerar a operação e enfileirar job completo.
5. Percorrer cada raiz em streaming, sem construir uma lista global de arquivos na RAM.
6. Coletar metadados e calcular SHA-256.
7. Persistir observações e ocorrências periodicamente.
8. Publicar resultado por raiz, em transação atômica.
9. Apresentar resumo e disponibilizar consulta e exportação.

### 7.2. Coleta e estabilidade

Para cada arquivo regular:

1. Observar metadados e validar que a entrada permanece dentro do escopo (sem seguir links indevidos).
2. Abrir no modo binário somente leitura. Usar mecanismos de no-follow seguros quando disponíveis, validar identidade do arquivo aberto com fstat e verificar novamente o caminho.
3. Calcular SHA-256 utilizando blocos de 1 MiB (configurável), sem carregar o arquivo integralmente em memória. Contabilizar bytes realmente lidos.
4. Obter metadados ao final da leitura e confrontar identidade, tamanho, mtime_ns, ctime_ns quando significativo e número de bytes lidos.
5. Se houver mudança, desaparecimento ou identidade incompatível, descartar o hash produzido; repetir no máximo o número configurado de tentativas (padrão: 1 nova tentativa).
6. Se persistir, registrar arquivo instável ou inacessível, sem hash atual, e continuar quando seguro.
7. Gravar resultado consistente em staging, associado à execução e passagem.

Esta validação reduz, mas não elimina, condições de corrida em storage ativo. Recomendar execução sobre snapshot somente leitura ou período com baixa alteração, quando a infraestrutura permitir. Não criar snapshots pelo Thor nesta entrega.

### 7.3. Atualização incremental

| Situação observada | Ação |
| --- | --- |
| Caminho novo ou anteriormente removido | Calcular SHA-256 completo; registrar inclusão ou reaparecimento. |
| Arquivo presente com tamanho, mtime ou identidade confiável alterada | Recalcular o hash; registrar mudança se substantiva. |
| Arquivo presente com assinatura compatível, hash válido e origem confiável | Reutilizar o hash, preservando a data original da leitura integral. |
| Arquivo sem hash válido, instável, inacessível, não verificado ou com metadados insuficientes/conflitantes | Tentar nova leitura completa. |
| Arquivo não encontrado após enumeração completa e válida da raiz | Marcar removido; conservar estado anterior no histórico. |
| Diretório inacessível, falha de rede ou enumeração incompleta | Não inferir remoção de caminhos não observados; marcar não verificados na publicação parcial. |

Assinatura mínima para reutilização: tamanho e mtime_ns exatos, acrescidos de identidade de arquivo, ctime_ns e/ou data de criação quando confiáveis e disponíveis. Se houver sinal de substituição, precisão inadequada ou incerteza relevante, recalcular. Não prometer detectar mudanças que preservem todos os metadados.

Renomeação ou movimentação será representada por saída do caminho anterior e inclusão do novo caminho. Não presumir uma relação de identidade pelo hash, embora hashes iguais permitam análise posterior.

### 7.4. Verificação

O modo verificação realiza leitura completa e compara com o último SHA-256 válido disponível (inclusive histórico quando pertinente, identificando a data usada). Registrar resultados: igual, divergente, novo/sem referência, removido quando confirmado, erro/inconclusivo. Incluir contagens no resumo. Quando o hash divergir, manter os dois valores e respectivas datas. Se uma ocorrência foi removida e recriada, identificar o contexto no resultado, sem presumir corrupção. Hash igual não comprova autenticidade ou ausência de outras mudanças arquivísticas.

### 7.5. Publicação e proteção contra ausência falsa

Escolha de implementação: staging incremental e publicação atômica por raiz, mantendo o último estado publicado disponível durante uma atualização, inclusive quando o Worker é interrompido.

- Ao iniciar, criar uma execução e um identificador de passagem.
- Observar a raiz e confirmar sua acessibilidade e identidade declarada; falha na raiz impede publicação destrutiva. Não converter todos os arquivos em removidos.
- Persistir staging com commits curtos. Cada raiz é publicada somente após encerrar a enumeração.
- Em enumeração completa, conciliar staging da passagem final com o estado anteriormente publicado. Marcar ausentes como removidos apenas se a raiz foi integralmente enumerada, não houve lacuna de cobertura conhecida e a política permaneceu a mesma. Tratar inconsistências detectadas como incompletude.
- Em enumeração parcial, publicar apenas observações confirmadas; ocorrências antigas não vistas passam a nao_verificado (conservar histórico e última observação anterior). Esta regra conservadora vale para a raiz inteira em caso de qualquer diretório não enumerado. Não marcar ausentes como removidos.
- Um erro de hash em arquivo enumerado deve gerar status inacessivel/instavel, sem invalidar a enumeração se sua presença foi confirmada.
- Para falha catastrófica, perda total de acesso, erro de banco, interrupção ou cancelamento antes da fase de publicação, preservar a última publicação; não aplicar resultados incompletos de staging.
- A última publicação, o histórico, as métricas e o status final da execução devem ser gravados na mesma transação. Se a transação falhar, efetuar rollback.
- Em operação com várias raízes, processar serialmente com publicação independente. Se houver falha em uma delas, mostrar raiz por raiz quais resultados foram publicados. Não apresentar a operação inteira como uma publicação única.

Mesmo após enumeração aparentemente completa, uma origem ativa pode mudar durante o percurso. Informar janela de observação e não tratar desaparecimento catalogado como autorização de eliminação.

## 8. Processamento, persistência e recuperação

### 8.1. Parâmetros operacionais iniciais

| Parâmetro | Padrão proposto | Observação |
| --- | --- | --- |
| Bloco de leitura | 1 MiB | Configurável. |
| Leituras simultâneas | 1 | Priorizar acesso sequencial e baixo impacto no storage. |
| Lote de persistência | 500 observações ou 5 segundos | O primeiro limite atingido; ajustar por benchmark. |
| Intervalo de progresso | 5 segundos | Evitar uma linha de log por arquivo bem-sucedido. |
| Novas tentativas por arquivo | 1 | Para erro transitório ou instabilidade; aplicar espera limitada. |
| Limite de leitura | Sem limite adicional | Permitir limite configurável em MiB/s; considerar bytes efetivamente lidos. |

Não é necessário implementar múltiplas threads de hashing nesta versão; uma única leitura por vez é o padrão obrigatório. Caso haja paralelismo no futuro, limitar fila interna e utilizar escritor SQLite único. O limite de leitura deve ser efetivo quando habilitado, não apenas um campo visual.

Evitar segunda leitura de conteúdo desnecessária, evitar `list(os.walk(...))`, evitar cálculos globais por arquivo, usar consultas SQL parametrizadas, cursores e lotes. Não gerar um arquivo de log PREMIS para cada arquivo inventariado sem necessidade. Registrar evento de execução conforme padrão PREMIS já adotado pelo Thor (sem inventar categoria normativa), diferenciando sucesso, sucesso parcial e falha; os detalhes por arquivo ficam no banco.

### 8.2. SQLite e concorrência

- Usar banco local, `PRAGMA foreign_keys=ON` em cada conexão, timeout de busy documentado e transações explícitas. Usar WAL com configuração de durabilidade apropriada (priorizar FULL) ou justificar modo equivalente mediante teste.
- Não usar WAL em compartilhamento SMB/NFS; rejeitar localizações de banco em rede detectáveis e apresentar instrução para uso local quando não puder determinar o tipo.
- Uma operação escritora por banco, com bloqueio entre processos que sobreviva à concorrência de CLI e UI. Usar mecanismos do sistema operacional ou padrão seguro existente, e não simples teste de existência de arquivo. Confirmar liberação por processo encerrado antes de retomar.
- Consultas de leitura podem coexistir com varredura; usar conexões próprias e transações de leitura consistentes. Não compartilhar conexão entre threads.
- Não manter transação de escrita aberta enquanto lê arquivo no storage ou durante pausa.
- Verificar versão e integridade de bancos importados; rejeitar versão futura incompatível. Migrações transacionais, com backup consistente antes de mudanças. Nunca executar SQL arbitrário fornecido pelo usuário ou por dados de importação.

### 8.3. Pausa e retomada

O Worker existente suspende ou retoma subprocessos e pode interrompê-los. Integrar sem alterar contratos dos jobs antigos:

- Pausa normal: interromper a atividade conforme controle existente; garantir que não haja escrita pendente inconsistente. Preferir pausa cooperativa em fronteiras de bloco/arquivo se necessária para não congelar transação SQLite; testar os mecanismos atuais no Windows e Linux.
- Retomada do processo suspenso: continuar de onde estava, sem novo job.
- Após parada, falha ou queda de energia: preservar os lotes confirmados e permitir retomar pela mesma operação/execução. Perder no máximo o trabalho não confirmado e o arquivo em leitura.
- Em retomada, iniciar nova passagem de enumeração desde a raiz. Revalidar metadados das observações concluídas no staging; reutilizá-las somente se ainda compatíveis com a política e modalidade. Em modo completo/verificação, pode reutilizar hashes calculados na mesma execução interrompida, nunca os de uma execução anterior; conservar data real da leitura. Reprocessar arquivos novos ou alterados. Não publicar observações que não sejam confirmadas na passagem final.
- Os parâmetros de escopo, política e modo da execução são imutáveis para retomada. Se alterados, criar nova execução. Oferecer retomada e novo início com confirmação, sem sobrescrever a publicação anterior.
- Se a operação multi-raiz já publicou uma raiz, a retomada não deve republicá-la. Retomar subexecuções pendentes/interrompidas. Evitar publicação duplicada por falha entre commit do SQLite e mudança de status no JobStore.
- Cancelar preserva staging para possível retomada ou descarte explícito. Descartar staging é operação restrita ao inventário local, não ao storage. A UI deve deixar clara a diferença.

O SQLite é autoridade quanto à publicação. O JobStore é autoridade quanto à fila e ao controle do processo. Inspecionar em especial as regras atuais de requeue/restart em core/worker.py para que não convertam silenciosamente uma ação de retomar em reinício que descarte o checkpoint.

### 8.4. Progresso e erros

Exibir fase atual, raiz, arquivos observados, arquivos processados, hashes calculados/reutilizados, arquivos ignorados, erros, bytes lidos, taxa média em MiB/s e tempo decorrido. Enquanto o total não estiver conhecido, exibir progresso indeterminado; não fazer uma varredura preliminar obrigatória só para calcular percentuais. Estimativa de tempo restante é opcional e deve ser rotulada como estimativa.

Usar logs no padrão existente [INFO], [WARN], [ERROR], [OK] e stdout/stderr capturados pelo Worker. Consolidar erros repetitivos no log, preservando detalhes em SQLite.

Sugestão de códigos de saída CLI: 0 para conclusão sem erros, 2 para conclusão publicada com erros, 1 para falha fatal (distinto de cancelamento controlado pelo Worker). Se o Worker atual tratar qualquer código não zero como erro, adaptar apenas o novo job para registrar explicitamente conclusão parcial, sem mudar a semântica dos jobs existentes. Pode usar status error do JobStore com mensagem "Inventário publicado com erros" e status correto no SQLite, se não houver estado parcial suportado; em nenhum caso mostrar sucesso integral para resultado parcial.

## 9. Interface gráfica

Adicionar o painel no menu Tarefas > Inventário de Acervos Digitais. Usar ttkbootstrap e componentes existentes, sem executar hashing, grandes consultas, importações ou exportações na thread gráfica.

Organizar em três abas ou seções, conforme padrão do Thor:

### 9.1. Inventário

- Campo de identificação e seletor de banco SQLite.
- Botões Criar inventário e Abrir inventário.
- Lista de raízes cadastradas com seleção múltipla, storage, rótulo, caminho, estado e data da última publicação.
- Adicionar raiz; configurar exclusões e parâmetros; confirmar antes de remapear.
- Seleção de modo: completo, incremental, verificação.
- Botão Executar inventário (envia à fila).
- Botão Retomar execução, habilitado somente para execução recuperável.
- Acesso ao Controle do Worker.
- Mostrar estados "Não inventariado", "Em processamento", "Publicado", "Publicado com erros" ou "Interrompido; publicação anterior mantida", conforme situação.

A abertura do banco e o uso da consulta não exigem a presença do storage. Se o inventário foi copiado de outro computador, não disparar validação automática de caminhos.

### 9.2. Consultar inventário

Exibir resumo dos dados publicados: raízes inventariadas, total de ocorrências presentes com hash, volume lógico presente, hashes calculados/reutilizados na última execução de cada raiz, removidos, inacessíveis, instáveis, não verificados, últimas publicações e cobertura. Diferenciar contagens do estado atual de contadores daquela execução. Exibir bytes exatos e, quando formatados, unidade coerente (GiB/TiB em base 1024).

Oferecer tabela paginada com filtros por raiz, diretório/prefixo de caminho, nome, extensão, status, intervalo de tamanho e SHA-256 exato. Pesquisa em nome e caminho deve preservar caracteres originais (parâmetros SQL). Ordenação controlada por campos permitidos. Paginação padrão de 200 registros, sem criar um item de interface por arquivo do inventário inteiro. Usar paginação por chave/cursores para volumes grandes. Informar se consulta usa pesquisa parcial potencialmente mais lenta; permitir cancelamento de consulta longa.

Mostrar detalhe de arquivo com metadados, hash, data da leitura integral, origem do hash e alterações registradas. Não permitir exclusão de arquivos; não abrir original ao clicar no registro.

### 9.3. Histórico e exportação

- Listar operações e execuções por raiz, com modo, data de início/fim, situação e métricas.
- Permitir consultar erros por categoria e caminho, selecionar registros e exportar.
- Exportar CSV completo ou filtrado, CSV compatível com duplicatas legado e histórico de erros.
- Gerar cópia portátil SQLite.
- Informar data da publicação e se a base é parcial, mista ou possui raízes não inventariadas.
- Confirmar substituição de arquivos de saída via modal. Não sobrescrever o próprio banco.

## 10. Interface de linha de comando

Proposta de CLI com subcomandos para tornar operações explícitas. Adaptar a forma ao padrão da branch se necessário. Executar exemplos a partir da pasta da aplicação.

```powershell
python scripts/inventory_acervos.py criar --banco "D:/Thor/inventarios/acervo.sqlite3" --nome "Acervo digital"
python scripts/inventory_acervos.py adicionar-raiz --banco "D:/Thor/inventarios/acervo.sqlite3" --storage "STORAGE-01" --raiz "B:/Digitalizacao/2015" --rotulo "Projeto 2015"
python scripts/inventory_acervos.py listar-raizes --banco "D:/Thor/inventarios/acervo.sqlite3"
python scripts/inventory_acervos.py executar --banco "D:/Thor/inventarios/acervo.sqlite3" --modo completo --todas-raizes --mostrar-progresso
python scripts/inventory_acervos.py executar --banco "D:/Thor/inventarios/acervo.sqlite3" --modo incremental --todas-raizes --limite-mib-s 50
python scripts/inventory_acervos.py executar --banco "D:/Thor/inventarios/acervo.sqlite3" --modo verificacao --id-raiz UUID_DA_RAIZ
python scripts/inventory_acervos.py retomar --banco "D:/Thor/inventarios/acervo.sqlite3" --id-operacao UUID_DA_OPERACAO
python scripts/inventory_acervos.py resumo --banco "D:/Thor/inventarios/acervo.sqlite3"
python scripts/inventory_acervos.py exportar --banco "D:/Thor/inventarios/acervo.sqlite3" --formato csv --saida "D:/Thor/inventario.csv"
python scripts/inventory_acervos.py exportar --banco "D:/Thor/inventarios/acervo.sqlite3" --formato csv-legado --id-raiz UUID_DA_RAIZ --saida "D:/Thor/inventario_legado.csv"
python scripts/inventory_acervos.py copiar --banco "D:/Thor/inventarios/acervo.sqlite3" --saida "D:/Thor/inventario_portatil.sqlite3"
```

UUID_DA_RAIZ e UUID_DA_OPERACAO são marcadores que devem ser substituídos pelos valores retornados pelo programa. Permitir repetir --id-raiz para selecionar várias raízes, com exclusão mútua de --todas-raizes. Não aceitar modo incremental inicial para raiz nunca publicada sem informar que será necessária leitura completa. Documentar filtros, exclusões no cadastro, validações, limites de leitura, flags de confirmação e códigos de saída. Não sobrescrever saídas sem confirmação explícita (ex.: --sobrescrever na CLI).

O builder em scripts_map.py deve validar parâmetros, construir argv como lista e nunca montar comandos via shell a partir de caminhos. Payload JSON ilustrativo para novo job:

```json
{
  "acao": "executar",
  "banco": "D:/Thor/inventarios/acervo.sqlite3",
  "id_operacao": "UUID-GERADO-ANTES-DA-FILA",
  "ids_raizes": ["UUID-DA-RAIZ"],
  "modo": "incremental",
  "limite_mib_s": 50,
  "mostrar_progresso": true
}
```

O ID da operação deverá existir antes do enfileiramento (ou ser gerado e persistido de forma idempotente pelo próprio job); reenfileirar o mesmo job não pode gerar outra publicação inadvertidamente. Gerar nova operação para nova varredura intencional.

## 11. Exportação, abertura e portabilidade

### 11.1. CSV completo

Exportar por streaming com módulo csv, UTF-8, vírgula como delimitador e escaping apropriado. Usar nomes de campos estáveis. Colunas mínimas:

```text
id_inventario,id_raiz,storage,rotulo,id_arquivo,caminho_relativo,
diretorio_relativo,nome_arquivo,extensao,tamanho_bytes,mtime_ns,ctime_ns,
data_criacao_ns,sha256,origem_hash,hash_calculado_em,
ultima_observacao_em,status,id_execucao_publicacao,publicado_em,
status_execucao,enumeracao_completa
```

A quebra de linha na lista acima é apenas visual; o CSV contém uma única linha de cabeçalho. Exportar todos os estados por padrão no CSV completo, com opção de filtros, campos nulos vazios e campos de cobertura. Preservar caracteres originais; alertar que caminhos iniciados por caracteres de fórmula podem ser interpretados por planilhas. Não modificar o valor bruto na exportação técnica; orientar importação como texto. Se for oferecida uma versão sanitizada para planilhas, distingui-la claramente da exportação técnica (incapaz de servir como caminho original).

Executar exportação sobre uma visão transacional consistente. Exportar para arquivo temporário fora da origem e substituir o destino atomicamente apenas após conclusão. Se cancelada, manter o destino anterior.

### 11.2. Compatibilidade com duplicate_finder.py

O Thor já possui inventário CSV com cabeçalho `sha256,tamanho,caminho_relativo,ctime,mtime`. O script atual carrega o inventário por caminho relativo; não exportar várias raízes juntas neste formato, pois caminhos iguais poderiam colidir. Exportar somente registros válidos da view da raiz selecionada, sem reabrir arquivos originais. Campo tamanho em bytes. Converter ctime e mtime para representação ISO 8601 documentada; não confundir ctime com criação. Validar conversão nula conforme as expectativas do consumidor.

Testar round-trip do exportador com os comandos não destrutivos existentes de detecção e geração de dashboard. Identificar e bloquear exportação legada quando caminhos não puderem ser representados fielmente pelo consumidor atual (ex.: caminhos com espaços relevantes que o código antigo descarte com strip). Informar a limitação e recomendar CSV completo/SQLite. Em publicação parcial, avisar sobre cobertura e exigir confirmação explícita; fornecer manifesto de metadados adjacente com a raiz original, data, cobertura, quantidade e ressalvas. Não gerar automaticamente nenhum script de remoção.

Não remover ou alterar o funcionamento do atual menu Duplicatas. Importação de inventários CSV antigos para SQLite fica fora da entrega inicial: tais CSVs podem não ter evidências de completude e de acesso necessárias. Implementar migração apenas em evolução separada, com procedência e nível de confiança explícitos.

### 11.3. Cópia SQLite

A cópia portátil é a forma preferencial de entregar os dados a outro computador para consulta. Usar SQLite Backup API (`Connection.backup`) ou mecanismo equivalente de snapshot consistente, nunca copiar apenas o arquivo principal de um banco ativo em WAL.

Na implementação inicial, permitir cópia apenas quando não houver operação escritora ativa ou recuperável em andamento; ou, se for necessário permitir cópia durante varredura, gerar cópia somente de dados publicados e não reutilizar staging copiado como job executável. Validar esquema e integridade (`quick_check`) do destino, impedir sobreposição e realizar troca atômica quando aplicável. Preservar UUID e trilha histórica. A cópia representa versão do inventário, não novo inventário independente.

O usuário poderá abrir o banco existente em modo de consulta sem modificar seu conteúdo, mesmo quando as raízes originais forem inacessíveis. Não tentar converter automaticamente um banco desconhecido em inventário do Thor, nem atualizá-lo sem consentimento. Para gravar, usar cópia local controlada, identificar raiz e confirmar identidade antes de coletar.

Os inventários contêm caminhos que podem revelar informações institucionais. Não enviar dados para serviços externos; proteger arquivos e backups com permissões locais e orientar o compartilhamento somente com pessoas autorizadas.

## 12. Requisitos não funcionais

| ID | Requisito |
| --- | --- |
| RNF-01 | Suportar inventários com milhões de registros sem materializar todos em RAM; I/O e persistência em lotes. |
| RNF-02 | Não bloquear a interface gráfica durante processamento, carregamento de resumo ou exportação. |
| RNF-03 | Recuperar operações interrompidas sem perder a última publicação. |
| RNF-04 | Preservar suporte a caminhos UNC, Unicode, espaços, nomes longos admitidos pelo SO e diferenças Windows/Linux. |
| RNF-05 | Trabalhar com inteiros de 64 bits para tamanhos e timestamps, mantendo unidades explícitas e sem arredondar valores persistidos. |
| RNF-06 | Garantir consulta e exportação totalmente offline em relação à origem, inclusive quando a montagem foi removida. |
| RNF-07 | Usar SQL parametrizado, validação de caminhos e controle de concorrência. |
| RNF-08 | Não alterar APIs e comportamento das demais ferramentas do Thor. |
| RNF-09 | Manter código testável, modular, com type hints e documentação de uso/migração. |
| RNF-10 | Assegurar que erros de coleta não sejam mascarados como sucesso ou remoção confirmada. |

Avaliar desempenho com benchmark local e, se disponível, storage de teste; não definir uma taxa fixa de MB/s sem medir infraestrutura. Registrar throughput, quantidade de arquivos/s, duração, pico de memória, tempo de consulta e tamanho final do banco. Teste de escala mínimo: gerar 1 milhão de registros sintéticos realistas no SQLite e demonstrar agrupamento por hash, consulta paginada e exportação em streaming. Complementar com varredura real de muitos arquivos pequenos e arquivos grandes de teste, aferindo memória e impacto do controle de leitura. Não usar acervo de produção para testes destrutivos ou de falha.

## 13. Critérios de aceitação e testes

| ID | Cenário | Resultado esperado |
| --- | --- | --- |
| CA-01 | Inventariar estrutura recursiva com arquivos binários, textos, vazios e nomes Unicode. | Cada ocorrência elegível registrada com SHA-256 completo correto e tamanho em bytes. |
| CA-02 | Dois arquivos idênticos com nomes e diretórios diferentes. | Dois registros diferentes, mesmo hash e consulta da view indicando um grupo; sem acesso à origem na consulta. |
| CA-03 | Dois arquivos de mesmo nome/tamanho e conteúdo diferente. | Hashes distintos; nenhuma classificação como conteúdo idêntico. |
| CA-04 | Arquivo não alterado em incremental. | Hash reutilizado e data de cálculo original preservada; teste instrumentado comprova que não leu seu conteúdo. |
| CA-05 | Arquivo novo, modificado e removido em enumeração completa. | Hashes de novos/alterados recalculados; removido marcado; histórico registrado. |
| CA-06 | Permissão negada em um subdiretório ou falha de rede durante enumeração. | Raiz publicada parcialmente quando seguro; caminhos invisíveis não marcados como removidos; hash atual indisponível para não verificados. |
| CA-07 | Raiz indisponível, incorreta ou não confirmada. | Falha informada; publicação anterior intocada. |
| CA-08 | Arquivo modificado durante hashing ou desaparecendo. | Repetição limitada; hash inválido descartado se não estabilizar; erro explícito. |
| CA-09 | Interrupção durante varredura e durante publicação. | Rollback quando necessário; estado anterior consultável; retomada sem duplicar registros, com revalidação de checkpoint. |
| CA-10 | Inclusão, alteração e remoção ocorrendo entre parada e retomada. | Passagem final considera o escopo atualizado, não publica observações obsoletas de staging. |
| CA-11 | Modo verificação detecta conteúdo divergente inclusive com tamanho igual. | Registra hash anterior e novo, resultado de comparação e datas; não oculta divergências. |
| CA-12 | Links simbólicos, junctions, hard links e estruturas cíclicas. | Sem recursão infinita nem fuga de escopo; ocorrências de hard links distintas quando suportadas. |
| CA-13 | Banco fora do storage; origem totalmente desconectada após inventário. | Abrir, filtrar, executar consulta da view, exportar CSV e gerar cópia sem chamadas ao sistema de arquivos da origem. |
| CA-14 | Duas raízes com o mesmo caminho relativo interno. | Ocorrências independentes e sem colisão; exportação legada global recusada. |
| CA-15 | Dois jobs escritores no mesmo banco e leitor simultâneo. | Escrita concorrente impedida; leitores veem publicação consistente; nenhum lock abandonado impede recuperação. |
| CA-16 | Cancelar tarefa/CSV e tentar novamente. | Sem saída parcial apresentada como final; estado anterior preservado; retomada idempotente. |
| CA-17 | Cópia SQLite com WAL utilizado anteriormente. | Cópia autocontida, íntegra, com dados publicados e UUID correto; consulta em outro computador. |
| CA-18 | Escopo configurado com exclusions e banco/saída dentro da origem. | Exclusões respeitadas e relatadas; caminho de saída interno recusado. |
| CA-19 | Exportação CSV legado de uma raiz. | Cabeçalho e dados compatíveis com duplicate_finder.py; detecção antiga continua funcionando sem acesso à origem. |
| CA-20 | Atualização parcial de raízes em operação multi-raiz. | Somente raízes selecionadas e publicadas alteradas; datas/cobertura individuais apresentadas. |
| CA-21 | 1 milhão de registros e consulta/exportação no banco. | Sem explosão de memória; paginação, índices e streaming verificados; benchmark documentado. |
| CA-22 | Teste de regressão dos jobs atuais. | Manifestos, fixidez, BagIt, cópia, backup e duplicatas continuam operando conforme testes existentes. |
| CA-23 | Verificação de leitura na origem. | Nenhum arquivo auxiliar ou ação de escrita na raiz; testes executáveis em diretório ou conta somente leitura. |
| CA-24 | Reenfileirar job após commit/publicação mas antes de status done. | Operação reconhecida como publicada e não duplicada. |
| CA-25 | Falha de espaço em disco local ou banco incompatível/corrompido. | Mensagem clara e preservação do estado anterior; nenhuma tentativa destrutiva de corrigir o banco automaticamente. |

Simular erros de rede e acesso com mocks/fault injection onde o ambiente de testes não permite reproduzi-los; testar no Windows 11, inclusive UNC real em ambiente controlado, antes da entrega operacional. Incluir casos de alterações simultâneas, indisponibilidade total da raiz, reuso de hash, falhas em commit, arquivo vazio, nomes com vírgula/quebra de linha quando o sistema admitir e arquivos maiores que o bloco de leitura. Não executar exclusões no acervo real.

## 14. Etapas de implementação

1. Levantamento do código: confirmar arquitetura, licença, convenções de testes, checkpoint, Worker, compatibilidade CSV e configuração.
2. Persistência: modelo SQLite, migrações, validação de raízes, índices e view; testes do esquema.
3. Motor de inventário: caminhada em streaming, SHA-256, metadados, estabilidade, modos completo/incremental/verificação e histórico.
4. Recuperação: staging, publicação transacional, proteção contra ausência falsa, perda de acesso, checkpoints e idempotência.
5. CLI e integração: scripts_map, Worker, progresso, PREMIS de execução conforme convenções disponíveis.
6. Interface: painel, filtros, histórico, fluxo de abertura offline e exportação.
7. Portabilidade: exportação CSV completa/legada e snapshot SQLite.
8. Testes, benchmarks, regressões e documentação. Validar todos os critérios de aceitação; registrar limitações comprovadas e pendências, sem declarar testes não executados como aprovados.

Atualizar README da aplicação e da pasta scripts, CHANGELOG quando existente, configuração de exemplo e requisitos apenas se necessário. Documentar migrações e exemplos práticos Windows/Linux, operação sobre storage de teste, restauração de inventário e recuperação após falha.

## 15. Entregáveis do Codex

- Código-fonte integrado ao repositório, preservando licença e autoria.
- Novo módulo de persistência e script CLI funcional.
- Painel acessível no Thor, integração do novo tipo de job e logs.
- Esquema SQLite versionado e documentação do contrato de consulta.
- Testes automatizados e relatório dos resultados, incluindo benchmark e limitações conhecidas.
- Documentação de uso, exportação, compatibilidade e retomada.
- Lista dos arquivos alterados e decisões de arquitetura tomadas durante a implementação.

Considerar a implementação concluída quando for possível inventariar uma pasta de teste, desconectá-la, abrir o inventário em outro computador e consultar ou exportar suas ocorrências, identificando conteúdos idênticos por SQL exclusivamente sobre os dados persistentes, sem reler os originais. A análise gerencial de duplicatas e o tratamento autorizado serão objeto de especificações posteriores.
