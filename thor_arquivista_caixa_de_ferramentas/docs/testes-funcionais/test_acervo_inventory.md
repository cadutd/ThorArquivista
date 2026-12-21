# Inventario: coleta, publicacao e portabilidade

[Voltar ao catálogo](README.md)

Total: **31 testes**.

## Preparação e método comuns

Cada caso cria raiz e SQLite em pastas temporarias separadas. A API real executa coleta, staging e publicacao; falhas pontuais sao injetadas em leitura, enumeracao ou transacao. Consultas/exportacoes offline sao instrumentadas para rejeitar stat na origem. Ha subprocessos reais de CLI e um round-trip nao destrutivo com duplicate_finder. Casos POSIX/Windows explicitam SKIP quando exclusivos de plataforma.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -v
```

## Casos documentados

- [InventoryFunctionalTests.test_ca01_recursive_binary_unicode_zero_and_large_file](#inventoryfunctionaltests-test_ca01_recursive_binary_unicode_zero_and_large_file)
- [InventoryFunctionalTests.test_ca02_ca03_distinct_occurrences_and_sql_grouping](#inventoryfunctionaltests-test_ca02_ca03_distinct_occurrences_and_sql_grouping)
- [InventoryFunctionalTests.test_ca04_incremental_reuses_without_reading_and_keeps_date](#inventoryfunctionaltests-test_ca04_incremental_reuses_without_reading_and_keeps_date)
- [InventoryFunctionalTests.test_ca05_add_modify_remove_and_reappear_with_history](#inventoryfunctionaltests-test_ca05_add_modify_remove_and_reappear_with_history)
- [InventoryFunctionalTests.test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal](#inventoryfunctionaltests-test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal)
- [InventoryFunctionalTests.test_ca07_unavailable_or_replaced_root_keeps_publication](#inventoryfunctionaltests-test_ca07_unavailable_or_replaced_root_keeps_publication)
- [InventoryFunctionalTests.test_ca08_mutation_and_read_errors_never_publish_usable_hash](#inventoryfunctionaltests-test_ca08_mutation_and_read_errors_never_publish_usable_hash)
- [InventoryFunctionalTests.test_ca09_publication_rollback_and_resume_same_operation](#inventoryfunctionaltests-test_ca09_publication_rollback_and_resume_same_operation)
- [InventoryFunctionalTests.test_ca10_resume_reenumerates_new_changed_and_removed_staging](#inventoryfunctionaltests-test_ca10_resume_reenumerates_new_changed_and_removed_staging)
- [InventoryFunctionalTests.test_ca11_verification_preserves_old_and_new_hash_dates](#inventoryfunctionaltests-test_ca11_verification_preserves_old_and_new_hash_dates)
- [InventoryFunctionalTests.test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed](#inventoryfunctionaltests-test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed)
- [InventoryFunctionalTests.test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source](#inventoryfunctionaltests-test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source)
- [InventoryFunctionalTests.test_ca14_ca20_two_roots_keep_same_relative_path_independent](#inventoryfunctionaltests-test_ca14_ca20_two_roots_keep_same_relative_path_independent)
- [InventoryFunctionalTests.test_ca15_writer_lock_excludes_process_and_keeps_readers_available](#inventoryfunctionaltests-test_ca15_writer_lock_excludes_process_and_keeps_readers_available)
- [InventoryFunctionalTests.test_ca16_cancel_export_preserves_previous_and_operation_is_resumable](#inventoryfunctionaltests-test_ca16_cancel_export_preserves_previous_and_operation_is_resumable)
- [InventoryFunctionalTests.test_ca18_exclusions_overlap_and_outputs_inside_source_rejected](#inventoryfunctionaltests-test_ca18_exclusions_overlap_and_outputs_inside_source_rejected)
- [InventoryFunctionalTests.test_ca19_legacy_round_trip_and_unrepresentable_paths](#inventoryfunctionaltests-test_ca19_legacy_round_trip_and_unrepresentable_paths)
- [InventoryFunctionalTests.test_ca23_source_is_readonly_and_no_auxiliary_is_created](#inventoryfunctionaltests-test_ca23_source_is_readonly_and_no_auxiliary_is_created)
- [InventoryFunctionalTests.test_ca24_replay_after_commit_is_idempotent_even_initial_incremental](#inventoryfunctionaltests-test_ca24_replay_after_commit_is_idempotent_even_initial_incremental)
- [InventoryFunctionalTests.test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive](#inventoryfunctionaltests-test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive)
- [InventoryFunctionalTests.test_case_collision_remap_confirmation_and_full_revalidation](#inventoryfunctionaltests-test_case_collision_remap_confirmation_and_full_revalidation)
- [InventoryFunctionalTests.test_pagination_filters_and_parameterized_search](#inventoryfunctionaltests-test_pagination_filters_and_parameterized_search)
- [InventoryFunctionalTests.test_cli_creation_scan_summary_and_export](#inventoryfunctionaltests-test_cli_creation_scan_summary_and_export)
- [InventoryFunctionalTests.test_case_collisions_fail_without_silent_overwrite](#inventoryfunctionaltests-test_case_collisions_fail_without_silent_overwrite)
- [InventoryFunctionalTests.test_hashes_are_recomputed_in_full_and_verification_modes](#inventoryfunctionaltests-test_hashes_are_recomputed_in_full_and_verification_modes)
- [InventoryFunctionalTests.test_outputs_database_in_source_and_overwrite_without_confirmation_rejected](#inventoryfunctionaltests-test_outputs_database_in_source_and_overwrite_without_confirmation_rejected)
- [InventoryFunctionalTests.test_effective_read_limit_uses_actual_bytes_and_retry_is_bounded](#inventoryfunctionaltests-test_effective_read_limit_uses_actual_bytes_and_retry_is_bounded)
- [InventoryFunctionalTests.test_partial_legacy_export_requires_confirmation_and_keeps_coverage](#inventoryfunctionaltests-test_partial_legacy_export_requires_confirmation_and_keeps_coverage)
- [InventoryFunctionalTests.test_changed_resume_parameters_rejected_and_discard_keeps_publication](#inventoryfunctionaltests-test_changed_resume_parameters_rejected_and_discard_keeps_publication)
- [InventoryFunctionalTests.test_linux_literal_backslash_newline_fifo_and_external_symlink](#inventoryfunctionaltests-test_linux_literal_backslash_newline_fifo_and_external_symlink)
- [InventoryFunctionalTests.test_windows_real_long_path_with_unicode](#inventoryfunctionaltests-test_windows_real_long_path_with_unicode)

<a id="inventoryfunctionaltests-test_ca01_recursive_binary_unicode_zero_and_large_file"></a>

## `InventoryFunctionalTests.test_ca01_recursive_binary_unicode_zero_and_large_file`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca01_recursive_binary_unicode_zero_and_large_file`.

