# Worker: tarefas órfãs na inicialização

[Voltar ao catálogo](README.md)

Total: **8 testes**.

## Preparação e método comuns

JobStore e configuração em TemporaryDirectory. Processos reais testam identidade, encerramento e preservação de tarefas ativas; identidade divergente simula reutilização de PID. O consumo da fila é isolado em parte dos casos para conferir todos os estados sem executar tarefas; o cenário de integração usa Worker e fixture reais. Nenhum job do usuário é alterado.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -v
```

## Casos documentados

- [WorkerStartupRecoveryTests.test_startup_changes_legacy_running_to_error_and_preserves_other_states](#workerstartuprecoverytests-test_startup_changes_legacy_running_to_error_and_preserves_other_states)
- [WorkerStartupRecoveryTests.test_dead_child_becomes_error_even_if_owner_process_is_alive](#workerstartuprecoverytests-test_dead_child_becomes_error_even_if_owner_process_is_alive)
- [WorkerStartupRecoveryTests.test_alive_child_is_preserved_and_not_terminated_or_reenqueued](#workerstartuprecoverytests-test_alive_child_is_preserved_and_not_terminated_or_reenqueued)
- [WorkerStartupRecoveryTests.test_reused_pid_identity_does_not_protect_stale_job](#workerstartuprecoverytests-test_reused_pid_identity_does_not_protect_stale_job)
- [WorkerStartupRecoveryTests.test_owner_preserves_job_while_child_is_still_being_prepared](#workerstartuprecoverytests-test_owner_preserves_job_while_child_is_still_being_prepared)
- [WorkerStartupRecoveryTests.test_access_denied_is_inconclusive_and_does_not_mark_error](#workerstartuprecoverytests-test_access_denied_is_inconclusive_and_does_not_mark_error)
- [WorkerStartupRecoveryTests.test_repeated_startup_is_idempotent_and_does_not_duplicate_error_log](#workerstartuprecoverytests-test_repeated_startup_is_idempotent_and_does_not_duplicate_error_log)
- [WorkerStartupRecoveryTests.test_real_worker_records_identity_and_second_start_preserves_live_job](#workerstartuprecoverytests-test_real_worker_records_identity_and_second_start_preserves_live_job)

<a id="workerstartuprecoverytests-test_startup_changes_legacy_running_to_error_and_preserves_other_states"></a>

## `WorkerStartupRecoveryTests.test_startup_changes_legacy_running_to_error_and_preserves_other_states`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_startup_changes_legacy_running_to_error_and_preserves_other_states`.

