# Inventário: progresso em memória sem recuperação abrupta

[Voltar ao catálogo](README.md)

Total: **10 testes**.

## Preparação e método comuns

SQLite, raízes e fila temporários, fora de dados de produção. Coleta e publicação reais, SQL instrumentado e conexão leitora independente. Falha transacional, cancelamento e subprocesso com os._exit testam preservação da base. CLI, trava e Worker reais; interface Tk com enfileiramento simulado. Staging temporário em RAM preserva WAL/FULL da base principal.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -v
```

## Casos documentados

- [InventoryWithoutCheckpointTests.test_collection_uses_memory_and_only_publishes_at_end](#inventorywithoutcheckpointtests-test_collection_uses_memory_and_only_publishes_at_end)
- [InventoryWithoutCheckpointTests.test_publication_failure_rolls_back_and_requires_new_operation](#inventorywithoutcheckpointtests-test_publication_failure_rolls_back_and_requires_new_operation)
- [InventoryWithoutCheckpointTests.test_incremental_reuses_published_inventory_not_interrupted_progress](#inventorywithoutcheckpointtests-test_incremental_reuses_published_inventory_not_interrupted_progress)
- [InventoryWithoutCheckpointTests.test_old_protected_staging_is_preserved](#inventorywithoutcheckpointtests-test_old_protected_staging_is_preserved)
- [InventoryWithoutCheckpointTests.test_cancel_discards_memory_and_cli_refuses_resume](#inventorywithoutcheckpointtests-test_cancel_discards_memory_and_cli_refuses_resume)
- [InventoryWithoutCheckpointTests.test_real_crash_keeps_previous_publication_and_database_integrity](#inventorywithoutcheckpointtests-test_real_crash_keeps_previous_publication_and_database_integrity)
- [InventoryWithoutCheckpointTests.test_multiple_roots_publish_occurrences_without_staging_leak](#inventorywithoutcheckpointtests-test_multiple_roots_publish_occurrences_without_staging_leak)
- [InventoryWithoutCheckpointTests.test_worker_pause_then_restart_creates_new_operation](#inventorywithoutcheckpointtests-test_worker_pause_then_restart_creates_new_operation)
- [InventoryWithoutCheckpointTests.test_real_ui_flag_and_history_block_disabled_resume](#inventorywithoutcheckpointtests-test_real_ui_flag_and_history_block_disabled_resume)
- [InventoryWithoutCheckpointTests.test_cli_flag_and_writer_lock_remain_effective](#inventorywithoutcheckpointtests-test_cli_flag_and_writer_lock_remain_effective)

<a id="inventorywithoutcheckpointtests-test_collection_uses_memory_and_only_publishes_at_end"></a>

## `InventoryWithoutCheckpointTests.test_collection_uses_memory_and_only_publishes_at_end`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_collection_uses_memory_and_only_publishes_at_end`.

