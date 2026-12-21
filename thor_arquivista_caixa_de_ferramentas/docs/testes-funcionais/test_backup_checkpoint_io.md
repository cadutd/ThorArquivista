# Backup: escrita de checkpoints e recuperação

[Voltar ao catálogo](README.md)

Total: **7 testes**.

## Preparação e método comuns

Cada método cria plano, origens e destino em TemporaryDirectory. Usa SQLite e operações de cópia reais, instrumentação de gravações e falhas pontuais; um subprocesso encerra abruptamente com os._exit, sem cleanup, para comprovar recuperação pelo diário. Não mede desgaste físico do SSD nem depende do acervo do usuário.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -v
```

## Casos documentados

- [BackupCheckpointIoTests.test_metadata_writes_do_not_grow_per_file](#backupcheckpointiotests-test_metadata_writes_do_not_grow_per_file)
- [BackupCheckpointIoTests.test_hash_cache_batches_commits_and_flushes_on_close](#backupcheckpointiotests-test_hash_cache_batches_commits_and_flushes_on_close)
- [BackupCheckpointIoTests.test_time_limit_flushes_pending_cache_and_progress](#backupcheckpointiotests-test_time_limit_flushes_pending_cache_and_progress)
- [BackupCheckpointIoTests.test_process_crash_before_manifest_publication_recovers_without_recopies](#backupcheckpointiotests-test_process_crash_before_manifest_publication_recovers_without_recopies)
- [BackupCheckpointIoTests.test_failure_between_root_manifests_is_recoverable](#backupcheckpointiotests-test_failure_between_root_manifests_is_recoverable)
- [BackupCheckpointIoTests.test_legacy_json_checkpoint_resumes_with_incremental_rows](#backupcheckpointiotests-test_legacy_json_checkpoint_resumes_with_incremental_rows)
- [BackupCheckpointIoTests.test_progress_commit_failure_is_reported_and_can_resume](#backupcheckpointiotests-test_progress_commit_failure_is_reported_and_can_resume)

<a id="backupcheckpointiotests-test_metadata_writes_do_not_grow_per_file"></a>

## `BackupCheckpointIoTests.test_metadata_writes_do_not_grow_per_file`

**Identificador:** `test_backup_checkpoint_io.BackupCheckpointIoTests.test_metadata_writes_do_not_grow_per_file`.

**Código:** [test_backup_checkpoint_io.py, linha 44](../../tests/test_backup_checkpoint_io.py#L44).

**Objetivo:** Limitar as regravações de JSON e manifestos durante a cópia.

**Condições de entrada:** 200 arquivos de 128 bytes, plano e destino temporários.

**Como é feito:** Instrumentar write_json e write_source_manifests durante backup real; examinar estados RUNNING, checkpoint final e linhas SQLite.

**Condições de saída e aprovação:** No máximo cinco JSONs considerando intervalo de tempo; duas publicações de manifestos; JSON RUNNING sem listas crescentes; 200 registros e cópias no final.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -k BackupCheckpointIoTests.test_metadata_writes_do_not_grow_per_file -v
```

<a id="backupcheckpointiotests-test_hash_cache_batches_commits_and_flushes_on_close"></a>

## `BackupCheckpointIoTests.test_hash_cache_batches_commits_and_flushes_on_close`

**Identificador:** `test_backup_checkpoint_io.BackupCheckpointIoTests.test_hash_cache_batches_commits_and_flushes_on_close`.