**Código:** [test_worker_startup_recovery.py, linha 59](../../tests/test_worker_startup_recovery.py#L59).

**Objetivo:** Corrigir tarefas running sem processo registrado, preservando os demais estados.

**Condições de entrada:** JobStore temporário com tarefas em todos os estados, parâmetros e log anterior.

**Como é feito:** Iniciar Worker com loop de consumo isolado; reabrir JobStore e comparar estados, parâmetros, data de criação e logs.

**Condições de saída e aprovação:** Somente running passa a error; mensagem registra interrupção na inicialização; dados e log anterior preservados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_startup_changes_legacy_running_to_error_and_preserves_other_states -v
```

<a id="workerstartuprecoverytests-test_dead_child_becomes_error_even_if_owner_process_is_alive"></a>

## `WorkerStartupRecoveryTests.test_dead_child_becomes_error_even_if_owner_process_is_alive`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_dead_child_becomes_error_even_if_owner_process_is_alive`.

**Código:** [test_worker_startup_recovery.py, linha 80](../../tests/test_worker_startup_recovery.py#L80).

**Objetivo:** Detectar subprocesso encerrado com identidade persistida.

**Condições de entrada:** Processo real, identidade registrada e controlador ainda vivo.

**Como é feito:** Encerrar o subprocesso, confirmar ausência e iniciar Worker.

**Condições de saída e aprovação:** Tarefa passa a error mesmo com o controlador vivo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_dead_child_becomes_error_even_if_owner_process_is_alive -v
```

<a id="workerstartuprecoverytests-test_alive_child_is_preserved_and_not_terminated_or_reenqueued"></a>

## `WorkerStartupRecoveryTests.test_alive_child_is_preserved_and_not_terminated_or_reenqueued`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_alive_child_is_preserved_and_not_terminated_or_reenqueued`.

**Código:** [test_worker_startup_recovery.py, linha 89](../../tests/test_worker_startup_recovery.py#L89).

**Objetivo:** Preservar uma tarefa cujo subprocesso continua ativo.

**Condições de entrada:** Processo real em espera, associado a tarefa running.

**Como é feito:** Iniciar Worker de verificação e conferir tarefa, logs e processo.

**Condições de saída e aprovação:** Status running e processo vivo; nenhum log de erro nem reenfileiramento.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_alive_child_is_preserved_and_not_terminated_or_reenqueued -v
```

<a id="workerstartuprecoverytests-test_reused_pid_identity_does_not_protect_stale_job"></a>

## `WorkerStartupRecoveryTests.test_reused_pid_identity_does_not_protect_stale_job`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_reused_pid_identity_does_not_protect_stale_job`.

**Código:** [test_worker_startup_recovery.py, linha 97](../../tests/test_worker_startup_recovery.py#L97).

**Objetivo:** Evitar confundir PID reutilizado com a execução original.

**Condições de entrada:** PID de processo real ativo, mas identificação de início persistida deliberadamente diferente.

**Como é feito:** Inicializar Worker e comparar status da tarefa e estado do processo.

**Condições de saída e aprovação:** Tarefa obsoleta vira error; processo alheio não é encerrado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_reused_pid_identity_does_not_protect_stale_job -v
```

<a id="workerstartuprecoverytests-test_owner_preserves_job_while_child_is_still_being_prepared"></a>

## `WorkerStartupRecoveryTests.test_owner_preserves_job_while_child_is_still_being_prepared`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_owner_preserves_job_while_child_is_still_being_prepared`.

**Código:** [test_worker_startup_recovery.py, linha 105](../../tests/test_worker_startup_recovery.py#L105).

**Objetivo:** Preservar a janela entre retirar a tarefa da fila e criar o subprocesso.

**Condições de entrada:** Tarefa running com controlador real identificado e processo filho ainda ausente.

**Como é feito:** Iniciar a verificação.

**Condições de saída e aprovação:** Tarefa permanece running, sem falsa classificação de interrupção.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_owner_preserves_job_while_child_is_still_being_prepared -v
```

<a id="workerstartuprecoverytests-test_access_denied_is_inconclusive_and_does_not_mark_error"></a>

## `WorkerStartupRecoveryTests.test_access_denied_is_inconclusive_and_does_not_mark_error`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_access_denied_is_inconclusive_and_does_not_mark_error`.

**Código:** [test_worker_startup_recovery.py, linha 110](../../tests/test_worker_startup_recovery.py#L110).

**Objetivo:** Evitar falso erro quando não é possível inspecionar o processo.

**Condições de entrada:** Tarefa com processo real; consulta de identidade simula PermissionError.

**Como é feito:** Iniciar Worker com consulta de processo bloqueada por mock.

**Condições de saída e aprovação:** Status permanece running e processo não é encerrado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_access_denied_is_inconclusive_and_does_not_mark_error -v
```

<a id="workerstartuprecoverytests-test_repeated_startup_is_idempotent_and_does_not_duplicate_error_log"></a>

## `WorkerStartupRecoveryTests.test_repeated_startup_is_idempotent_and_does_not_duplicate_error_log`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_repeated_startup_is_idempotent_and_does_not_duplicate_error_log`.

**Código:** [test_worker_startup_recovery.py, linha 118](../../tests/test_worker_startup_recovery.py#L118).

**Objetivo:** Não repetir alterações/logs após corrigir uma tarefa órfã.

**Condições de entrada:** Tarefa running sem processo associado.

**Como é feito:** Iniciar duas verificações e comparar o conteúdo JSON completo.

**Condições de saída e aprovação:** Segundo início não altera o arquivo lógico nem duplica o único log de erro.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_repeated_startup_is_idempotent_and_does_not_duplicate_error_log -v
```

<a id="workerstartuprecoverytests-test_real_worker_records_identity_and_second_start_preserves_live_job"></a>

## `WorkerStartupRecoveryTests.test_real_worker_records_identity_and_second_start_preserves_live_job`

**Identificador:** `test_worker_startup_recovery.WorkerStartupRecoveryTests.test_real_worker_records_identity_and_second_start_preserves_live_job`.

**Código:** [test_worker_startup_recovery.py, linha 128](../../tests/test_worker_startup_recovery.py#L128).

**Objetivo:** Integrar identificação de processos com execução real e início idempotente.

**Condições de entrada:** Worker real executa fixture que espera um marcador finish.

**Como é feito:** Aguardar identidade persistida, conferir PID e início, iniciar o mesmo Worker e outro verificador; liberar finish.

**Condições de saída e aprovação:** Identidade corresponde ao subprocesso; início repetido preserva thread/tarefa; execução termina como done.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -k WorkerStartupRecoveryTests.test_real_worker_records_identity_and_second_start_preserves_live_job -v
```
