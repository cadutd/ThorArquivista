# Copiar: execução sem checkpoint

[Voltar ao catálogo](README.md)

Total: **8 testes**.

## Preparação e método comuns

Origem, destinos e fila temporários. CLI, arquivos, SHA-256, locks, Worker e tela Tk reais; callback de enfileiramento da tela simulado. Transferência corrompida e subprocesso encerrado por os._exit verificam preservação do arquivo final e tratamento dos temporários sem registro.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -v
```

## Casos documentados

- [CopyWithoutCheckpointTests.test_multiple_destinations_without_sqlite_keep_manifest_and_extras](#copywithoutcheckpointtests-test_multiple_destinations_without_sqlite_keep_manifest_and_extras)
- [CopyWithoutCheckpointTests.test_previous_checkpoint_is_ignored_and_preserved](#copywithoutcheckpointtests-test_previous_checkpoint_is_ignored_and_preserved)
- [CopyWithoutCheckpointTests.test_resume_disabled_is_rejected_without_creating_files](#copywithoutcheckpointtests-test_resume_disabled_is_rejected_without_creating_files)
- [CopyWithoutCheckpointTests.test_lock_is_enforced_in_both_modes](#copywithoutcheckpointtests-test_lock_is_enforced_in_both_modes)
- [CopyWithoutCheckpointTests.test_corrupt_transfer_preserves_old_file_and_cleans_own_temporary](#copywithoutcheckpointtests-test_corrupt_transfer_preserves_old_file_and_cleans_own_temporary)
- [CopyWithoutCheckpointTests.test_abrupt_exit_leaves_untracked_temporary_and_restart_copies_all](#copywithoutcheckpointtests-test_abrupt_exit_leaves_untracked_temporary_and_restart_copies_all)
- [CopyWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop](#copywithoutcheckpointtests-test_worker_pause_same_process_and_restart_after_stop)
- [CopyWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected](#copywithoutcheckpointtests-test_real_screen_option_reaches_cli_and_defaults_to_protected)

<a id="copywithoutcheckpointtests-test_multiple_destinations_without_sqlite_keep_manifest_and_extras"></a>

## `CopyWithoutCheckpointTests.test_multiple_destinations_without_sqlite_keep_manifest_and_extras`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_multiple_destinations_without_sqlite_keep_manifest_and_extras`.