**Código:** [test_acervo_inventory.py, linha 53](../../tests/test_acervo_inventory.py#L53).

**Objetivo:** CA-01: coletar recursivamente binarios, Unicode, arquivo vazio e arquivo maior que bloco.

**Condições de entrada:** Banco e raiz temporarios; conteudos conhecidos, incluindo 1 MiB + 17 bytes.

**Como é feito:** Executar coleta completa, consultar registros e calcular hashes de referencia; inspecionar versao e FKs.

**Condições de saída e aprovação:** Retorno 0, hashes completos e tamanhos exatos; esquema 1 e foreign_keys habilitado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca01_recursive_binary_unicode_zero_and_large_file -v
```

<a id="inventoryfunctionaltests-test_ca02_ca03_distinct_occurrences_and_sql_grouping"></a>

## `InventoryFunctionalTests.test_ca02_ca03_distinct_occurrences_and_sql_grouping`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca02_ca03_distinct_occurrences_and_sql_grouping`.

**Código:** [test_acervo_inventory.py, linha 66](../../tests/test_acervo_inventory.py#L66).

**Objetivo:** CA-02/03: manter ocorrencias distintas e agrupar conteudo igual por SQL.

**Condições de entrada:** Tres caminhos: dois com aaa e outro com bbb de mesmo tamanho.

**Como é feito:** Coletar e agrupar exclusivamente pela view, comparando registros publicados.

**Condições de saída e aprovação:** Um grupo com duas ocorrencias; mesmo nome/tamanho nao confunde conteudos diferentes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca02_ca03_distinct_occurrences_and_sql_grouping -v
```

<a id="inventoryfunctionaltests-test_ca04_incremental_reuses_without_reading_and_keeps_date"></a>

## `InventoryFunctionalTests.test_ca04_incremental_reuses_without_reading_and_keeps_date`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca04_incremental_reuses_without_reading_and_keeps_date`.

**Código:** [test_acervo_inventory.py, linha 77](../../tests/test_acervo_inventory.py#L77).

**Objetivo:** CA-04: reutilizar hash sem reabrir conteudo e conservar data real.

**Condições de entrada:** Publicacao previa de um arquivo.

**Como é feito:** Executar incremental com open_source instrumentado para falhar se chamado; consultar dados e tamanho do historico.

**Condições de saída e aprovação:** Retorno 0, origem_hash reutilizado, data anterior mantida e somente um registro de historico substantivo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca04_incremental_reuses_without_reading_and_keeps_date -v
```

<a id="inventoryfunctionaltests-test_ca05_add_modify_remove_and_reappear_with_history"></a>

## `InventoryFunctionalTests.test_ca05_add_modify_remove_and_reappear_with_history`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca05_add_modify_remove_and_reappear_with_history`.

**Código:** [test_acervo_inventory.py, linha 89](../../tests/test_acervo_inventory.py#L89).

**Objetivo:** CA-05: registrar novos, alterados, removidos e reaparecimento.

**Condições de entrada:** Publicacao inicial de alterado e removido.

**Como é feito:** Alterar bytes, remover caminho, adicionar novo; executar incremental; recriar removido e atualizar novamente.

**Condições de saída e aprovação:** Hash novo correto, removido sem hash utilizavel e historico com removido/reaparecido.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca05_add_modify_remove_and_reappear_with_history -v
```

<a id="inventoryfunctionaltests-test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal"></a>

## `InventoryFunctionalTests.test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal`.

**Código:** [test_acervo_inventory.py, linha 106](../../tests/test_acervo_inventory.py#L106).

**Objetivo:** CA-06: publicar cobertura parcial sem inferir ausencia falsa.

**Condições de entrada:** Publicacao com visivel e bloqueado/antigo.

**Como é feito:** Injetar PermissionError de enumeracao em bloqueado; executar incremental e ler resumo/erros.

**Condições de saída e aprovação:** Retorno 2, antigo nao_verificado e sem hash atual, cobertura parcial e ocorrencia registrada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal -v
```

<a id="inventoryfunctionaltests-test_ca07_unavailable_or_replaced_root_keeps_publication"></a>

## `InventoryFunctionalTests.test_ca07_unavailable_or_replaced_root_keeps_publication`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca07_unavailable_or_replaced_root_keeps_publication`.

**Código:** [test_acervo_inventory.py, linha 125](../../tests/test_acervo_inventory.py#L125).

**Objetivo:** CA-07: preservar publicacao se raiz sumir ou mudar identidade.

**Condições de entrada:** Inventario publicado de a.

**Como é feito:** Renomear raiz para simular desconexao; executar; criar outra pasta no caminho antigo e repetir.

**Condições de saída e aprovação:** Ambas falham com codigo 1 e todos os registros publicados anteriores ficam identicos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca07_unavailable_or_replaced_root_keeps_publication -v
```

<a id="inventoryfunctionaltests-test_ca08_mutation_and_read_errors_never_publish_usable_hash"></a>

## `InventoryFunctionalTests.test_ca08_mutation_and_read_errors_never_publish_usable_hash`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca08_mutation_and_read_errors_never_publish_usable_hash`.

**Código:** [test_acervo_inventory.py, linha 137](../../tests/test_acervo_inventory.py#L137).

**Objetivo:** CA-08: descartar hashes instaveis e inacessiveis.

**Condições de entrada:** Arquivo muda durante hashing; outro tem leitura negada por simulacao.

**Como é feito:** Injetar mutacao apos hash e PermissionError em open_source com repeticao limitada.

**Condições de saída e aprovação:** Retorno 2; status instavel/inacessivel e nenhum hash atual utilizavel nesses caminhos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca08_mutation_and_read_errors_never_publish_usable_hash -v
```

<a id="inventoryfunctionaltests-test_ca09_publication_rollback_and_resume_same_operation"></a>

## `InventoryFunctionalTests.test_ca09_publication_rollback_and_resume_same_operation`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca09_publication_rollback_and_resume_same_operation`.

**Código:** [test_acervo_inventory.py, linha 155](../../tests/test_acervo_inventory.py#L155).

**Objetivo:** CA-09: rollback de publicacao e retomada da mesma operacao.

**Condições de entrada:** Publicacao old; origem alterada para new e UUID de operacao fixo.

**Como é feito:** Injetar erro durante transacao de publicacao; consultar estado anterior; retomar mesmo UUID sem falha.

**Condições de saída e aprovação:** Falha inicial 1 preserva publicacao anterior; retomada 0 publica hash de new sem outra operacao.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca09_publication_rollback_and_resume_same_operation -v
```

<a id="inventoryfunctionaltests-test_ca10_resume_reenumerates_new_changed_and_removed_staging"></a>

## `InventoryFunctionalTests.test_ca10_resume_reenumerates_new_changed_and_removed_staging`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca10_resume_reenumerates_new_changed_and_removed_staging`.

**Código:** [test_acervo_inventory.py, linha 169](../../tests/test_acervo_inventory.py#L169).

**Objetivo:** CA-10: reenumerar depois de parada sem publicar staging obsoleto.

**Condições de entrada:** Tres arquivos; lote=1 e operacao conhecida.

**Como é feito:** Interromper na terceira entrada; alterar primeira observada, excluir segunda e incluir novo; retomar mesma operacao.

**Condições de saída e aprovação:** Cancelamento 130; retomada 0, alterado atualizado, novo incluido e excluido do staging antigo nao publicado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca10_resume_reenumerates_new_changed_and_removed_staging -v
```

<a id="inventoryfunctionaltests-test_ca11_verification_preserves_old_and_new_hash_dates"></a>

## `InventoryFunctionalTests.test_ca11_verification_preserves_old_and_new_hash_dates`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca11_verification_preserves_old_and_new_hash_dates`.

**Código:** [test_acervo_inventory.py, linha 188](../../tests/test_acervo_inventory.py#L188).

**Objetivo:** CA-11: preservar hashes/datas de referencia e divergencia de verificacao.

**Condições de entrada:** a=old publicado, depois a=new de mesmo tamanho.

**Como é feito:** Executar modo verificacao e consultar historico de arquivo.

**Condições de saída e aprovação:** Tipo divergencia_hash; antes/depois com digests corretos e nova data de leitura.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca11_verification_preserves_old_and_new_hash_dates -v
```

<a id="inventoryfunctionaltests-test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed"></a>

## `InventoryFunctionalTests.test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed`.

**Código:** [test_acervo_inventory.py, linha 201](../../tests/test_acervo_inventory.py#L201).

**Objetivo:** CA-12: representar hardlinks e nao seguir ciclos simbolicos.

**Condições de entrada:** Arquivo original e hardlink real; tenta criar symlink ciclico quando permitido.

**Como é feito:** Coletar em modo completo.

**Condições de saída e aprovação:** Duas ocorrencias distintas com mesmo hash; sem recursao pelo link. No Windows sem privilegio, ramo de symlink nao e executado; hardlink permanece real.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed -v
```

<a id="inventoryfunctionaltests-test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source"></a>

## `InventoryFunctionalTests.test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source`.

**Código:** [test_acervo_inventory.py, linha 212](../../tests/test_acervo_inventory.py#L212).

**Objetivo:** CA-13/17: consultar, exportar e copiar SQLite sem acessar origem.

**Condições de entrada:** Publicacao valida; raiz renomeada simulando desconexao.

**Como é feito:** Instrumentar os.stat para rejeitar acesso ao caminho original; resumir, paginar, exportar CSV tecnico/legado e copiar banco.

**Condições de saída e aprovação:** Operacoes offline funcionam; copia integra preserva UUID e ocorrencias.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source -v
```

<a id="inventoryfunctionaltests-test_ca14_ca20_two_roots_keep_same_relative_path_independent"></a>

## `InventoryFunctionalTests.test_ca14_ca20_two_roots_keep_same_relative_path_independent`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca14_ca20_two_roots_keep_same_relative_path_independent`.

**Código:** [test_acervo_inventory.py, linha 229](../../tests/test_acervo_inventory.py#L229).

**Objetivo:** CA-14/20: isolar duas raizes com caminho relativo igual.

**Condições de entrada:** Duas raizes com a e conteudos distintos.

**Como é feito:** Publicar cada raiz separadamente, comparar IDs/datas e tentar exportacao legada sem raiz unica.

**Condições de saída e aprovação:** Ocorrencias independentes; data da raiz nao selecionada preservada; exportacao global legada recusada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca14_ca20_two_roots_keep_same_relative_path_independent -v
```

<a id="inventoryfunctionaltests-test_ca15_writer_lock_excludes_process_and_keeps_readers_available"></a>

## `InventoryFunctionalTests.test_ca15_writer_lock_excludes_process_and_keeps_readers_available`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca15_writer_lock_excludes_process_and_keeps_readers_available`.

**Código:** [test_acervo_inventory.py, linha 245](../../tests/test_acervo_inventory.py#L245).

**Objetivo:** CA-15: excluir escritor concorrente e permitir leitura.

**Condições de entrada:** Publicacao valida e WriterLock ativo no processo do teste.

**Como é feito:** Executar CLI de nova coleta em subprocesso e consultar resumo enquanto trava esta retida.

**Condições de saída e aprovação:** Segundo escritor retorna 1; leitor consulta ultima publicacao sem perda de registros.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca15_writer_lock_excludes_process_and_keeps_readers_available -v
```

<a id="inventoryfunctionaltests-test_ca16_cancel_export_preserves_previous_and_operation_is_resumable"></a>

## `InventoryFunctionalTests.test_ca16_cancel_export_preserves_previous_and_operation_is_resumable`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca16_cancel_export_preserves_previous_and_operation_is_resumable`.

**Código:** [test_acervo_inventory.py, linha 253](../../tests/test_acervo_inventory.py#L253).

**Objetivo:** CA-16: cancelar CSV mantendo saida anterior.

**Condições de entrada:** Banco publicado, arquivo CSV anterior e evento de cancelamento ativado.

**Como é feito:** Exportar com sobrescrita autorizada e cancelamento; capturar excecao.

**Condições de saída e aprovação:** Cancelled/SQLite interrompido e bytes do CSV anterior preservados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca16_cancel_export_preserves_previous_and_operation_is_resumable -v
```

<a id="inventoryfunctionaltests-test_ca18_exclusions_overlap_and_outputs_inside_source_rejected"></a>

## `InventoryFunctionalTests.test_ca18_exclusions_overlap_and_outputs_inside_source_rejected`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca18_exclusions_overlap_and_outputs_inside_source_rejected`.

**Código:** [test_acervo_inventory.py, linha 264](../../tests/test_acervo_inventory.py#L264).

**Objetivo:** CA-18: aplicar exclusoes e recusar sobreposicao/saida interna.

**Condições de entrada:** Outra raiz com a.tmp e valido.txt; politica exclui *.tmp.

**Como é feito:** Coletar raiz selecionada; tentar cadastrar raiz aninhada e exportar para origem.

**Condições de saída e aprovação:** Apenas valido.txt publicado; sobreposicao e exportacao interna recusadas sem criar saida.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca18_exclusions_overlap_and_outputs_inside_source_rejected -v
```

<a id="inventoryfunctionaltests-test_ca19_legacy_round_trip_and_unrepresentable_paths"></a>

## `InventoryFunctionalTests.test_ca19_legacy_round_trip_and_unrepresentable_paths`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca19_legacy_round_trip_and_unrepresentable_paths`.

**Código:** [test_acervo_inventory.py, linha 280](../../tests/test_acervo_inventory.py#L280).

**Objetivo:** CA-19: manter compatibilidade com detector e dashboard legados.

**Condições de entrada:** Dois arquivos identicos e CSV de uma raiz.

**Como é feito:** Exportar legado, executar detectar_duplicatas e dashboard_from_duplicatas sem reler originais; conferir cabecalho e metadados.

**Condições de saída e aprovação:** CSV com cinco colunas contratuais, dashboard gerado e metadata.json adjacente.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca19_legacy_round_trip_and_unrepresentable_paths -v
```

<a id="inventoryfunctionaltests-test_ca23_source_is_readonly_and_no_auxiliary_is_created"></a>

## `InventoryFunctionalTests.test_ca23_source_is_readonly_and_no_auxiliary_is_created`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca23_source_is_readonly_and_no_auxiliary_is_created`.

**Código:** [test_acervo_inventory.py, linha 295](../../tests/test_acervo_inventory.py#L295).

**Objetivo:** CA-23: coletar em origem somente leitura sem auxiliares.

**Condições de entrada:** Arquivo sem permissao de escrita; no POSIX diretorio 0555; snapshot de caminhos/bytes.

**Como é feito:** Executar coleta, restaurar permissoes somente para limpeza e comparar snapshot final.

**Condições de saída e aprovação:** Retorno 0 e nenhum caminho/byte adicionado ou modificado na origem.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca23_source_is_readonly_and_no_auxiliary_is_created -v
```

<a id="inventoryfunctionaltests-test_ca24_replay_after_commit_is_idempotent_even_initial_incremental"></a>

## `InventoryFunctionalTests.test_ca24_replay_after_commit_is_idempotent_even_initial_incremental`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca24_replay_after_commit_is_idempotent_even_initial_incremental`.

**Código:** [test_acervo_inventory.py, linha 309](../../tests/test_acervo_inventory.py#L309).

**Objetivo:** CA-24: reconhecer commit anterior antes de status done.

**Condições de entrada:** Operacao inicial solicitada como incremental e arquivo conhecido.

**Como é feito:** Injetar falha depois do commit; reenviar mesmo UUID com conteudo instrumentado para impedir nova leitura.

**Condições de saída e aprovação:** Excecao inicial nao desfaz publicacao; replay retorna 0, registros identicos e uma unica execucao.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca24_replay_after_commit_is_idempotent_even_initial_incremental -v
```

<a id="inventoryfunctionaltests-test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive"></a>

## `InventoryFunctionalTests.test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive`.

**Código:** [test_acervo_inventory.py, linha 323](../../tests/test_acervo_inventory.py#L323).

**Objetivo:** CA-25: preservar estado perante disco cheio e banco invalido.

**Condições de entrada:** Publicacao valida, bancos corrompido e versao futura artificiais.

**Como é feito:** Simular erro SQLite de espaco antes de transacao; consultar publicacao; abrir bancos invalidos.

**Condições de saída e aprovação:** Estado anterior intacto; erros claros, sem reparo ou conversao automatica.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive -v
```

<a id="inventoryfunctionaltests-test_case_collision_remap_confirmation_and_full_revalidation"></a>

## `InventoryFunctionalTests.test_case_collision_remap_confirmation_and_full_revalidation`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_case_collision_remap_confirmation_and_full_revalidation`.

**Código:** [test_acervo_inventory.py, linha 346](../../tests/test_acervo_inventory.py#L346).

**Objetivo:** Exigir confirmacao de remapeamento e coleta completa seguinte.

**Condições de entrada:** Raiz publicada movida para nova pasta do mesmo storage declarado.

**Como é feito:** Tentar remapeamento sem confirmacao; confirmar e solicitar incremental.

**Condições de saída e aprovação:** Sem confirmacao gera ValueError; operacao seguinte usa modo completo e termina 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_case_collision_remap_confirmation_and_full_revalidation -v
```

<a id="inventoryfunctionaltests-test_pagination_filters_and_parameterized_search"></a>

## `InventoryFunctionalTests.test_pagination_filters_and_parameterized_search`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_pagination_filters_and_parameterized_search`.

**Código:** [test_acervo_inventory.py, linha 357](../../tests/test_acervo_inventory.py#L357).

**Objetivo:** Paginar com cursor e filtros parametrizados sem interpolacao SQL.

**Condições de entrada:** Sete arquivos TXT publicados em sub/.

**Como é feito:** Consultar duas paginas de tres por nome, filtrar prefixo/extensao, pesquisar texto com SQL literal e tentar ordenacao indevida.

**Condições de saída e aprovação:** Paginas sem IDs repetidos, texto SQL tratado como dado sem resultados e ordenacao arbitraria recusada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_pagination_filters_and_parameterized_search -v
```

<a id="inventoryfunctionaltests-test_cli_creation_scan_summary_and_export"></a>

## `InventoryFunctionalTests.test_cli_creation_scan_summary_and_export`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_cli_creation_scan_summary_and_export`.

**Código:** [test_acervo_inventory.py, linha 369](../../tests/test_acervo_inventory.py#L369).

**Objetivo:** Executar CLI real para coleta e resumo.

**Condições de entrada:** Banco e raiz temporarios criados pela fixture; arquivo a conhecido.

**Como é feito:** Executar subcomandos executar/completo e resumo em subprocessos usando o mesmo Python do teste; interpretar JSON.

**Condições de saída e aprovação:** Ambos retornam zero e resumo informa um arquivo presente com hash. Exportacao e criacao sao exercitadas pelas APIs nos demais casos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_cli_creation_scan_summary_and_export -v
```

<a id="inventoryfunctionaltests-test_case_collisions_fail_without_silent_overwrite"></a>

## `InventoryFunctionalTests.test_case_collisions_fail_without_silent_overwrite`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_case_collisions_fail_without_silent_overwrite`.

**Código:** [test_acervo_inventory.py, linha 378](../../tests/test_acervo_inventory.py#L378).

**Objetivo:** Impedir colisao silenciosa da chave de caminho.

**Condições de entrada:** Raiz declarada insensivel; iterador simula nomes a e A.

**Como é feito:** Coletar com dois nomes para mesma chave na mesma passagem.

**Condições de saída e aprovação:** Retorno fatal 1; nenhuma publicacao da raiz conflitante.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_case_collisions_fail_without_silent_overwrite -v
```

<a id="inventoryfunctionaltests-test_hashes_are_recomputed_in_full_and_verification_modes"></a>

## `InventoryFunctionalTests.test_hashes_are_recomputed_in_full_and_verification_modes`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_hashes_are_recomputed_in_full_and_verification_modes`.

**Código:** [test_acervo_inventory.py, linha 394](../../tests/test_acervo_inventory.py#L394).

**Objetivo:** Recalcular conteudo em completo e verificacao.

**Condições de entrada:** Arquivo previamente publicado.

**Como é feito:** Instrumentar open_source e executar cada um dos dois modos.

**Condições de saída e aprovação:** Cada modo abre o arquivo uma vez e conclui 0; nao reutiliza hash da execucao anterior.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_hashes_are_recomputed_in_full_and_verification_modes -v
```

<a id="inventoryfunctionaltests-test_outputs_database_in_source_and_overwrite_without_confirmation_rejected"></a>

## `InventoryFunctionalTests.test_outputs_database_in_source_and_overwrite_without_confirmation_rejected`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_outputs_database_in_source_and_overwrite_without_confirmation_rejected`.

**Código:** [test_acervo_inventory.py, linha 403](../../tests/test_acervo_inventory.py#L403).

**Objetivo:** Recusar banco/saida na origem e sobrescrita nao autorizada.

**Condições de entrada:** Banco criado dentro de futura raiz e CSV anterior fora dela.

**Como é feito:** Tentar cadastrar raiz contendo banco, exportar sobre banco e exportar sobre CSV sem flag.

**Condições de saída e aprovação:** Cadastro recusado sem raiz parcial, banco nao substituido e CSV anterior preservado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_outputs_database_in_source_and_overwrite_without_confirmation_rejected -v
```

<a id="inventoryfunctionaltests-test_effective_read_limit_uses_actual_bytes_and_retry_is_bounded"></a>

## `InventoryFunctionalTests.test_effective_read_limit_uses_actual_bytes_and_retry_is_bounded`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_effective_read_limit_uses_actual_bytes_and_retry_is_bounded`.

**Código:** [test_acervo_inventory.py, linha 419](../../tests/test_acervo_inventory.py#L419).

**Objetivo:** Aplicar limite efetivo de bytes e repetir erro transitorio.

**Condições de entrada:** Arquivo de 1 MiB + 100 bytes.

**Como é feito:** Coletar com limite 2 MiB/s e medir duracao; depois simular primeira abertura falhando e segunda funcionando.

**Condições de saída e aprovação:** Duracao >=0,5 s, sucesso; exatamente duas aberturas na tentativa com falha transitoria.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_effective_read_limit_uses_actual_bytes_and_retry_is_bounded -v
```

<a id="inventoryfunctionaltests-test_partial_legacy_export_requires_confirmation_and_keeps_coverage"></a>

## `InventoryFunctionalTests.test_partial_legacy_export_requires_confirmation_and_keeps_coverage`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_partial_legacy_export_requires_confirmation_and_keeps_coverage`.

**Código:** [test_acervo_inventory.py, linha 438](../../tests/test_acervo_inventory.py#L438).

**Objetivo:** Exigir confirmacao para legado de publicacao parcial.

**Condições de entrada:** Leitura negada simulada produz publicacao com erros.

**Como é feito:** Exportar legado sem e com aceitar-parcial.

**Condições de saída e aprovação:** Sem confirmacao recusado; com confirmacao exporta zero validos e cobertura parcial explicita.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_partial_legacy_export_requires_confirmation_and_keeps_coverage -v
```

<a id="inventoryfunctionaltests-test_changed_resume_parameters_rejected_and_discard_keeps_publication"></a>

## `InventoryFunctionalTests.test_changed_resume_parameters_rejected_and_discard_keeps_publication`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_changed_resume_parameters_rejected_and_discard_keeps_publication`.

**Código:** [test_acervo_inventory.py, linha 450](../../tests/test_acervo_inventory.py#L450).

**Objetivo:** Congelar modo e permitir descarte apenas do staging local.

**Condições de entrada:** Operacao cancelada antes de publicar, UUID persistido.

**Como é feito:** Tentar alterar modo; descartar explicitamente e tentar retomar.

**Condições de saída e aprovação:** Alteracao e retomada de descartada recusadas; publicacao permanece vazia, sem alterar storage.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_changed_resume_parameters_rejected_and_discard_keeps_publication -v
```

<a id="inventoryfunctionaltests-test_linux_literal_backslash_newline_fifo_and_external_symlink"></a>

## `InventoryFunctionalTests.test_linux_literal_backslash_newline_fifo_and_external_symlink`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_linux_literal_backslash_newline_fifo_and_external_symlink`.

**Código:** [test_acervo_inventory.py, linha 465](../../tests/test_acervo_inventory.py#L465).

**Objetivo:** Preservar nomes Linux especiais e ignorar FIFO/link externo.

**Condições de entrada:** POSIX: nomes com barra invertida literal/quebra de linha, FIFO e symlink externo.

**Como é feito:** Coletar, exportar CSV tecnico e tentar exportacao legada.

**Condições de saída e aprovação:** Somente dois arquivos regulares presentes; nomes originais conservados; legado nao representavel recusado sem saida final. SKIP no Windows.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_linux_literal_backslash_newline_fifo_and_external_symlink -v
```

<a id="inventoryfunctionaltests-test_windows_real_long_path_with_unicode"></a>

## `InventoryFunctionalTests.test_windows_real_long_path_with_unicode`

**Identificador:** `test_acervo_inventory.InventoryFunctionalTests.test_windows_real_long_path_with_unicode`.

**Código:** [test_acervo_inventory.py, linha 480](../../tests/test_acervo_inventory.py#L480).

**Objetivo:** Validar caminho real longo Windows com Unicode.

**Condições de entrada:** Windows: caminho com mais de 260 caracteres e nomes acentuados.

**Como é feito:** Criar arquivo por io_path e executar coleta completa.

**Condições de saída e aprovação:** Retorno 0 e SHA-256 correto do arquivo profundo. SKIP fora do Windows.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory.py -k InventoryFunctionalTests.test_windows_real_long_path_with_unicode -v
```
