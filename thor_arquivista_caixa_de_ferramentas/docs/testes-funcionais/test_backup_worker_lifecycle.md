# Backup: recuperação e ciclo de vida

[Voltar ao catálogo](README.md)

Total: **19 testes**.

## Preparação e método comuns

BackupRecoveryTests usa plano JSON e arquivos temporários reais; injeta falhas nas funções de cópia/transação. BackupWorkerLifecycleTests usa JobStore/Worker reais e wrappers temporários dos scripts de produção, com barreira gate/release ao copiar ou verificar b.txt. A verificação inclui subprocesso filho real. Os testes actual_screen montam Tk real e simulam diálogos.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -v
```

## Casos documentados

- [BackupRecoveryTests.test_interruption_at_each_transaction_phase_recovers_without_partial_versions](#backuprecoverytests-test_interruption_at_each_transaction_phase_recovers_without_partial_versions)
- [BackupRecoveryTests.test_wrong_copy_preserves_live_file_and_does_not_version_partial](#backuprecoverytests-test_wrong_copy_preserves_live_file_and_does_not_version_partial)
- [BackupRecoveryTests.test_unchanged_source_repairs_corrupt_or_missing_destination](#backuprecoverytests-test_unchanged_source_repairs_corrupt_or_missing_destination)
- [BackupWorkerLifecycleTests.test_pause_resume_same_process_and_stop_resume_same_execution](#backupworkerlifecycletests-test_pause_resume_same_process_and_stop_resume_same_execution)
- [BackupWorkerLifecycleTests.test_cancel_resume_and_restart_keep_job_id](#backupworkerlifecycletests-test_cancel_resume_and_restart_keep_job_id)
- [BackupWorkerLifecycleTests.test_plan_snapshot_survives_edit_and_duplicate_destination_is_refused](#backupworkerlifecycletests-test_plan_snapshot_survives_edit_and_duplicate_destination_is_refused)
- [BackupWorkerLifecycleTests.test_repository_lock_blocks_backup_and_verification_without_state_change](#backupworkerlifecycletests-test_repository_lock_blocks_backup_and_verification_without_state_change)
- [BackupWorkerLifecycleTests.test_cooperative_pause_is_not_completed_and_scoped_stop_is_cleared_on_resume](#backupworkerlifecycletests-test_cooperative_pause_is_not_completed_and_scoped_stop_is_cleared_on_resume)
- [BackupWorkerLifecycleTests.test_pending_stopped_before_start_can_resume](#backupworkerlifecycletests-test_pending_stopped_before_start_can_resume)
- [BackupWorkerLifecycleTests.test_pending_stopped_with_previous_completed_backup_can_start](#backupworkerlifecycletests-test_pending_stopped_with_previous_completed_backup_can_start)
- [BackupWorkerLifecycleTests.test_global_restart_starts_new_backup_execution](#backupworkerlifecycletests-test_global_restart_starts_new_backup_execution)
- [BackupWorkerLifecycleTests.test_verify_pause_stop_resume_preserves_report_and_child_hash_checkpoint](#backupworkerlifecycletests-test_verify_pause_stop_resume_preserves_report_and_child_hash_checkpoint)
- [BackupWorkerLifecycleTests.test_verify_restart_changes_execution_and_rechecks_files](#backupworkerlifecycletests-test_verify_restart_changes_execution_and_rechecks_files)
- [BackupWorkerLifecycleTests.test_verify_divergence_completes_with_warning](#backupworkerlifecycletests-test_verify_divergence_completes_with_warning)
- [BackupWorkerLifecycleTests.test_failed_backup_can_resume_and_repair_changed_source](#backupworkerlifecycletests-test_failed_backup_can_resume_and_repair_changed_source)
- [BackupWorkerLifecycleTests.test_verify_invalid_origin_is_operational_error_and_can_resume](#backupworkerlifecycletests-test_verify_invalid_origin_is_operational_error_and_can_resume)
- [BackupWorkerLifecycleTests.test_tampered_materialized_plan_is_rejected](#backupworkerlifecycletests-test_tampered_materialized_plan_is_rejected)
- [BackupWorkerLifecycleTests.test_actual_backup_screen_enqueues_and_worker_buttons_control](#backupworkerlifecycletests-test_actual_backup_screen_enqueues_and_worker_buttons_control)
- [BackupWorkerLifecycleTests.test_actual_verify_screen_enqueues_and_worker_buttons_control](#backupworkerlifecycletests-test_actual_verify_screen_enqueues_and_worker_buttons_control)

<a id="backuprecoverytests-test_interruption_at_each_transaction_phase_recovers_without_partial_versions"></a>

## `BackupRecoveryTests.test_interruption_at_each_transaction_phase_recovers_without_partial_versions`

**Identificador:** `test_backup_worker_lifecycle.BackupRecoveryTests.test_interruption_at_each_transaction_phase_recovers_without_partial_versions`.

**Código:** [test_backup_worker_lifecycle.py, linha 49](../../tests/test_backup_worker_lifecycle.py#L49).

**Objetivo:** Recuperar backup interrompido em cada fase da transação.

**Condições de entrada:** Plano temporário com origem docs/a.txt=old e destino isolado.

**Como é feito:** Para prepared/copied/verified/versioned/published/committed, executar backup inicial, mudar origem para new e injetar OSError após marcar a fase; retirar falha e retomar.

**Condições de saída e aprovação:** Inicial retorna 0; falha retorna 2 sem conteúdo parcial no arquivo ativo (old ou new); resume retorna 0, destino e hash correspondem a new e não há *.partial nas versões.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupRecoveryTests.test_interruption_at_each_transaction_phase_recovers_without_partial_versions -v
```