**Código:** [test_backup_checkpoint_io.py, linha 71](../../tests/test_backup_checkpoint_io.py#L71).

**Objetivo:** Agrupar commits do cache de hashes e preservar o lote final no fechamento.

**Condições de entrada:** ManifestCheckpoint real com batch_size=500 e SQLite temporário.

**Como é feito:** Inserir 499 hashes e consultar por outra conexão; inserir o 500º e consultar novamente; adicionar último hash, fechar e reabrir.

**Condições de saída e aprovação:** Antes do limite não há linhas persistidas; ao atingir 500 todas são visíveis; último hash fica disponível após reabrir.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -k BackupCheckpointIoTests.test_hash_cache_batches_commits_and_flushes_on_close -v
```

<a id="backupcheckpointiotests-test_time_limit_flushes_pending_cache_and_progress"></a>

## `BackupCheckpointIoTests.test_time_limit_flushes_pending_cache_and_progress`

**Identificador:** `test_backup_checkpoint_io.BackupCheckpointIoTests.test_time_limit_flushes_pending_cache_and_progress`.

**Código:** [test_backup_checkpoint_io.py, linha 87](../../tests/test_backup_checkpoint_io.py#L87).

**Objetivo:** Persistir lotes pequenos após o intervalo de tempo.

**Condições de entrada:** Cache de hashes e BackupProgress reais com registros pendentes.

**Como é feito:** Avançar monotonic por mock em seis segundos e chamar flush sem force.

**Condições de saída e aprovação:** Pendências do cache e progresso são confirmadas; linha de progresso permanece consultável.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -k BackupCheckpointIoTests.test_time_limit_flushes_pending_cache_and_progress -v
```

<a id="backupcheckpointiotests-test_process_crash_before_manifest_publication_recovers_without_recopies"></a>

## `BackupCheckpointIoTests.test_process_crash_before_manifest_publication_recovers_without_recopies`

**Identificador:** `test_backup_checkpoint_io.BackupCheckpointIoTests.test_process_crash_before_manifest_publication_recovers_without_recopies`.

**Código:** [test_backup_checkpoint_io.py, linha 104](../../tests/test_backup_checkpoint_io.py#L104).

**Objetivo:** Recuperar cópia publicada cujo manifesto ainda não foi materializado.

**Condições de entrada:** Backup anterior de a=old; origem alterada; subprocesso real encerra com os._exit(89) após publicar a cópia.

**Como é feito:** Conferir manifesto anterior e arquivo novo; retomar proibindo copy_file; examinar manifesto e versão anterior.

**Condições de saída e aprovação:** Retomada sem recópia; hash atualizado, uma única versão old e resumo correto.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -k BackupCheckpointIoTests.test_process_crash_before_manifest_publication_recovers_without_recopies -v
```

<a id="backupcheckpointiotests-test_failure_between_root_manifests_is_recoverable"></a>

## `BackupCheckpointIoTests.test_failure_between_root_manifests_is_recoverable`

**Identificador:** `test_backup_checkpoint_io.BackupCheckpointIoTests.test_failure_between_root_manifests_is_recoverable`.

**Código:** [test_backup_checkpoint_io.py, linha 132](../../tests/test_backup_checkpoint_io.py#L132).

**Objetivo:** Recuperar uma publicação de manifestos incompleta entre duas origens.

**Condições de entrada:** Plano com docs/a e images/b; falha injetada após gravar manifesto da primeira origem.

**Como é feito:** Executar e esperar erro; retomar proibindo novas cópias; conferir ambos os manifestos.

**Condições de saída e aprovação:** Retorno 2 inicial e 0 na retomada; duas cópias contabilizadas, ambas as entradas publicadas sem recópia.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -k BackupCheckpointIoTests.test_failure_between_root_manifests_is_recoverable -v
```

<a id="backupcheckpointiotests-test_legacy_json_checkpoint_resumes_with_incremental_rows"></a>

## `BackupCheckpointIoTests.test_legacy_json_checkpoint_resumes_with_incremental_rows`

**Identificador:** `test_backup_checkpoint_io.BackupCheckpointIoTests.test_legacy_json_checkpoint_resumes_with_incremental_rows`.

**Código:** [test_backup_checkpoint_io.py, linha 153](../../tests/test_backup_checkpoint_io.py#L153).

**Objetivo:** Manter compatibilidade com checkpoints JSON anteriores.

**Condições de entrada:** Checkpoint com rows/completed e status STOPPED; banco de progresso removido para reproduzir formato anterior.

**Como é feito:** Retomar proibindo copy_file; comparar run_id e resumo.

**Condições de saída e aprovação:** Mesmo run_id, sucesso e contagem da cópia preservada; nenhuma recópia.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -k BackupCheckpointIoTests.test_legacy_json_checkpoint_resumes_with_incremental_rows -v
```

<a id="backupcheckpointiotests-test_progress_commit_failure_is_reported_and_can_resume"></a>

## `BackupCheckpointIoTests.test_progress_commit_failure_is_reported_and_can_resume`

**Identificador:** `test_backup_checkpoint_io.BackupCheckpointIoTests.test_progress_commit_failure_is_reported_and_can_resume`.

**Código:** [test_backup_checkpoint_io.py, linha 166](../../tests/test_backup_checkpoint_io.py#L166).

**Objetivo:** Preservar recuperação quando o commit dos registros de progresso falha.

**Condições de entrada:** Arquivo temporário; primeira confirmação forçada do progresso falha com erro de disco cheio simulado.

**Como é feito:** Executar com falha pontual em BackupProgress.flush, verificar status FAILED e retomar.

**Condições de saída e aprovação:** Retorno 2 e FAILED inicialmente; retomada 0 com bytes originais corretos no destino.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -k BackupCheckpointIoTests.test_progress_commit_failure_is_reported_and_can_resume -v
```