**Código:** [test_copy_no_checkpoint.py, linha 47](../../tests/test_copy_no_checkpoint.py#L47).

**Objetivo:** Copiar e validar múltiplos destinos sem SQLite.

**Condições de entrada:** Dois arquivos na origem, dois destinos e um extra preexistente.

**Como é feito:** Executar CLI sem proteção e conferir bytes, manifesto e relatório de cada destino.

**Condições de saída e aprovação:** Zero cópias reutilizadas, dados corretos, extras preservados e nenhum checkpoint SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_multiple_destinations_without_sqlite_keep_manifest_and_extras -v
```

<a id="copywithoutcheckpointtests-test_previous_checkpoint_is_ignored_and_preserved"></a>

## `CopyWithoutCheckpointTests.test_previous_checkpoint_is_ignored_and_preserved`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_previous_checkpoint_is_ignored_and_preserved`.

**Código:** [test_copy_no_checkpoint.py, linha 60](../../tests/test_copy_no_checkpoint.py#L60).

**Objetivo:** Preservar banco anterior sem reutilizar seus resultados.

**Condições de entrada:** Cópia protegida concluída nos dois destinos.

**Como é feito:** Guardar bytes e mtime dos bancos; copiar sem proteção; comparar bancos; executar retomada protegida.

**Condições de saída e aprovação:** Bancos intactos; cópia sem proteção substitui arquivos e a retomada posterior não reutiliza registros desatualizados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_previous_checkpoint_is_ignored_and_preserved -v
```

<a id="copywithoutcheckpointtests-test_resume_disabled_is_rejected_without_creating_files"></a>

## `CopyWithoutCheckpointTests.test_resume_disabled_is_rejected_without_creating_files`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_resume_disabled_is_rejected_without_creating_files`.

**Código:** [test_copy_no_checkpoint.py, linha 68](../../tests/test_copy_no_checkpoint.py#L68).

**Objetivo:** Recusar retomada sem proteção.

**Condições de entrada:** Origem válida, destinos ainda ausentes.

**Como é feito:** Executar CLI com --resume e --disable-abrupt-recovery.

**Condições de saída e aprovação:** Retorno 2 orientando --restart, sem criar destino ou SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_resume_disabled_is_rejected_without_creating_files -v
```

<a id="copywithoutcheckpointtests-test_lock_is_enforced_in_both_modes"></a>

## `CopyWithoutCheckpointTests.test_lock_is_enforced_in_both_modes`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_lock_is_enforced_in_both_modes`.

**Código:** [test_copy_no_checkpoint.py, linha 73](../../tests/test_copy_no_checkpoint.py#L73).

**Objetivo:** Manter a trava por destino nos dois modos.

**Condições de entrada:** CopyCheckpoint sem persistência mantém a trava do primeiro destino.

**Como é feito:** Executar CLI protegida e sem proteção com trava ocupada.

**Condições de saída e aprovação:** Ambas retornam 2 e indicam execução ativa; nenhum SQLite criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_lock_is_enforced_in_both_modes -v
```

<a id="copywithoutcheckpointtests-test_corrupt_transfer_preserves_old_file_and_cleans_own_temporary"></a>

## `CopyWithoutCheckpointTests.test_corrupt_transfer_preserves_old_file_and_cleans_own_temporary`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_corrupt_transfer_preserves_old_file_and_cleans_own_temporary`.

**Código:** [test_copy_no_checkpoint.py, linha 79](../../tests/test_copy_no_checkpoint.py#L79).

**Objetivo:** Impedir publicação de uma cópia corrompida.

**Condições de entrada:** Arquivo anterior no destino e CopyCheckpoint desabilitado.

**Como é feito:** Injetar escrita de bytes incorretos em copyfileobj e tentar copiar arquivo real.

**Condições de saída e aprovação:** Falha de integridade, arquivo anterior intacto, temporário próprio removido e nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_corrupt_transfer_preserves_old_file_and_cleans_own_temporary -v
```

<a id="copywithoutcheckpointtests-test_abrupt_exit_leaves_untracked_temporary_and_restart_copies_all"></a>

## `CopyWithoutCheckpointTests.test_abrupt_exit_leaves_untracked_temporary_and_restart_copies_all`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_abrupt_exit_leaves_untracked_temporary_and_restart_copies_all`.

**Código:** [test_copy_no_checkpoint.py, linha 91](../../tests/test_copy_no_checkpoint.py#L91).

**Objetivo:** Reiniciar sem diário após interrupção real.

**Condições de entrada:** Origem com a/b e b anterior no destino.

**Como é feito:** Encerrar subprocesso com os._exit(89) durante transferência de b; executar --restart sem proteção.

**Condições de saída e aprovação:** Arquivo b anterior sobrevive à queda; nenhum SQLite; reinício copia b corretamente e preserva temporário não registrado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_abrupt_exit_leaves_untracked_temporary_and_restart_copies_all -v
```

<a id="copywithoutcheckpointtests-test_worker_pause_same_process_and_restart_after_stop"></a>

## `CopyWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop`.

**Código:** [test_copy_no_checkpoint.py, linha 119](../../tests/test_copy_no_checkpoint.py#L119).

**Objetivo:** Verificar controles do Worker sem recuperação persistente.

**Condições de entrada:** Fila temporária e wrapper bloqueado na leitura de b.txt.

**Como é feito:** Pausar/retomar processo real; parar; solicitar retomada inativa; liberar barreira e reiniciar.

**Condições de saída e aprovação:** Pausa mantém processo; retomada inativa exige Reiniciar; cópia conclui recalculando a.txt e sem SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop -v
```

<a id="copywithoutcheckpointtests-test_real_screen_option_reaches_cli_and_defaults_to_protected"></a>

## `CopyWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected`

**Identificador:** `test_copy_no_checkpoint.CopyWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected`.

**Código:** [test_copy_no_checkpoint.py, linha 174](../../tests/test_copy_no_checkpoint.py#L174).

**Objetivo:** Propagar opção da interface para o script.

**Condições de entrada:** Tela Tk oculta, fonte/destino temporários, enfileiramento simulado.

**Como é feito:** Montar painel, verificar checkbox inicial, marcar e executar; inspecionar payload e builder REPLICATE.

**Condições de saída e aprovação:** Checkbox inicia desmarcado; payload contém flag verdadeira e resume falso; argumentos incluem --disable-abrupt-recovery.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_no_checkpoint.py -k CopyWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected -v
```
