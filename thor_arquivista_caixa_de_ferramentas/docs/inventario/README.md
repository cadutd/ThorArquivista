# Inventário de Acervos Digitais

Implementação da [especificação 1.0](../especificacoes/Thor_Especificacao_Inventario_Acervos_Digitais_v1.0.md). Acesso: **Tarefas > Inventário de Acervos Digitais**.

O módulo coleta metadados e SHA-256 completo sem gravar na origem. Banco, WAL, trava, controle, staging e exportações devem ficar em disco local, fora das raízes. A primeira leitura é completa; atualizações podem reutilizar hashes por metadados. Reutilização não é prova de fixidez. A verificação registra divergência em relação ao inventário anterior, sem classificar automaticamente corrupção ou autenticidade.

## Uso pela interface

1. Em **Criar inventário**, informe identificação, descrição opcional e arquivo SQLite local. Um arquivo existente nunca é substituído por criação.
2. Cadastre cada raiz com identidade declarada do storage, rótulo e política de exclusão. Ocultos são incluídos por padrão; links, junctions, reparse points, montagens internas e objetos não regulares são ignorados e registrados.
3. Selecione uma ou mais raízes. Escolha completo, incremental ou verificação; configure bloco, lote, novas tentativas e limite MiB/s. **Executar inventário** gera um UUID de operação antes de enfileirar.
4. Acompanhe no **Controle do Worker**. Para inventário, Pausar é cooperativo, em fronteiras de bloco/arquivo, sem congelar uma transação SQLite. Retomar continua o mesmo processo. Parar/Cancelar preservam publicação e staging; use **Histórico > Retomar execução** para continuar a mesma operação após interrupção.
5. Em **Consultar inventário**, utilize os filtros e páginas de 200 registros; abra o detalhe para consultar hash, sua data real de cálculo e histórico. A consulta não abre o original. **Cancelar consulta** interrompe consultas/exportações em segundo plano.
6. Em **Histórico e exportação**, consulte execuções e ocorrências por categoria/prefixo, selecione ocorrências para exportar, exporte CSV técnico/legado ou gere cópia portátil SQLite.

O botão **Detalhar resumo e cobertura** mostra contagens atuais por status, bytes lógicos presentes, hashes calculados/reutilizados, datas e métricas da última execução de cada raiz. Contadores de uma execução e estado atual são apresentados separadamente. Bases com raízes não inventariadas, publicações parciais ou datas diferentes devem ser interpretadas por raiz.

Abrir banco, consultar, resumir, exportar e copiar usam apenas SQLite. Não é necessário conectar o storage nem confirmar seus caminhos para consulta. Cadastros e remapeamentos são operações explícitas de coleta e exigem acesso à nova raiz.

## CLI

Execute na pasta da aplicação:

```powershell
python scripts/inventory_acervos.py criar --banco "D:/Thor/acervo.sqlite3" --nome "Acervo" --descricao "Projetos digitalizados"
python scripts/inventory_acervos.py adicionar-raiz --banco "D:/Thor/acervo.sqlite3" --storage "STORAGE-01" --raiz "B:/Digitalizacao" --rotulo "Projetos"
python scripts/inventory_acervos.py listar-raizes --banco "D:/Thor/acervo.sqlite3"
python scripts/inventory_acervos.py executar --banco "D:/Thor/acervo.sqlite3" --modo completo --todas-raizes --mostrar-progresso
python scripts/inventory_acervos.py executar --banco "D:/Thor/acervo.sqlite3" --modo incremental --todas-raizes --limite-mib-s 50
python scripts/inventory_acervos.py executar --banco "D:/Thor/acervo.sqlite3" --modo verificacao --id-raiz UUID_DA_RAIZ
python scripts/inventory_acervos.py retomar --banco "D:/Thor/acervo.sqlite3" --id-operacao UUID_DA_OPERACAO --mostrar-progresso
python scripts/inventory_acervos.py resumo --banco "D:/Thor/acervo.sqlite3"
python scripts/inventory_acervos.py consultar --banco "D:/Thor/acervo.sqlite3" --extensao tif --tamanho-min 1048576 --limite 200
python scripts/inventory_acervos.py historico --banco "D:/Thor/acervo.sqlite3"
python scripts/inventory_acervos.py erros --banco "D:/Thor/acervo.sqlite3" --categoria erro_permissao
python scripts/inventory_acervos.py exportar --banco "D:/Thor/acervo.sqlite3" --formato csv --saida "D:/Thor/inventario.csv"
python scripts/inventory_acervos.py exportar --banco "D:/Thor/acervo.sqlite3" --formato csv-legado --id-raiz UUID_DA_RAIZ --saida "D:/Thor/legado.csv"
python scripts/inventory_acervos.py copiar --banco "D:/Thor/acervo.sqlite3" --saida "D:/Thor/portatil.sqlite3"
```

