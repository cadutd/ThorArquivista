# Validação do Inventário de Acervos Digitais v1.0

Data: 20/12/2026. Referência: [especificação v1.0](../especificacoes/Thor_Especificacao_Inventario_Acervos_Digitais_v1.0.md). Operação e exemplos: [manual](README.md).

## Ambientes e evidências

- Windows 11, build 26300, Python **3.13.5**: suíte completa de regressão e testes reais de Tk/Worker. **247 testes em 100,952 s: 245 aprovados, zero falhas/erros e dois SKIPs** (symlink indisponível e cenário exclusivo do Linux). Os 37 testes novos tiveram 36 aprovações e um SKIP. Relatório HTML gerado em `tests/reports/backup_tests_report.html`.
- Ubuntu 20.04 em WSL, Python **3.8.10**: 31 testes do núcleo em 4,004 s; 30 aprovados e um ignorado por ser exclusivo do Windows. Inclui nomes POSIX, FIFO, symlink externo e diretório sem permissão de escrita. Não equivale a validar Python 3.13.5 nem a interface gráfica no Linux.
- Windows 11, Python **3.14.4**: benchmark local reproduzível, com métricas brutas em [benchmark-windows.json](benchmark-windows.json).
- Portabilidade entre runtimes: cópia criada no Windows/Python 3.13.5 e consultada no Linux/WSL/Python 3.8.10, com origem renomeada e UUID preservado. Não substitui transporte para outro computador físico.
- Smoke test adicional com Python 3.13.5: a janela principal real abriu o painel pelo menu Tarefas, sem criar jobs; configuração, fila e logs temporários.

Todos os dados de teste são temporários. Nenhum acervo de produção foi usado. Os testes de falha usam injeção controlada quando não é seguro ou possível provocar o evento real. Logs e HTML são artefatos locais, regeneráveis; este documento e o JSON do benchmark registram a evidência persistente.

## Matriz de aceitação

Os nomes abaixo correspondem aos métodos de [test_acervo_inventory.py](../../tests/test_acervo_inventory.py), salvo indicação. Consulte o [catálogo funcional](../testes-funcionais/test_acervo_inventory.md) para entradas, procedimento e saídas de cada método.