**Código:** [test_inventory_no_checkpoint.py, linha 45](../../tests/test_inventory_no_checkpoint.py#L45).

**Objetivo:** Manter progresso em RAM sem gravar staging ou contadores periódicos na base.

**Condições de entrada:** Banco e raiz temporários com dois arquivos; lote 1.

**Como é feito:** Instrumentar SQL e consultar a base por conexão separada nas fases de coleta/publicação.

**Condições de saída e aprovação:** Sem observações persistentes ou publicação parcial; dois arquivos publicados ao fim, sem UPDATE periódico de contadores; WAL e synchronous FULL mantidos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_collection_uses_memory_and_only_publishes_at_end -v
```

<a id="inventorywithoutcheckpointtests-test_publication_failure_rolls_back_and_requires_new_operation"></a>

## `InventoryWithoutCheckpointTests.test_publication_failure_rolls_back_and_requires_new_operation`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_publication_failure_rolls_back_and_requires_new_operation`.

**Código:** [test_inventory_no_checkpoint.py, linha 65](../../tests/test_inventory_no_checkpoint.py#L65).

**Objetivo:** Preservar publicação anterior e impedir reaproveitamento do progresso volátil.

**Condições de entrada:** Inventário publicado e arquivo alterado.

**Como é feito:** Injetar OSError durante publicação; tentar reexecutar/retomar UUID interrompido; iniciar nova operação completa.

**Condições de saída e aprovação:** Falha retorna 1 e conserva publicação; UUID antigo recusado, novo conclui; staging vazio e integrity_check ok.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_publication_failure_rolls_back_and_requires_new_operation -v
```

<a id="inventorywithoutcheckpointtests-test_incremental_reuses_published_inventory_not_interrupted_progress"></a>

## `InventoryWithoutCheckpointTests.test_incremental_reuses_published_inventory_not_interrupted_progress`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_incremental_reuses_published_inventory_not_interrupted_progress`.

**Código:** [test_inventory_no_checkpoint.py, linha 82](../../tests/test_inventory_no_checkpoint.py#L82).

**Objetivo:** Manter semântica dos modos incremental e verificação.

**Condições de entrada:** Publicação completa concluída sem checkpoint.

**Como é feito:** Executar incremental com hash_file proibido; executar verificação normalmente.

**Condições de saída e aprovação:** Incremental reutiliza a base publicada sem releitura; verificação recalcula dois hashes; ambos retornam 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_incremental_reuses_published_inventory_not_interrupted_progress -v
```

<a id="inventorywithoutcheckpointtests-test_old_protected_staging_is_preserved"></a>

## `InventoryWithoutCheckpointTests.test_old_protected_staging_is_preserved`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_old_protected_staging_is_preserved`.

**Código:** [test_inventory_no_checkpoint.py, linha 91](../../tests/test_inventory_no_checkpoint.py#L91).

**Objetivo:** Não alterar checkpoints de outras operações protegidas.

**Condições de entrada:** Operação protegida falhou antes da publicação e deixou dois registros de staging.

**Como é feito:** Guardar registros persistidos; executar nova operação sem proteção.

**Condições de saída e aprovação:** Nova publicação conclui e os registros antigos permanecem idênticos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_old_protected_staging_is_preserved -v
```

<a id="inventorywithoutcheckpointtests-test_cancel_discards_memory_and_cli_refuses_resume"></a>

## `InventoryWithoutCheckpointTests.test_cancel_discards_memory_and_cli_refuses_resume`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_cancel_discards_memory_and_cli_refuses_resume`.

**Código:** [test_inventory_no_checkpoint.py, linha 103](../../tests/test_inventory_no_checkpoint.py#L103).

**Objetivo:** Recusar retomada de execução sem proteção após cancelamento.

**Condições de entrada:** Operação sem proteção, lote 1.

**Como é feito:** Injetar Cancelled antes de publicar; solicitar retomar pela CLI sem passar a opção.

**Condições de saída e aprovação:** Retorno 130 na operação e 1 na CLI com mensagem sem checkpoint; nenhuma publicação ou observação persistente.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_cancel_discards_memory_and_cli_refuses_resume -v
```

<a id="inventorywithoutcheckpointtests-test_real_crash_keeps_previous_publication_and_database_integrity"></a>

## `InventoryWithoutCheckpointTests.test_real_crash_keeps_previous_publication_and_database_integrity`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_real_crash_keeps_previous_publication_and_database_integrity`.

**Código:** [test_inventory_no_checkpoint.py, linha 115](../../tests/test_inventory_no_checkpoint.py#L115).

**Objetivo:** Comprovar rollback após encerramento abrupto real.

**Condições de entrada:** Publicação existente e conteúdo alterado.

**Como é feito:** Subprocesso termina com os._exit(89) durante publicação; consultar integridade, tentar retomar e iniciar nova operação.

**Condições de saída e aprovação:** Publicação anterior intacta; integrity_check ok e staging vazio; retomada recusada; nova varredura conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_real_crash_keeps_previous_publication_and_database_integrity -v
```

<a id="inventorywithoutcheckpointtests-test_multiple_roots_publish_occurrences_without_staging_leak"></a>

## `InventoryWithoutCheckpointTests.test_multiple_roots_publish_occurrences_without_staging_leak`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_multiple_roots_publish_occurrences_without_staging_leak`.

**Código:** [test_inventory_no_checkpoint.py, linha 138](../../tests/test_inventory_no_checkpoint.py#L138).

**Objetivo:** Publicar ocorrências definitivas de várias raízes sem persistir staging.

**Condições de entrada:** Duas raízes com quatro arquivos ao todo.

**Como é feito:** Injetar falhas de leitura e ocorrências em hash_file; executar com lote 1 sem proteção.

**Condições de saída e aprovação:** Retorno 2, quatro ocorrências de permissão e duas execuções registradas; nenhuma observação persistente.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_multiple_roots_publish_occurrences_without_staging_leak -v
```

<a id="inventorywithoutcheckpointtests-test_worker_pause_then_restart_creates_new_operation"></a>

## `InventoryWithoutCheckpointTests.test_worker_pause_then_restart_creates_new_operation`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_worker_pause_then_restart_creates_new_operation`.

**Código:** [test_inventory_no_checkpoint.py, linha 155](../../tests/test_inventory_no_checkpoint.py#L155).

**Objetivo:** Manter pausa cooperativa e reiniciar com novo UUID.

**Condições de entrada:** Worker e subprocesso reais; arquivo de 4 MiB e limite de 4 MiB/s.

**Como é feito:** Pausar após leitura começar, conferir estabilidade do contador, retomar mesmo processo, parar e reiniciar worker.

**Condições de saída e aprovação:** Pausa mantém processo e cessa leitura; reinício troca UUID, recalcula a.bin e publica dois arquivos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_worker_pause_then_restart_creates_new_operation -v
```

<a id="inventorywithoutcheckpointtests-test_real_ui_flag_and_history_block_disabled_resume"></a>

## `InventoryWithoutCheckpointTests.test_real_ui_flag_and_history_block_disabled_resume`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_real_ui_flag_and_history_block_disabled_resume`.

**Código:** [test_inventory_no_checkpoint.py, linha 217](../../tests/test_inventory_no_checkpoint.py#L217).

**Objetivo:** Propagar checkbox e bloquear retomada pelo histórico.

**Condições de entrada:** Aba Tk real, banco temporário e enqueue simulado.

**Como é feito:** Conferir padrão, marcar opção, executar, inspecionar builder e selecionar registro sem proteção no histórico.

**Condições de saída e aprovação:** Padrão desmarcado; flag no payload/CLI; botão Retomar desabilitado e callback não enfileira retomada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_real_ui_flag_and_history_block_disabled_resume -v
```

<a id="inventorywithoutcheckpointtests-test_cli_flag_and_writer_lock_remain_effective"></a>

## `InventoryWithoutCheckpointTests.test_cli_flag_and_writer_lock_remain_effective`

**Identificador:** `test_inventory_no_checkpoint.InventoryWithoutCheckpointTests.test_cli_flag_and_writer_lock_remain_effective`.

**Código:** [test_inventory_no_checkpoint.py, linha 254](../../tests/test_inventory_no_checkpoint.py#L254).

**Objetivo:** Exercitar flag real da CLI e trava de escritor.

**Condições de entrada:** Banco com dois arquivos e WriterLock adquirido.

**Como é feito:** Executar CLI sem proteção com trava ocupada; liberar e repetir.

**Condições de saída e aprovação:** Primeira retorna 1 indicando escritor ativo; segunda retorna 0 e publica dois arquivos com política registrada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_inventory_no_checkpoint.py -k InventoryWithoutCheckpointTests.test_cli_flag_and_writer_lock_remain_effective -v
```
