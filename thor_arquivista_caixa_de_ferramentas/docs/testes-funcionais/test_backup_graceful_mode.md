# Backup: checkpoint apenas em parada segura

[Voltar ao catálogo](README.md)

Total: **14 testes**.

## Preparação e método comuns

Planos, origens, destino e JobStore isolados em TemporaryDirectory. Worker e subprocessos reais; wrapper bloqueia cópia de b.txt para provar que os controles aguardam o ponto seguro. Um subprocesso encerra abruptamente sem cleanup. Editor e tela operacional usam Tk real com diálogos simulados e limpeza do estilo; fechamento da janela usa Worker simulado para verificar reagendamento.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -v
```

## Casos documentados

- [BackupGracefulModeTests.test_disabled_mode_creates_no_operations_or_periodic_sqlite](#backupgracefulmodetests-test_disabled_mode_creates_no_operations_or_periodic_sqlite)
- [BackupGracefulModeTests.test_pause_waits_for_current_file_and_selected_resume_uses_checkpoint](#backupgracefulmodetests-test_pause_waits_for_current_file_and_selected_resume_uses_checkpoint)
- [BackupGracefulModeTests.test_global_stop_waits_and_can_restart_without_recopies](#backupgracefulmodetests-test_global_stop_waits_and_can_restart_without_recopies)
- [BackupGracefulModeTests.test_global_resume_waits_for_confirmed_paused_status](#backupgracefulmodetests-test_global_resume_waits_for_confirmed_paused_status)
- [BackupGracefulModeTests.test_restart_waits_for_safe_boundary_and_starts_new_execution](#backupgracefulmodetests-test_restart_waits_for_safe_boundary_and_starts_new_execution)
- [BackupGracefulModeTests.test_stop_already_paused_job_preserves_safe_checkpoint](#backupgracefulmodetests-test_stop_already_paused_job_preserves_safe_checkpoint)
- [BackupGracefulModeTests.test_cancel_is_cooperative_and_restartable](#backupgracefulmodetests-test_cancel_is_cooperative_and_restartable)
- [BackupGracefulModeTests.test_abrupt_exit_is_not_presented_as_safe_checkpoint](#backupgracefulmodetests-test_abrupt_exit_is_not_presented_as_safe_checkpoint)
- [BackupGracefulModeTests.test_parameter_is_boolean_and_old_plans_keep_protection](#backupgracefulmodetests-test_parameter_is_boolean_and_old_plans_keep_protection)
- [BackupGracefulModeTests.test_editor_checkbox_saves_loads_and_defaults_to_protection](#backupgracefulmodetests-test_editor_checkbox_saves_loads_and_defaults_to_protection)
- [BackupGracefulModeTests.test_execution_override_disables_recovery_without_plan_option](#backupgracefulmodetests-test_execution_override_disables_recovery_without_plan_option)
- [BackupGracefulModeTests.test_execution_override_can_restore_protection_without_editing_plan](#backupgracefulmodetests-test_execution_override_can_restore_protection_without_editing_plan)
- [BackupGracefulModeTests.test_execution_screen_checkbox_overrides_missing_or_existing_plan_option](#backupgracefulmodetests-test_execution_screen_checkbox_overrides_missing_or_existing_plan_option)
- [BackupGracefulModeTests.test_main_window_waits_for_safe_shutdown](#backupgracefulmodetests-test_main_window_waits_for_safe_shutdown)

<a id="backupgracefulmodetests-test_disabled_mode_creates_no_operations_or_periodic_sqlite"></a>

## `BackupGracefulModeTests.test_disabled_mode_creates_no_operations_or_periodic_sqlite`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_disabled_mode_creates_no_operations_or_periodic_sqlite`.