| Critério | Evidência automatizada / resultado observado |
| --- | --- |
| CA-01 | `test_ca01_recursive_binary_unicode_zero_and_large_file`: SHA-256 completo de arquivos binários, vazios, Unicode e maiores que o bloco. |
| CA-02 | `test_ca02_ca03_distinct_occurrences_and_sql_grouping`: ocorrências distintas agrupadas por SQL. |
| CA-03 | Mesmo teste: mesmo nome/tamanho com conteúdo diferente mantém hashes distintos. |
| CA-04 | `test_ca04_incremental_reuses_without_reading_and_keeps_date`: leitura de conteúdo proibida por instrumentação, data original preservada. |
| CA-05 | `test_ca05_add_modify_remove_and_reappear_with_history`: inclusão, mudança, remoção confirmada e reaparecimento. |
| CA-06 | `test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal`: falha de enumeração injetada; publicação parcial sem remoções falsas. |
| CA-07 | `test_ca07_unavailable_or_replaced_root_keeps_publication`: indisponibilidade/substituição preserva a publicação anterior. |
| CA-08 | `test_ca08_mutation_and_read_errors_never_publish_usable_hash` e teste de retries: mudança durante leitura e erro explícito, repetição limitada. |
| CA-09 | `test_ca09_publication_rollback_and_resume_same_operation`: falha transacional, rollback e retomada sem duplicação; integração exercita parada de subprocesso real. |
| CA-10 | `test_ca10_resume_reenumerates_new_changed_and_removed_staging`: passagem final invalida observações obsoletas. |
| CA-11 | `test_ca11_verification_preserves_old_and_new_hash_dates`: divergência de conteúdo preserva referências e datas no histórico. |
| CA-12 | `test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed` e teste POSIX de FIFO/symlink. Hardlinks reais testados; links/junctions indisponíveis no Windows não constituem evidência de teste real dessa plataforma. |
| CA-13 | `test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source`: chamadas de stat à origem são proibidas durante consulta/exportação/cópia. Integração Tk repete fluxo offline. |
| CA-14 | `test_ca14_ca20_two_roots_keep_same_relative_path_independent`: UUIDs distinguem caminhos iguais; CSV legado global é recusado. |
| CA-15 | `test_ca15_writer_lock_excludes_process_and_keeps_readers_available`: lock entre processos e leitor simultâneo. |
| CA-16 | `test_ca16_cancel_export_preserves_previous_and_operation_is_resumable`: saída anterior preservada e retomada; integração confirma pausa cooperativa sem troca de PID. |
| CA-17 | Mesmo teste offline de CA-13: Backup API, integridade e UUID da cópia. Não foi realizado transporte físico para outro computador; Windows e Linux foram validados separadamente. |
| CA-18 | `test_ca18_exclusions_overlap_and_outputs_inside_source_rejected`: exclusões, sobreposição e saídas internas recusadas. |
| CA-19 | `test_ca19_legacy_round_trip_and_unrepresentable_paths`: detecção e dashboard existentes consomem CSV; representação incompatível é recusada; teste adicional exige confirmação de cobertura parcial. |
| CA-20 | Mesmo teste multi-raiz de CA-14: atualização selecionada preserva demais publicações. |
| CA-21 | Benchmark de 1 milhão de registros, agrupamento indexado, duas páginas e CSV streaming; métricas abaixo. |
| CA-22 | Suíte completa existente, acrescida dos novos testes. O round-trip cobre detector/dashboard de duplicatas; não se atribui cobertura de tratamento/exclusão ao teste de exportação. |
| CA-23 | `test_ca23_source_is_readonly_and_no_auxiliary_is_created`: arquivos somente leitura, diretório POSIX sem escrita e comparação antes/depois. |
| CA-24 | `test_ca24_replay_after_commit_is_idempotent_even_initial_incremental` e teste real de reenfileiramento no Worker: mesmo UUID não republica. |
| CA-25 | `test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive`: banco desconhecido/futuro/corrompido e falha de espaço simulada, sem correção destrutiva. |

Os seis métodos em [test_acervo_inventory_integration.py](../../tests/test_acervo_inventory_integration.py) verificam subprocesso real, persistência do UUID antes do lançamento, pausa/parada/retomada, código parcial e PREMIS, validação de argumentos e painel Tk assíncrono. Casos adicionais cobrem paginação e parâmetros SQL, remapeamento confirmado, colisões de caixa, sobrescrita explícita, modos sem cache, descarte de staging e caminho Windows real com mais de 260 caracteres.

## Escala e leitura real

Comando: `python -B tools/benchmark_inventory.py --registros 1000000 --saida docs/inventario/benchmark-windows.json`.

| Medida local | Resultado |
| --- | --- |
| Registros sintéticos / grupos de conteúdo | 1.000.000 / 1.000 |
| Inserção em lotes | 100,457 s |
| SQLite final | 774.664.192 bytes |
| Agrupamento pela view | 7,242 s; plano usa índice `arquivos_hash` |
| Duas páginas de 200 registros | 0,011 s |
| CSV streaming de 1.000.000 registros | 76,523 s; 415.023.188 bytes |
| Pico de alocações Python na fase sintética | 5.826.358 bytes |
| Pico do processo medido na fase sintética | 54.906.880 bytes (52,36 MiB) |
| Varredura real: 2.000 arquivos de 1 KiB + um de 8 MiB | 2.001 arquivos; 10.436.608 bytes |
| Sem limite | 3,645 s; 548,93 arquivos/s; 2,73 MiB/s |
| Limite de leitura configurado em 2 MiB/s | 8,696 s; 230,12 arquivos/s; 1,14 MiB/s |