No Linux, os mesmos comandos aceitam `/mnt/storage/projeto` como raiz e caminhos locais, como `/home/operador/inventarios/acervo.sqlite3`, para banco e saídas. Caminhos relativos da origem preservam Unicode e barra invertida literal no Linux; `/` é o separador lógico. Nomes nunca são reduzidos a minúsculas no campo exibido.

Opções de cadastro: `--excluir` repetível (glob sobre nome ou caminho relativo), `--excluir-extensao` repetível, `--ignorar-ocultos`, `--sensivel-caixa` ou `--insensivel-caixa`. O padrão de comparação é sensível no Linux e insensível no Windows; confirme a semântica real do volume. A interface permite registrar a lista glob em JSON. `cache/**` exclui também o próprio diretório `cache`. Casefold é usado somente na chave/regra de comparação quando configurado; colisões interrompem publicação em vez de sobrescrever silenciosamente.

Opções de execução: `--id-raiz` repetível ou `--todas-raizes`, `--id-operacao` UUID opcional para chamada nova (a CLI devolve o gerado), `--bloco-mib` (1 a 64, padrão 1), `--lote` (1 a 10000, padrão 500), `--tentativas` (0 a 10 novas tentativas, padrão 1), `--limite-mib-s` finito não negativo (0 = sem limite). A enumeração é streaming, com uma leitura por vez e progresso indeterminado; não há pré-varredura para obter total.