**Código:** [test_backup_graceful_mode.py, linha 94](../../tests/test_backup_graceful_mode.py#L94).

**Objetivo:** Executar backup sem arquivos JSON por operação nem SQLite periódico.

**Condições de entrada:** Plano temporário com disable_abrupt_recovery=true e dois arquivos.

**Como é feito:** Executar BackupRunner real e inspecionar pasta de operações, SQLite e estado final.

**Condições de saída e aprovação:** Sucesso, nenhuma operação JSON/SQLite novo, resumo com duas cópias e estado final não marcado como checkpoint de retomada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_disabled_mode_creates_no_operations_or_periodic_sqlite -v
```

<a id="backupgracefulmodetests-test_pause_waits_for_current_file_and_selected_resume_uses_checkpoint"></a>

## `BackupGracefulModeTests.test_pause_waits_for_current_file_and_selected_resume_uses_checkpoint`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_pause_waits_for_current_file_and_selected_resume_uses_checkpoint`.

**Código:** [test_backup_graceful_mode.py, linha 101](../../tests/test_backup_graceful_mode.py#L101).

**Objetivo:** Confirmar pausa somente após concluir o arquivo e permitir retomada pelo job.

**Condições de entrada:** Worker real; wrapper bloqueia a cópia de b.txt após escrever o temporário.

**Como é feito:** Solicitar pausa com cópia bloqueada; conferir subprocesso vivo, job running e ausência de checkpoint seguro; liberar arquivo, aguardar paused e retomar.

**Condições de saída e aprovação:** Checkpoint confirmado com mesmo run_id; conclusão sem recópias e sem JSON por operação.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_pause_waits_for_current_file_and_selected_resume_uses_checkpoint -v
```

<a id="backupgracefulmodetests-test_global_stop_waits_and_can_restart_without_recopies"></a>

## `BackupGracefulModeTests.test_global_stop_waits_and_can_restart_without_recopies`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_global_stop_waits_and_can_restart_without_recopies`.

**Código:** [test_backup_graceful_mode.py, linha 117](../../tests/test_backup_graceful_mode.py#L117).

**Objetivo:** Reexecutar backup cooperativo com reinício individual seguido de reinício global.

**Condições de entrada:** Backup real bloqueado no segundo arquivo.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Solicitar stop global; comprovar que execução continua até liberar barreira; aguardar Worker terminar e reiniciar job.

**Condições de saída e aprovação:** Retomar é recusado após parada; o reinício individual e o global recalculam a.txt, que é tentado três vezes ao todo; operação final conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_global_stop_waits_and_can_restart_without_recopies -v
```

<a id="backupgracefulmodetests-test_global_resume_waits_for_confirmed_paused_status"></a>

## `BackupGracefulModeTests.test_global_resume_waits_for_confirmed_paused_status`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_global_resume_waits_for_confirmed_paused_status`.

**Código:** [test_backup_graceful_mode.py, linha 134](../../tests/test_backup_graceful_mode.py#L134).

**Objetivo:** Exigir confirmação da pausa segura antes de Retomar.

**Condições de entrada:** Backup real aguardando terminar o arquivo atual.

**Como é feito:** Solicitar pausa com cópia bloqueada; chamar resume e exigir ValueError. Liberar arquivo, aguardar status paused e fim do subprocesso; chamar resume novamente.

**Condições de saída e aprovação:** Retomar é recusado durante preparação; após confirmar pausa, job conclui e não recopia os dois arquivos publicados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_global_resume_waits_for_confirmed_paused_status -v
```

<a id="backupgracefulmodetests-test_restart_waits_for_safe_boundary_and_starts_new_execution"></a>

## `BackupGracefulModeTests.test_restart_waits_for_safe_boundary_and_starts_new_execution`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_restart_waits_for_safe_boundary_and_starts_new_execution`.

**Código:** [test_backup_graceful_mode.py, linha 145](../../tests/test_backup_graceful_mode.py#L145).

**Objetivo:** Reiniciar somente depois de obter um ponto seguro.

**Condições de entrada:** Backup real bloqueado na segunda cópia.

**Como é feito:** Solicitar stop e, enquanto a parada está pendente, restart global; conferir job ainda running; liberar arquivo e aguardar done.

**Condições de saída e aprovação:** Novo run_id, arquivos anteriores reconhecidos pelo manifesto e nenhum JSON por operação.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_restart_waits_for_safe_boundary_and_starts_new_execution -v
```

<a id="backupgracefulmodetests-test_stop_already_paused_job_preserves_safe_checkpoint"></a>

## `BackupGracefulModeTests.test_stop_already_paused_job_preserves_safe_checkpoint`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_stop_already_paused_job_preserves_safe_checkpoint`.

**Código:** [test_backup_graceful_mode.py, linha 157](../../tests/test_backup_graceful_mode.py#L157).

**Objetivo:** Separar parada/cancelamento de pausa no backup cooperativo.

**Condições de entrada:** Job real pausado e subprocesso já encerrado em ponto seguro.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Parar o job selecionado, inspecionar estado e solicitar restart.

**Condições de saída e aprovação:** Checkpoint seguro permanece válido, mas Retomar é recusado em stopped/canceled; Reiniciar conclui uma nova operação incremental. As cópias concluídas continuam sendo aproveitadas pela lógica incremental.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_stop_already_paused_job_preserves_safe_checkpoint -v
```

<a id="backupgracefulmodetests-test_cancel_is_cooperative_and_restartable"></a>

## `BackupGracefulModeTests.test_cancel_is_cooperative_and_restartable`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_cancel_is_cooperative_and_restartable`.

**Código:** [test_backup_graceful_mode.py, linha 172](../../tests/test_backup_graceful_mode.py#L172).

**Objetivo:** Separar parada/cancelamento de pausa no backup cooperativo.

**Condições de entrada:** Backup real bloqueado no arquivo atual.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Solicitar cancel, conferir status ainda running; liberar cópia, aguardar canceled e reiniciar.

**Condições de saída e aprovação:** Checkpoint seguro permanece válido, mas Retomar é recusado em stopped/canceled; Reiniciar conclui uma nova operação incremental. As cópias concluídas continuam sendo aproveitadas pela lógica incremental.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_cancel_is_cooperative_and_restartable -v
```

<a id="backupgracefulmodetests-test_abrupt_exit_is_not_presented_as_safe_checkpoint"></a>

## `BackupGracefulModeTests.test_abrupt_exit_is_not_presented_as_safe_checkpoint`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_abrupt_exit_is_not_presented_as_safe_checkpoint`.

**Código:** [test_backup_graceful_mode.py, linha 185](../../tests/test_backup_graceful_mode.py#L185).

**Objetivo:** Recusar retomada segura após queda no modo desprotegido.

**Condições de entrada:** Subprocesso real encerra com os._exit(89) após publicar um arquivo sem diário.

**Como é feito:** Inspecionar safe_checkpoint=false e tentar resume; comparar estado anterior/posterior.

**Condições de saída e aprovação:** Retomada retorna 2 e não modifica o estado; nenhum JSON por operação ou SQLite periódico criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_abrupt_exit_is_not_presented_as_safe_checkpoint -v
```

<a id="backupgracefulmodetests-test_parameter_is_boolean_and_old_plans_keep_protection"></a>

## `BackupGracefulModeTests.test_parameter_is_boolean_and_old_plans_keep_protection`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_parameter_is_boolean_and_old_plans_keep_protection`.

**Código:** [test_backup_graceful_mode.py, linha 207](../../tests/test_backup_graceful_mode.py#L207).

**Objetivo:** Exigir booleano explícito e preservar proteção em planos antigos.

**Condições de entrada:** Plano sem opção e plano com valor textual false.

**Como é feito:** Consultar graceful_only no plano sem opção e tentar freeze_plan com tipo inválido.

**Condições de saída e aprovação:** Plano antigo mantém proteção; string é recusada com mensagem de booleano.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_parameter_is_boolean_and_old_plans_keep_protection -v
```

<a id="backupgracefulmodetests-test_editor_checkbox_saves_loads_and_defaults_to_protection"></a>

## `BackupGracefulModeTests.test_editor_checkbox_saves_loads_and_defaults_to_protection`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_editor_checkbox_saves_loads_and_defaults_to_protection`.

**Código:** [test_backup_graceful_mode.py, linha 216](../../tests/test_backup_graceful_mode.py#L216).

**Objetivo:** Persistir a nova opção pelo editor Tk real.

**Condições de entrada:** Janela oculta real, plano temporário com opção habilitada e diálogos simulados.

**Como é feito:** Conferir padrão desmarcado; abrir plano, salvar e conferir JSON; criar plano Novo.

**Condições de saída e aprovação:** Opção true carregada e salva; Novo volta a proteção padrão; nenhuma mensagem de erro.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_editor_checkbox_saves_loads_and_defaults_to_protection -v
```

<a id="backupgracefulmodetests-test_execution_override_disables_recovery_without_plan_option"></a>

## `BackupGracefulModeTests.test_execution_override_disables_recovery_without_plan_option`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_execution_override_disables_recovery_without_plan_option`.

**Código:** [test_backup_graceful_mode.py, linha 253](../../tests/test_backup_graceful_mode.py#L253).

**Objetivo:** Desabilitar a proteção pela execução mesmo sem opção no plano.

**Condições de entrada:** Plano sem disable_abrupt_recovery; Worker e cópia bloqueada reais.

**Como é feito:** Enfileirar com override sem campo no plano; parar cooperativamente, confirmar checkpoint e tentar Retomar, que deve falhar. Reiniciar e aguardar conclusão.

**Condições de saída e aprovação:** Override fica no snapshot e plano original não muda; checkpoint seguro sem SQLite/diário. Retomar é recusado após parada; reinício incremental conclui sem novas cópias dos dois arquivos já publicados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_execution_override_disables_recovery_without_plan_option -v
```

<a id="backupgracefulmodetests-test_execution_override_can_restore_protection_without_editing_plan"></a>

## `BackupGracefulModeTests.test_execution_override_can_restore_protection_without_editing_plan`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_execution_override_can_restore_protection_without_editing_plan`.

**Código:** [test_backup_graceful_mode.py, linha 273](../../tests/test_backup_graceful_mode.py#L273).

**Objetivo:** Reativar a proteção pela execução mesmo quando o plano a desabilita.

**Condições de entrada:** Plano com disable_abrupt_recovery=true e origens temporárias.

**Como é feito:** Enfileirar com override false; conferir fingerprint do snapshot; executar Backend real com esse snapshot.

**Condições de saída e aprovação:** Diário de operações criado e backup concluído; plano original preservado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_execution_override_can_restore_protection_without_editing_plan -v
```

<a id="backupgracefulmodetests-test_execution_screen_checkbox_overrides_missing_or_existing_plan_option"></a>

## `BackupGracefulModeTests.test_execution_screen_checkbox_overrides_missing_or_existing_plan_option`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_execution_screen_checkbox_overrides_missing_or_existing_plan_option`.

**Código:** [test_backup_graceful_mode.py, linha 290](../../tests/test_backup_graceful_mode.py#L290).

**Objetivo:** Expor a opção independente do plano na tela operacional real.

**Condições de entrada:** Tk real, plano inicialmente sem campo e callback de enfileiramento simulado.

**Como é feito:** Marcar checkbox e Executar; conferir snapshot true; abrir plano com flag true, desmarcar e Executar novamente.

**Condições de saída e aprovação:** Checkbox disponível; escolhas true/false prevalecem no snapshot; JSON original não é alterado; nenhum erro de interface.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_execution_screen_checkbox_overrides_missing_or_existing_plan_option -v
```

<a id="backupgracefulmodetests-test_main_window_waits_for_safe_shutdown"></a>

## `BackupGracefulModeTests.test_main_window_waits_for_safe_shutdown`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_main_window_waits_for_safe_shutdown`.

**Código:** [test_backup_graceful_mode.py, linha 341](../../tests/test_backup_graceful_mode.py#L341).

**Objetivo:** Aguardar o checkpoint antes de destruir a janela principal.

**Condições de entrada:** Worker simulado ativo com controle cooperativo pendente.

**Como é feito:** Executar MainApp.destroy e observar reagendamento e solicitação de stop.

**Condições de saída e aprovação:** Fechamento chama stop(preserve_paused=True), marca espera segura e agenda nova tentativa em 200 ms, preservando eventual pausa em andamento.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_main_window_waits_for_safe_shutdown -v
```
