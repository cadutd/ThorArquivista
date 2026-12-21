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
- [BackupGracefulModeTests.test_global_stop_waits_and_can_resume_without_recopies](#backupgracefulmodetests-test_global_stop_waits_and_can_resume_without_recopies)
- [BackupGracefulModeTests.test_global_resume_requested_before_pause_confirmation_is_not_lost](#backupgracefulmodetests-test_global_resume_requested_before_pause_confirmation_is_not_lost)
- [BackupGracefulModeTests.test_restart_waits_for_safe_boundary_and_starts_new_execution](#backupgracefulmodetests-test_restart_waits_for_safe_boundary_and_starts_new_execution)
- [BackupGracefulModeTests.test_stop_already_paused_job_preserves_safe_checkpoint](#backupgracefulmodetests-test_stop_already_paused_job_preserves_safe_checkpoint)
- [BackupGracefulModeTests.test_cancel_is_cooperative_and_resumable](#backupgracefulmodetests-test_cancel_is_cooperative_and_resumable)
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

<a id="backupgracefulmodetests-test_global_stop_waits_and_can_resume_without_recopies"></a>

## `BackupGracefulModeTests.test_global_stop_waits_and_can_resume_without_recopies`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_global_stop_waits_and_can_resume_without_recopies`.

**Código:** [test_backup_graceful_mode.py, linha 117](../../tests/test_backup_graceful_mode.py#L117).

**Objetivo:** Parar o Worker de forma cooperativa neste modo.

**Condições de entrada:** Backup real bloqueado no segundo arquivo.

**Como é feito:** Solicitar stop global; comprovar que execução continua até liberar barreira; aguardar Worker terminar e retomar job.

**Condições de saída e aprovação:** Status STOPPED e safe_checkpoint=true após confirmação; retomada conclui sem recópias.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_global_stop_waits_and_can_resume_without_recopies -v
```

<a id="backupgracefulmodetests-test_global_resume_requested_before_pause_confirmation_is_not_lost"></a>

## `BackupGracefulModeTests.test_global_resume_requested_before_pause_confirmation_is_not_lost`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_global_resume_requested_before_pause_confirmation_is_not_lost`.

**Código:** [test_backup_graceful_mode.py, linha 131](../../tests/test_backup_graceful_mode.py#L131).

**Objetivo:** Preservar uma solicitação de retomada recebida durante pausa pendente.

**Condições de entrada:** Backup real aguardando terminar o arquivo atual.

**Como é feito:** Solicitar pause e imediatamente resume global; liberar a cópia e aguardar conclusão.

**Condições de saída e aprovação:** Checkpoint de pausa é confirmado e reenfileiramento automático conclui o mesmo job sem repetir cópias.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_global_resume_requested_before_pause_confirmation_is_not_lost -v
```

<a id="backupgracefulmodetests-test_restart_waits_for_safe_boundary_and_starts_new_execution"></a>

## `BackupGracefulModeTests.test_restart_waits_for_safe_boundary_and_starts_new_execution`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_restart_waits_for_safe_boundary_and_starts_new_execution`.

**Código:** [test_backup_graceful_mode.py, linha 140](../../tests/test_backup_graceful_mode.py#L140).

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

**Código:** [test_backup_graceful_mode.py, linha 152](../../tests/test_backup_graceful_mode.py#L152).

**Objetivo:** Converter pausa já confirmada em parada sem perder a retomada.

**Condições de entrada:** Job real pausado e subprocesso já encerrado em ponto seguro.

**Como é feito:** Parar o job selecionado, inspecionar estado e solicitar resume.

**Condições de saída e aprovação:** STOPPED e checkpoint seguro preservado; retomada conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_stop_already_paused_job_preserves_safe_checkpoint -v
```

<a id="backupgracefulmodetests-test_cancel_is_cooperative_and_resumable"></a>

## `BackupGracefulModeTests.test_cancel_is_cooperative_and_resumable`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_cancel_is_cooperative_and_resumable`.

**Código:** [test_backup_graceful_mode.py, linha 164](../../tests/test_backup_graceful_mode.py#L164).

**Objetivo:** Cancelar sem encerrar à força uma cópia em andamento.

**Condições de entrada:** Backup real bloqueado no arquivo atual.

**Como é feito:** Solicitar cancel, conferir status ainda running; liberar cópia, aguardar canceled e retomar.

**Condições de saída e aprovação:** Checkpoint seguro após cancelamento confirmado; retomada conclui com sucesso.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_cancel_is_cooperative_and_resumable -v
```

<a id="backupgracefulmodetests-test_abrupt_exit_is_not_presented_as_safe_checkpoint"></a>

## `BackupGracefulModeTests.test_abrupt_exit_is_not_presented_as_safe_checkpoint`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_abrupt_exit_is_not_presented_as_safe_checkpoint`.

**Código:** [test_backup_graceful_mode.py, linha 174](../../tests/test_backup_graceful_mode.py#L174).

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

**Código:** [test_backup_graceful_mode.py, linha 196](../../tests/test_backup_graceful_mode.py#L196).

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

**Código:** [test_backup_graceful_mode.py, linha 205](../../tests/test_backup_graceful_mode.py#L205).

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

**Código:** [test_backup_graceful_mode.py, linha 242](../../tests/test_backup_graceful_mode.py#L242).

**Objetivo:** Desabilitar a proteção pela execução mesmo sem opção no plano.

**Condições de entrada:** Plano sem disable_abrupt_recovery; Worker e cópia bloqueada reais.

**Como é feito:** Enfileirar com override true, conferir snapshot, parar com segurança, retomar e comparar plano original.

**Condições de saída e aprovação:** Sem JSONs por operação; retomada sem recópias; plano original byte a byte intacto.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_execution_override_disables_recovery_without_plan_option -v
```

<a id="backupgracefulmodetests-test_execution_override_can_restore_protection_without_editing_plan"></a>

## `BackupGracefulModeTests.test_execution_override_can_restore_protection_without_editing_plan`

**Identificador:** `test_backup_graceful_mode.BackupGracefulModeTests.test_execution_override_can_restore_protection_without_editing_plan`.

**Código:** [test_backup_graceful_mode.py, linha 260](../../tests/test_backup_graceful_mode.py#L260).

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

**Código:** [test_backup_graceful_mode.py, linha 277](../../tests/test_backup_graceful_mode.py#L277).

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

**Código:** [test_backup_graceful_mode.py, linha 328](../../tests/test_backup_graceful_mode.py#L328).

**Objetivo:** Aguardar o checkpoint antes de destruir a janela principal.

**Condições de entrada:** Worker simulado ativo com controle cooperativo pendente.

**Como é feito:** Executar MainApp.destroy e observar reagendamento e solicitação de stop.

**Condições de saída e aprovação:** Stop solicitado uma vez; fechamento reagendado por after(200), sem abandonar a espera pelo checkpoint.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_graceful_mode.py -k BackupGracefulModeTests.test_main_window_waits_for_safe_shutdown -v
```