Retomada reinicia a enumeração e revalida staging da mesma execução. Arquivos novos/alterados são processados e itens não confirmados na passagem final não são publicados. Raízes já publicadas pela operação não são republicadas. Reenfileirar o mesmo UUID é idempotente; para uma nova varredura intencional use novo UUID/**Executar inventário**. Reiniciar globalmente o Worker não transforma o inventário em nova operação silenciosamente.

```powershell
python scripts/inventory_acervos.py remapear-raiz --banco "D:/Thor/acervo.sqlite3" --id-raiz UUID_DA_RAIZ --raiz "C:/nova-montagem/projeto" --confirmar-identidade
python scripts/inventory_acervos.py descartar --banco "D:/Thor/acervo.sqlite3" --id-operacao UUID_DA_OPERACAO --confirmar
```

Remapeamento conserva histórico e exige coleta completa seguinte. Operações recuperáveis devem ser retomadas ou descartadas antes. Descartar afeta somente staging local, nunca arquivos do storage. Não existe edição silenciosa de política ou raiz publicada; para mudar seleção, crie outro escopo não sobreposto ou outro inventário.

Códigos: **0** conclusão sem erros; **2** publicação com erros/cobertura parcial; **1** falha fatal ou parâmetros inválidos; **130** cancelamento cooperativo/teclado. A raiz com falha mantém publicação anterior. Em operações multi-raiz, consulte cada execução: pode haver raízes publicadas e outra que falhou. No Worker, código 2 é `error` com mensagem **Inventario publicado com erros** e evento PREMIS `warning`, sem declarar sucesso integral.

## Persistência e recuperação

O banco é identificado por `PRAGMA application_id=0x5448494E` e `user_version=1`. FKs são habilitadas em cada conexão. Escrita usa WAL, `synchronous=FULL`, busy timeout de 5 segundos e trava de SO por banco (`<banco>.inventory.lock`). A existência do arquivo de trava não significa processo ativo: o bloqueio é liberado pelo SO quando o processo termina.

`observacoes_execucao` contém staging por execução e passagem. Commits curtos ocorrem por lote ou 5 segundos, inclusive para observações anteriores enquanto um arquivo grande está sendo lido. Uma publicação consolida arquivos, alterações, métricas, status e ponteiro da raiz em uma transação. Os leitores continuam vendo a publicação anterior enquanto a coleta está em andamento. Falhas de commit provocam rollback.

Uma lacuna de enumeração em qualquer subdiretório torna a publicação parcial para a raiz inteira: registros antigos não observados tornam-se `nao_verificado`, sem hash utilizável, conservando evidência anterior no histórico. Erro de leitura de um arquivo enumerado gera `inacessivel`/`instavel`. Falha da raiz ou de sua identidade impede publicação. Somente enumeração completa e válida permite marcar um caminho antigo como removido.

Hashes são SHA-256 completo, em blocos. A leitura compara identidade, tamanho, timestamps e bytes efetivamente lidos antes/depois, usando fstat do arquivo aberto. No POSIX são usados descritores relativos e no-follow; no Windows o caminho final do handle é confrontado com o autorizado. No Windows, as variantes de ctime de stat/fstat podem divergir entre versões Python; a assinatura comparável usa tamanho, mtime_ns, birthtime_ns e identidade. No Linux também usa ctime_ns. Preservar todos esses metadados pode impedir detectar mudança no incremental; completo/verificação recalculam o conteúdo.

O controle cooperativo usa `<banco>.control-<operacao>.json`, fora das raízes. Interromper um arquivo ainda em leitura pode exigir relê-lo. Parar durante publicação pode desfazer essa transação, conservando staging confirmado. Copie dados por **Cópia portátil**, não copiando isoladamente o `.sqlite3` de um banco WAL ativo.

Esquemas desconhecidos, futuros ou corrompidos são recusados; não há conversão automática. A primeira versão só cria esquema 1. Qualquer migração futura deverá ser explícita, transacional e precedida de cópia consistente; não existe migração inventada para bancos antigos desconhecidos.

## Contrato de consulta

APIs públicas em `scripts.inventory.query`: `summary`, `files_page`, `file_detail`, `executions`, `errors`. Cada chamada usa conexão própria; nenhuma consulta resolve ou verifica os caminhos das raízes. `files_page` usa cursor por chave, limite padrão 200 (máximo 1000) e ordenações permitidas `id`, `nome`, `tamanho`, `caminho`, com ID como desempate. Passe `proximo_cursor` à chamada seguinte, conservando filtros e ordem. Na CLI, use `--cursor` com o JSON retornado.

Filtros: `id_raiz`, `prefixo`, `nome`, `extensao`, `status`, `tamanho_min`, `tamanho_max`, `sha256`. Nome é pesquisa parcial; prefixo começa no início do caminho. LIKE do SQLite é insensível a caixa ASCII por padrão, preservando o texto original; Unicode segue a comparação do SQLite, sem normalização destrutiva. Curingas `%` e `_` digitados são escapados para pesquisa literal. SQL e ordenações do usuário não são executados diretamente. Consultas longas aceitam evento de cancelamento.

Tabelas: `inventario`, `raizes`, `execucoes`, `arquivos`, `observacoes_execucao`, `ocorrencias_execucao`, `historico_alteracoes`, `eventos_administrativos`. `arquivos` possui ID local estável e UNIQUE `(id_raiz,chave_caminho)`. O hash utilizável é limpo em removidos/inacessíveis/instáveis/não verificados, preservando valores e datas anteriores no histórico. Alterações substantivas geram histórico; simplesmente reutilizar hash ou observar novamente arquivo igual não gera milhões de versões redundantes. O histórico não reconstrói todo snapshot antigo.

A view `vw_arquivos_analisaveis` expõe somente `presente`, tamanho conhecido e SHA-256 válido da última publicação da raiz, com identificação de inventário/raiz, storage/rótulo, ocorrência, caminho, hash, origem/data da leitura, publicação e cobertura.

```sql
SELECT sha256, tamanho_bytes, COUNT(*) AS ocorrencias,
       (COUNT(*) - 1) * tamanho_bytes AS redundancia_logica_bytes
FROM vw_arquivos_analisaveis
GROUP BY sha256, tamanho_bytes
HAVING COUNT(*) > 1;
```

Essa consulta identifica ocorrências segundo a evidência persistida. Não determina liberação física, valor arquivístico ou autorização de exclusão; hardlinks continuam ocorrências distintas e volume é lógico. Não foi implementada nova interface de análise/tratamento de duplicatas.

## Exportação e portabilidade

CSV técnico: UTF-8, vírgula, quoting por `csv`, nulos vazios e colunas estáveis com cobertura/data de publicação. Todos os status são exportados por padrão. Pesquisa e exportação aceitam os mesmos filtros. Leitura usa transação consistente; saída é temporária e só substitui o destino após concluir. `--sobrescrever` é obrigatório quando a saída existe. Importar caminhos como texto em planilhas: o formato técnico não altera valores iniciados por sinais de fórmula.

CSV legado: exige **uma única raiz**, exporta apenas ocorrências analisáveis, cabeçalho `sha256,tamanho,caminho_relativo,ctime,mtime`; tempos UTC ISO 8601, não criação fictícia. Espaços relevantes nas extremidades e barra invertida literal não representáveis fielmente no consumidor são recusados. Publicação parcial exige `--aceitar-parcial`; o arquivo adjacente `<saida>.metadata.json` informa raiz, inventário, datas, cobertura e quantidade. Compatibilidade é testada com detecção e dashboard não destrutivos existentes. Os menus de Duplicatas permanecem inalterados. Não há importação de CSV antigo.

Erros: `exportar --formato erros --id-execucao UUID --categoria erro_permissao --prefixo sub/`. Na interface, filtros de categoria/prefixo e seleção da lista refinam a exportação. Ocorrências guardam a passagem para distinguir falhas antigas de pendências atuais.

Cópia portátil: usa `Connection.backup`, valida `quick_check` e UUID, gera arquivo autocontido e troca atômica; preserva histórico. Exige ausência de escritor e de operação recuperável não descartada. A cópia mantém UUID: representa uma versão do mesmo inventário, não outro inventário independente. Proteja permissões locais e compartilhe caminhos institucionais somente com pessoas autorizadas.

## Configuração e validação

Veja [configuração de exemplo](configuracao-exemplo.json), [critérios e resultados](validacao.md), [benchmark Windows](benchmark-windows.json) e [catálogo dos testes](../testes-funcionais/README.md). Não são exigidas novas dependências externas. A configuração existente é compatível; novos campos possuem defaults.

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory*.py -v
python -B tests/run_backup_tests_html.py
python -B tools/benchmark_inventory.py --registros 1000000 --saida tests/reports/benchmark.json
```

Use snapshot somente leitura ou janela de baixa alteração quando disponível. O módulo não cria snapshots, não altera originais, não elimina duplicatas e não transforma o inventário em certificação arquivística.


### Gravações de recuperação e SSDs

Com proteção habilitada, as observações intermediárias, ocorrências e contadores são persistidos por lotes no SSD que armazena o banco local. Essas gravações adicionais podem contribuir para seu desgaste. A origem, acessada somente para leitura pelo coletor, não recebe esses checkpoints. Consulte [a explicação sobre TBW, amplificação de escrita e limites da estimativa](../../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

Desabilitar a proteção evita a persistência periódica do progresso, usando RAM para a raiz em coleta. O banco definitivo, seu histórico e as ocorrências publicadas continuam sendo gravados com WAL/FULL; não se deve desligar essas garantias para reduzir escrita. Após parada ou queda, uma nova operação é necessária. O efeito líquido também depende de quantas execuções precisarão ser refeitas.

### Opção sem proteção contra interrupção abrupta

**Desabilitar proteção contra interrupção abrupta** começa desmarcada na tela do inventário. Marcada, mantém observações e ocorrências da coleta em tabelas temporárias SQLite em memória, sem gravar staging ou contadores periódicos na base principal. O parâmetro Lote continua organizando o processamento, mas não cria pontos de recuperação nesse modo. O uso de RAM cresce com os registros e ocorrências da raiz em processamento.

A base definitiva continua usando WAL, `synchronous=FULL`, trava de escritor e publicação transacional por raiz. Identificação e estado da operação ainda são gravados, assim como arquivos, histórico, ocorrências e métricas ao publicar. A opção não elimina a escrita necessária para guardar o próprio inventário. Dados da origem não são alterados; staging de outras operações é preservado.

Pausar e retomar o mesmo processo continua funcionando. Após parada ou queda, o progresso em memória é perdido e a mesma operação não pode ser retomada, mesmo omitindo a opção. Use **Executar inventário** para gerar um novo UUID; o **Reiniciar** do Worker também gera novo UUID para jobs criados nesse modo. O Histórico desabilita **Retomar execução** nessas operações. Raízes já publicadas antes da interrupção permanecem válidas; as não publicadas mantêm sua publicação anterior. No incremental, hashes da última publicação válida ainda podem ser reutilizados; completo/verificação recalculam o conteúdo.

Na CLI:

```powershell
python scripts/inventory_acervos.py executar --banco "D:/Thor/acervo.sqlite3" --todas-raizes --disable-abrupt-recovery
```

Retomar uma operação interrompida sem proteção retorna erro fatal (1). A política é fixada no registro da operação e só pode ser mudada em uma nova operação. WAL/FULL protege a publicação definitiva também nesse modo; desabilitar a recuperação não desliga a integridade transacional do banco.