<a id="backuprecoverytests-test_wrong_copy_preserves_live_file_and_does_not_version_partial"></a>

## `BackupRecoveryTests.test_wrong_copy_preserves_live_file_and_does_not_version_partial`

**Identificador:** `test_backup_worker_lifecycle.BackupRecoveryTests.test_wrong_copy_preserves_live_file_and_does_not_version_partial`.

**Código:** [test_backup_worker_lifecycle.py, linha 71](../../tests/test_backup_worker_lifecycle.py#L71).

**Objetivo:** Evitar publicação e versionamento de bytes parciais.

**Condições de entrada:** Backup inicial de a.txt=old; origem alterada para new.

**Como é feito:** Simular copy_file que grava partial; executar backup; retomar sem simulação e consultar versões.

**Condições de saída e aprovação:** Falha retorna 2 e ativo continua old; resume retorna 0; única versão encontrada contém old, não partial.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupRecoveryTests.test_wrong_copy_preserves_live_file_and_does_not_version_partial -v
```

<a id="backuprecoverytests-test_unchanged_source_repairs_corrupt_or_missing_destination"></a>

## `BackupRecoveryTests.test_unchanged_source_repairs_corrupt_or_missing_destination`

**Identificador:** `test_backup_worker_lifecycle.BackupRecoveryTests.test_unchanged_source_repairs_corrupt_or_missing_destination`.

**Código:** [test_backup_worker_lifecycle.py, linha 84](../../tests/test_backup_worker_lifecycle.py#L84).

**Objetivo:** Reparar destino corrompido ou ausente mesmo com origem inalterada.

**Condições de entrada:** Backup inicial de a.txt=old concluído.

**Como é feito:** Corromper cópia, executar backup; conferir quarentena; excluir destino e executar novamente.

**Condições de saída e aprovação:** Ambas as novas execuções retornam 0 e restauram old; bytes corrupt são preservados na quarentena.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupRecoveryTests.test_unchanged_source_repairs_corrupt_or_missing_destination -v
```

<a id="backupworkerlifecycletests-test_pause_resume_same_process_and_stop_resume_same_execution"></a>

## `BackupWorkerLifecycleTests.test_pause_resume_same_process_and_stop_resume_same_execution`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_pause_resume_same_process_and_stop_resume_same_execution`.

**Código:** [test_backup_worker_lifecycle.py, linha 167](../../tests/test_backup_worker_lifecycle.py#L167).

**Objetivo:** Manter processo na pausa e execução na retomada após stop.

**Condições de entrada:** Worker com plano temporário, a copiado e b bloqueado; run_id capturado.

**Como é feito:** Pausar, retomar conferindo mesmo objeto de processo; parar, retomar e liberar barreira.

**Condições de saída e aprovação:** Estados persistidos PAUSED/paused, RUNNING e STOPPED; final COMPLETED, mesmo run_id, uma cópia de a e linhas docs/a e docs/b no estado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_pause_resume_same_process_and_stop_resume_same_execution -v
```

<a id="backupworkerlifecycletests-test_cancel_resume_and_restart_keep_job_id"></a>

## `BackupWorkerLifecycleTests.test_cancel_resume_and_restart_keep_job_id`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_cancel_resume_and_restart_keep_job_id`.

**Código:** [test_backup_worker_lifecycle.py, linha 186](../../tests/test_backup_worker_lifecycle.py#L186).

**Objetivo:** Cancelar, retomar e reiniciar mantendo identidade do job.

**Condições de entrada:** Backup ativo e run_id inicial capturado.

**Como é feito:** Cancelar, conferir checkpoint, retomar até RUNNING, pedir restart e concluir.

**Condições de saída e aprovação:** Estado CANCELED na etapa intermediária; run_id final diferente e apenas um job na fila, preservando a identidade do registro.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_cancel_resume_and_restart_keep_job_id -v
```

<a id="backupworkerlifecycletests-test_plan_snapshot_survives_edit_and_duplicate_destination_is_refused"></a>

## `BackupWorkerLifecycleTests.test_plan_snapshot_survives_edit_and_duplicate_destination_is_refused`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_plan_snapshot_survives_edit_and_duplicate_destination_is_refused`.

**Código:** [test_backup_worker_lifecycle.py, linha 198](../../tests/test_backup_worker_lifecycle.py#L198).

**Objetivo:** Executar snapshot do plano e bloquear destino duplicado.

**Condições de entrada:** Plano JSON válido enfileirado antes de o Worker iniciar.

**Como é feito:** Tentar novo enqueue do mesmo plano, excluir arquivo original, iniciar Worker e concluir.

**Condições de saída e aprovação:** Segundo enqueue lança ValueError; backup usa snapshot e copia old; arquivo .worker-plans/<job>.json permanece disponível.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_plan_snapshot_survives_edit_and_duplicate_destination_is_refused -v
```

<a id="backupworkerlifecycletests-test_repository_lock_blocks_backup_and_verification_without_state_change"></a>

## `BackupWorkerLifecycleTests.test_repository_lock_blocks_backup_and_verification_without_state_change`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_repository_lock_blocks_backup_and_verification_without_state_change`.

**Código:** [test_backup_worker_lifecycle.py, linha 208](../../tests/test_backup_worker_lifecycle.py#L208).

**Objetivo:** Bloquear backup e verificação concorrentes sem alterar o estado.

**Condições de entrada:** Backup ativo bloqueado e snapshot do estado capturado.

**Como é feito:** Executar scripts reais backup_plan e backup_verify em subprocessos para o mesmo repositório.

**Condições de saída e aprovação:** Cada subprocesso retorna 2 e estado persistido segue idêntico; primeiro backup pode concluir.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_repository_lock_blocks_backup_and_verification_without_state_change -v
```

<a id="backupworkerlifecycletests-test_cooperative_pause_is_not_completed_and_scoped_stop_is_cleared_on_resume"></a>

## `BackupWorkerLifecycleTests.test_cooperative_pause_is_not_completed_and_scoped_stop_is_cleared_on_resume`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_cooperative_pause_is_not_completed_and_scoped_stop_is_cleared_on_resume`.

**Código:** [test_backup_worker_lifecycle.py, linha 217](../../tests/test_backup_worker_lifecycle.py#L217).

**Objetivo:** Tratar STOP cooperativo como pausa e limpar sinal na retomada.

**Condições de entrada:** Job ativo bloqueado e arquivo STOP-<job> criado.

**Como é feito:** Liberar barreira, aguardar paused, capturar run_id e retomar.

**Condições de saída e aprovação:** Estado PAUSED no checkpoint; retomada termina done no mesmo run_id, sem classificar a pausa como conclusão.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_cooperative_pause_is_not_completed_and_scoped_stop_is_cleared_on_resume -v
```

<a id="backupworkerlifecycletests-test_pending_stopped_before_start_can_resume"></a>

## `BackupWorkerLifecycleTests.test_pending_stopped_before_start_can_resume`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_pending_stopped_before_start_can_resume`.

**Código:** [test_backup_worker_lifecycle.py, linha 228](../../tests/test_backup_worker_lifecycle.py#L228).

**Objetivo:** Retomar backup parado antes do início.

**Condições de entrada:** Job enfileirado com Worker ainda não executando.

**Como é feito:** Solicitar stop e resume; liberar barreira de cópia.

**Condições de saída e aprovação:** Job termina done; o teste não confere explicitamente o estado intermediário.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_pending_stopped_before_start_can_resume -v
```

<a id="backupworkerlifecycletests-test_pending_stopped_with_previous_completed_backup_can_start"></a>

## `BackupWorkerLifecycleTests.test_pending_stopped_with_previous_completed_backup_can_start`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_pending_stopped_with_previous_completed_backup_can_start`.

**Código:** [test_backup_worker_lifecycle.py, linha 234](../../tests/test_backup_worker_lifecycle.py#L234).

**Objetivo:** Retomar novo incremental parado antes de iniciar com histórico anterior.

**Condições de entrada:** Backup prévio concluído; origem b alterada para new incremental; novo job pendente.

**Como é feito:** Parar e retomar novo job; liberar barreira e concluir.

**Condições de saída e aprovação:** Backup inicial retorna 0; novo job done e destino b contém new incremental.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_pending_stopped_with_previous_completed_backup_can_start -v
```

<a id="backupworkerlifecycletests-test_global_restart_starts_new_backup_execution"></a>

## `BackupWorkerLifecycleTests.test_global_restart_starts_new_backup_execution`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_global_restart_starts_new_backup_execution`.

**Código:** [test_backup_worker_lifecycle.py, linha 243](../../tests/test_backup_worker_lifecycle.py#L243).

**Objetivo:** Criar nova execução ao reiniciar globalmente backup pausado.

**Condições de entrada:** Job ativo; run_id capturado.

**Como é feito:** Pausar Worker, chamar restart e liberar barreira.

**Condições de saída e aprovação:** Job done e run_id final diferente do inicial.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_global_restart_starts_new_backup_execution -v
```

<a id="backupworkerlifecycletests-test_verify_pause_stop_resume_preserves_report_and_child_hash_checkpoint"></a>

## `BackupWorkerLifecycleTests.test_verify_pause_stop_resume_preserves_report_and_child_hash_checkpoint`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_verify_pause_stop_resume_preserves_report_and_child_hash_checkpoint`.

**Código:** [test_backup_worker_lifecycle.py, linha 266](../../tests/test_backup_worker_lifecycle.py#L266).

**Objetivo:** Preservar execução, diretório de relatório e checkpoint filho na retomada da verificação.

**Condições de entrada:** Backup válido; BACKUP_VERIFY bloqueado em b com hash de a salvo no checkpoint filho.

**Como é feito:** Pausar e parar verificação, conferir estados e retomar; liberar barreira.

**Condições de saída e aprovação:** PAUSED e STOPPED persistidos; final done, run_id e report_directory originais mantidos, a lido uma vez e reports não vazio.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_verify_pause_stop_resume_preserves_report_and_child_hash_checkpoint -v
```

<a id="backupworkerlifecycletests-test_verify_restart_changes_execution_and_rechecks_files"></a>

## `BackupWorkerLifecycleTests.test_verify_restart_changes_execution_and_rechecks_files`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_verify_restart_changes_execution_and_rechecks_files`.

**Código:** [test_backup_worker_lifecycle.py, linha 280](../../tests/test_backup_worker_lifecycle.py#L280).

**Objetivo:** Reiniciar verificação criando nova execução e relendo arquivos.

**Condições de entrada:** Verificação ativa bloqueada, estado inicial capturado.

**Como é feito:** Solicitar restart e liberar barreira.

**Condições de saída e aprovação:** done, run_id alterado e duas leituras de a.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_verify_restart_changes_execution_and_rechecks_files -v
```

<a id="backupworkerlifecycletests-test_verify_divergence_completes_with_warning"></a>

## `BackupWorkerLifecycleTests.test_verify_divergence_completes_with_warning`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_verify_divergence_completes_with_warning`.

**Código:** [test_backup_worker_lifecycle.py, linha 288](../../tests/test_backup_worker_lifecycle.py#L288).

**Objetivo:** Concluir verificação com divergências sem falha operacional.

**Condições de entrada:** Backup válido e verificação bloqueada antes de ler b.

**Como é feito:** Gravar corrupt no b do destino e liberar verificação.

**Condições de saída e aprovação:** Job done e checkpoint COMPLETED_WITH_DIVERGENCES.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_verify_divergence_completes_with_warning -v
```

<a id="backupworkerlifecycletests-test_failed_backup_can_resume_and_repair_changed_source"></a>

## `BackupWorkerLifecycleTests.test_failed_backup_can_resume_and_repair_changed_source`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_failed_backup_can_resume_and_repair_changed_source`.

**Código:** [test_backup_worker_lifecycle.py, linha 294](../../tests/test_backup_worker_lifecycle.py#L294).

**Objetivo:** Retomar backup com erro após origem mudar durante cópia.

**Condições de entrada:** Backup ativo bloqueado após copiar b.

**Como é feito:** Alterar origem b para changed during copy, liberar e aguardar error; retomar.

**Condições de saída e aprovação:** Checkpoint FAILED na primeira conclusão; final done no mesmo run_id e destino b atualizado com o novo conteúdo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_failed_backup_can_resume_and_repair_changed_source -v
```

<a id="backupworkerlifecycletests-test_verify_invalid_origin_is_operational_error_and_can_resume"></a>

## `BackupWorkerLifecycleTests.test_verify_invalid_origin_is_operational_error_and_can_resume`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_verify_invalid_origin_is_operational_error_and_can_resume`.

**Código:** [test_backup_worker_lifecycle.py, linha 306](../../tests/test_backup_worker_lifecycle.py#L306).

**Objetivo:** Tratar pasta de backup ausente como erro operacional recuperável.

**Condições de entrada:** Backup válido; pasta docs renomeada para saved-docs.

**Como é feito:** Enfileirar verificação, aguardar error/FAILED; restaurar docs e retomar.

**Condições de saída e aprovação:** Primeira execução FAILED; retomada conclui done com mesmo run_id.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_verify_invalid_origin_is_operational_error_and_can_resume -v
```

<a id="backupworkerlifecycletests-test_tampered_materialized_plan_is_rejected"></a>

## `BackupWorkerLifecycleTests.test_tampered_materialized_plan_is_rejected`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_tampered_materialized_plan_is_rejected`.

**Código:** [test_backup_worker_lifecycle.py, linha 319](../../tests/test_backup_worker_lifecycle.py#L319).

**Objetivo:** Rejeitar snapshot do plano adulterado.

**Condições de entrada:** Backup ativo parado e plano materializado em .worker-plans.

**Como é feito:** Sobrescrever snapshot com JSON vazio, retomar e aguardar erro.

**Condições de saída e aprovação:** Job error; checkpoint da operação continua STOPPED, sem avançar a execução do plano adulterado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_tampered_materialized_plan_is_rejected -v
```

<a id="backupworkerlifecycletests-test_actual_backup_screen_enqueues_and_worker_buttons_control"></a>

## `BackupWorkerLifecycleTests.test_actual_backup_screen_enqueues_and_worker_buttons_control`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_actual_backup_screen_enqueues_and_worker_buttons_control`.

**Código:** [test_backup_worker_lifecycle.py, linha 385](../../tests/test_backup_worker_lifecycle.py#L385).

**Objetivo:** Enfileirar backup pela tela real e controlar exclusivamente pelo Worker.

**Condições de entrada:** Tk disponível; plano temporário inserido na tela operacional.

**Como é feito:** Invocar Executar; selecionar job na grade do Worker e acionar Pausar, Retomar, Parar e Reiniciar; liberar barreira. Os controles acionados são os cinco botões globais do topo; após Parar usa Reiniciar, pois Retomar se aplica ao Worker pausado.

**Condições de saída e aprovação:** Dois campos readonly, ausência de controles de gestão no painel operacional, nenhum erro ao enfileirar e job done. SKIP se Tk falhar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_actual_backup_screen_enqueues_and_worker_buttons_control -v
```

<a id="backupworkerlifecycletests-test_actual_verify_screen_enqueues_and_worker_buttons_control"></a>

## `BackupWorkerLifecycleTests.test_actual_verify_screen_enqueues_and_worker_buttons_control`

**Identificador:** `test_backup_worker_lifecycle.BackupWorkerLifecycleTests.test_actual_verify_screen_enqueues_and_worker_buttons_control`.

**Código:** [test_backup_worker_lifecycle.py, linha 388](../../tests/test_backup_worker_lifecycle.py#L388).

**Objetivo:** Enfileirar verificação pela tela real e controlar pelo Worker.

**Condições de entrada:** Tk disponível, backup inicial válido e diálogo de abrir plano simulado.

**Como é feito:** Abrir plano por botão, invocar Verificar integridade e operar Pausar/Retomar/Parar/Reiniciar no Worker. Os controles acionados são os cinco botões globais do topo; após Parar usa Reiniciar, pois Retomar se aplica ao Worker pausado.

**Condições de saída e aprovação:** Dois campos readonly, painel operacional sem controles de gestão, nenhum erro de enfileiramento e verificação done. SKIP se Tk falhar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -k BackupWorkerLifecycleTests.test_actual_verify_screen_enqueues_and_worker_buttons_control -v
```