O custo de abertura de muitos arquivos pequenos, persistência e instrumentação reduz a taxa global abaixo do teto de leitura; o teto não promete throughput mínimo. Os números são de arquivos temporários locais e incluem `tracemalloc`. Não representam a velocidade de um storage institucional. Pico Python total ao final da fase real: 14.189.780 bytes. O teste sintético mede consulta/persistência, não leitura de um milhão de arquivos reais.

## Arquivos e decisões de implementação

- `scripts/inventory/{storage,paths,engine,query,exports}.py` e `__init__.py`: SQLite versionado, proteção de caminhos, coleta, consulta offline e saídas; `scripts/inventory_acervos.py`: CLI.
- `core/{config,scripts_map,worker}.py` e `negocio/premis.py`: configuração compatível, job `ACERVO_INVENTORY`, controle cooperativo e eventos. A fila JSON existente foi preservada.
- `ui/panels/acervo_inventory.py` e `ui/main_window.py`: painel com três abas e menu. Operações longas usam executor, cancelamento e respostas encaminhadas ao thread Tk; trocar o banco invalida respostas antigas.
- `ui/panels/backup_plan_editor.py`: ajuste de compatibilidade `LabelFrame` → `Labelframe`, necessário para a regressão com a versão instalada do ttkbootstrap.
- Testes novos, fake `Labelframe` atualizado em `tests/test_backup_gui.py`, catálogo JSON, gerador e documentação funcional; `tools/benchmark_inventory.py`; documentação do inventário; READMEs da aplicação/scripts/testes; `.env.example`, `.gitignore` e configuração de exemplo.

Um escritor por banco usa lock do SO; leitores continuam disponíveis. WAL e staging por execução/passagem isolam observações da publicação. Cada raiz publica arquivos, histórico e ponteiro em uma transação; interrupção não substitui a última publicação. Reenfileiramento usa UUID persistido, e retomada reenumera o escopo. Enumeração incompleta gera `nao_verificado`, sem inferir remoção. Remapeamento exige confirmação e coleta completa.

SHA-256 usa uma única leitura sequencial por arquivo, com controle de estabilidade e limite por bytes efetivamente lidos. No Windows, a assinatura usa também identidade e birthtime, evitando diferenças de interpretação de ctime entre `stat`/`fstat` nas versões de Python; no POSIX inclui ctime. O cache incremental permanece uma otimização por metadados, não uma prova de imutabilidade: use verificação para recalcular conteúdo.

Não existe migração de inventários CSV antigos. Bancos desconhecidos ou versões futuras são recusados; não há upgrade automático. Cópia SQLite usa Backup API, exige ausência de operação recuperável e preserva UUID. Saídas não podem ficar nas raízes. Não foram adicionadas dependências externas.

## Limitações e pendências comprovadas

- **UNC/SMB real no Windows 11 ainda requer homologação em compartilhamento controlado antes do uso operacional**, conforme a especificação. Caminhos longos locais, regras de caminhos e falhas de rede simuladas não substituem esse ensaio.
- Junctions e pontos de montagem são excluídos por detecção de reparse/mount; não houve infraestrutura de teste para montar volumes nem criar todos os tipos de junction no Windows. Alias de storage não detectável deve ser conferido pelo operador.
- Linux foi exercitado com Python 3.8.10 no WSL; repetir núcleo e GUI em Linux com o runtime de referência e ambiente gráfico antes de homologar essa combinação.
- A coleta não cria snapshot do storage. Alterações posteriores à observação podem existir; a interface informa datas e cobertura. Confirmação operacional de identidade continua necessária ao remapear uma origem.
- Disco cheio e perda de acesso/rede são falhas injetadas; não houve interrupção elétrica real. Não foram feitos ensaios destrutivos em acervos.
- A cópia foi reaberta offline no teste; transferência para outra máquina física não foi ensaiada. CSV e seu manifesto adjacente são arquivos separados; não constituem publicação atômica de um par.
- Não há nova análise gerencial, remoção, tratamento de duplicatas nem importação CSV. O menu anterior de Duplicatas foi preservado.

Essas pendências são de homologação específica do ambiente; não devem ser apresentadas como cenários aprovados.
