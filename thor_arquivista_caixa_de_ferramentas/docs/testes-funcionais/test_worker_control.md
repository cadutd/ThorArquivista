# Controle do Worker e processos filhos

[Voltar ao catálogo](README.md)

Total: **23 testes**.

## Preparação e método comuns

JobStore e Worker reais em TemporaryDirectory; mapa de jobs substituído por TEST → fixture.py, sem scripts de preservação. Fixture grava PID em starts, acrescenta ticks e stdout working até existir finish; fail provoca saída 2; child cria processo filho real. wait_for tem limite padrão de 6 s. O teste panel_buttons e WorkerEnvironmentUiTests montam Tk real; estes últimos verificam o popup Ambiente, campos movidos, traduções, singleton da janela, atualização ao vivo, persistência do intervalo e limpeza ao destruir a aba.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -v
```

## Casos documentados

- [WorkerControlTests.test_start_pending_jobs_and_complete_in_order](#workercontroltests-test_start_pending_jobs_and_complete_in_order)
- [WorkerControlTests.test_stop_terminates_running_process_and_preserves_pending](#workercontroltests-test_stop_terminates_running_process_and_preserves_pending)
- [WorkerControlTests.test_pause_suspends_running_process_and_resume_continues_same_pid](#workercontroltests-test_pause_suspends_running_process_and_resume_continues_same_pid)
- [WorkerControlTests.test_stop_paused_job_and_start_pending_queue](#workercontroltests-test_stop_paused_job_and_start_pending_queue)
- [WorkerControlTests.test_start_while_paused_resumes](#workercontroltests-test_start_while_paused_resumes)
- [WorkerControlTests.test_start_is_idempotent](#workercontroltests-test_start_is_idempotent)
- [WorkerControlTests.test_restart_paused_job_starts_a_new_process](#workercontroltests-test_restart_paused_job_starts_a_new_process)
- [WorkerControlTests.test_restart_running_job_starts_a_new_process](#workercontroltests-test_restart_running_job_starts_a_new_process)
- [WorkerControlTests.test_restart_requeues_stopped_error_canceled_and_orphan_paused](#workercontroltests-test_restart_requeues_stopped_error_canceled_and_orphan_paused)
- [WorkerControlTests.test_restart_retries_an_actual_failed_job](#workercontroltests-test_restart_retries_an_actual_failed_job)
- [WorkerControlTests.test_cancel_running_job_is_not_overwritten_and_queue_continues](#workercontroltests-test_cancel_running_job_is_not_overwritten_and_queue_continues)
- [WorkerControlTests.test_cancel_pending_then_restart](#workercontroltests-test_cancel_pending_then_restart)
- [WorkerControlTests.test_requeue_all_keeps_active_paused_job_suspended](#workercontroltests-test_requeue_all_keeps_active_paused_job_suspended)
- [WorkerControlTests.test_cancel_paused_job_then_restart](#workercontroltests-test_cancel_paused_job_then_restart)
- [WorkerControlTests.test_pause_and_stop_include_child_processes](#workercontroltests-test_pause_and_stop_include_child_processes)
- [WorkerControlTests.test_panel_buttons_operate_real_jobs_and_show_new_statuses](#workercontroltests-test_panel_buttons_operate_real_jobs_and_show_new_statuses)
- [WorkerEnvironmentUiTests.test_main_panel_keeps_top_controls_and_moves_environment_out](#workerenvironmentuitests-test_main_panel_keeps_top_controls_and_moves_environment_out)
- [WorkerEnvironmentUiTests.test_environment_shows_paths_and_translated_counts_without_duplicates](#workerenvironmentuitests-test_environment_shows_paths_and_translated_counts_without_duplicates)
- [WorkerEnvironmentUiTests.test_environment_updates_during_real_worker_controls](#workerenvironmentuitests-test_environment_updates_during_real_worker_controls)
- [WorkerEnvironmentUiTests.test_refresh_interval_survives_reopen_and_popup_closes_with_panel](#workerenvironmentuitests-test_refresh_interval_survives_reopen_and_popup_closes_with_panel)
- [WorkerEnvironmentUiTests.test_batch_cleanup_offers_all_statuses_and_removes_only_matching_jobs](#workerenvironmentuitests-test_batch_cleanup_offers_all_statuses_and_removes_only_matching_jobs)
- [WorkerEnvironmentUiTests.test_canceling_cleanup_preserves_paused_stopped_records_and_logs](#workerenvironmentuitests-test_canceling_cleanup_preserves_paused_stopped_records_and_logs)
- [WorkerEnvironmentUiTests.test_clear_paused_preserves_suspended_process_and_resets_safe_pause_reference](#workerenvironmentuitests-test_clear_paused_preserves_suspended_process_and_resets_safe_pause_reference)

<a id="workercontroltests-test_start_pending_jobs_and_complete_in_order"></a>

## `WorkerControlTests.test_start_pending_jobs_and_complete_in_order`

**Identificador:** `test_worker_control.WorkerControlTests.test_start_pending_jobs_and_complete_in_order`.

**Código:** [test_worker_control.py, linha 75](../../tests/test_worker_control.py#L75).

**Objetivo:** Executar jobs pendentes sequencialmente e guardar logs.

**Condições de entrada:** Primeiro processo de fixture em execução e segundo job pendente.

**Como é feito:** Aguardar 0,15 s sem finalizar primeiro; confirmar segundo não iniciado; criar finish para ambos e aguardar.

**Condições de saída e aprovação:** Segundo não começa antes da liberação; ambos done e primeiro possui logs.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_start_pending_jobs_and_complete_in_order -v
```

<a id="workercontroltests-test_stop_terminates_running_process_and_preserves_pending"></a>

## `WorkerControlTests.test_stop_terminates_running_process_and_preserves_pending`

**Identificador:** `test_worker_control.WorkerControlTests.test_stop_terminates_running_process_and_preserves_pending`.

**Código:** [test_worker_control.py, linha 86](../../tests/test_worker_control.py#L86).

**Objetivo:** Encerrar processo ativo preservando pendentes ao parar Worker.

**Condições de entrada:** Job ativo com arquivo ticks crescendo e outro pendente.

**Como é feito:** Invocar callback _stop_worker; capturar tamanho dos ticks e aguardar 0,15 s.

**Condições de saída e aprovação:** Thread encerrada, processo termina, ativo stopped, segundo pending e ticks deixam de crescer.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_stop_terminates_running_process_and_preserves_pending -v
```

<a id="workercontroltests-test_pause_suspends_running_process_and_resume_continues_same_pid"></a>

## `WorkerControlTests.test_pause_suspends_running_process_and_resume_continues_same_pid`

**Identificador:** `test_worker_control.WorkerControlTests.test_pause_suspends_running_process_and_resume_continues_same_pid`.

**Código:** [test_worker_control.py, linha 99](../../tests/test_worker_control.py#L99).

**Objetivo:** Suspender execução e retomar mesmo processo sem iniciar pendente durante pausa.

**Condições de entrada:** Processo real ativo e contador ticks.

**Como é feito:** Pausar; enfileirar segundo job, aguardar 0,2 s; retomar e criar finish em ambos.

**Condições de saída e aprovação:** Ticks estáveis na pausa, status paused e contagem paused=1, segundo não iniciou; mesmo objeto de processo retomado; ambos done e apenas uma inicialização do primeiro.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_pause_suspends_running_process_and_resume_continues_same_pid -v
```

<a id="workercontroltests-test_stop_paused_job_and_start_pending_queue"></a>

## `WorkerControlTests.test_stop_paused_job_and_start_pending_queue`

**Identificador:** `test_worker_control.WorkerControlTests.test_stop_paused_job_and_start_pending_queue`.

**Código:** [test_worker_control.py, linha 119](../../tests/test_worker_control.py#L119).

**Objetivo:** Parar job pausado e executar nova fila.

**Condições de entrada:** Job ativo pausado.

**Como é feito:** Parar Worker, criar job pendente já com finish e iniciar Worker.

**Condições de saída e aprovação:** Primeiro stopped; segundo done e Worker não fica pausado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_stop_paused_job_and_start_pending_queue -v
```

<a id="workercontroltests-test_start_while_paused_resumes"></a>

## `WorkerControlTests.test_start_while_paused_resumes`

**Identificador:** `test_worker_control.WorkerControlTests.test_start_while_paused_resumes`.

**Código:** [test_worker_control.py, linha 130](../../tests/test_worker_control.py#L130).

**Objetivo:** Usar Iniciar para continuar processo pausado.

**Condições de entrada:** Job ativo pausado.

**Como é feito:** Criar finish e invocar _start_worker.

**Condições de saída e aprovação:** Job chega a done.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_start_while_paused_resumes -v
```

<a id="workercontroltests-test_start_is_idempotent"></a>

## `WorkerControlTests.test_start_is_idempotent`

**Identificador:** `test_worker_control.WorkerControlTests.test_start_is_idempotent`.

**Código:** [test_worker_control.py, linha 137](../../tests/test_worker_control.py#L137).

**Objetivo:** Evitar processos e threads duplicados ao iniciar repetidamente.

**Condições de entrada:** Job ativo; referência à thread inicial guardada.

**Como é feito:** Invocar _start_worker cinco vezes.

**Condições de saída e aprovação:** Mesmo objeto de thread e somente uma linha em starts.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_start_is_idempotent -v
```

<a id="workercontroltests-test_restart_paused_job_starts_a_new_process"></a>

## `WorkerControlTests.test_restart_paused_job_starts_a_new_process`

**Identificador:** `test_worker_control.WorkerControlTests.test_restart_paused_job_starts_a_new_process`.

**Código:** [test_worker_control.py, linha 145](../../tests/test_worker_control.py#L145).

**Objetivo:** Criar processo novo ao reiniciar job pausado.

**Condições de entrada:** Job ativo pausado e processo original guardado.

**Como é feito:** Executar helper check_restart_active com paused=True; invocar restart, aguardar segunda linha em starts e criar finish.

**Condições de saída e aprovação:** Processo antigo terminou, Worker não pausado e job done com duas inicializações.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_restart_paused_job_starts_a_new_process -v
```

<a id="workercontroltests-test_restart_running_job_starts_a_new_process"></a>

## `WorkerControlTests.test_restart_running_job_starts_a_new_process`

**Identificador:** `test_worker_control.WorkerControlTests.test_restart_running_job_starts_a_new_process`.

**Código:** [test_worker_control.py, linha 148](../../tests/test_worker_control.py#L148).

**Objetivo:** Criar processo novo ao reiniciar job em execução.

**Condições de entrada:** Job ativo sem pausa e processo original guardado.

**Como é feito:** Executar helper check_restart_active com paused=False; restart, aguardar segunda inicialização e criar finish.

**Condições de saída e aprovação:** Processo antigo terminou, Worker não pausado e job done.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_restart_running_job_starts_a_new_process -v
```

<a id="workercontroltests-test_restart_requeues_stopped_error_canceled_and_orphan_paused"></a>

## `WorkerControlTests.test_restart_requeues_stopped_error_canceled_and_orphan_paused`

**Identificador:** `test_worker_control.WorkerControlTests.test_restart_requeues_stopped_error_canceled_and_orphan_paused`.

**Código:** [test_worker_control.py, linha 163](../../tests/test_worker_control.py#L163).

**Objetivo:** Reenfileirar estados recuperáveis sem repetir concluídos.

**Condições de entrada:** Jobs artificiais stopped/error/canceled/paused com erro anterior e finish; job adicional done.

**Como é feito:** Invocar restart global e aguardar os quatro jobs.

**Condições de saída e aprovação:** Quatro jobs tornam-se done; job já concluído não cria starts e error_msg de todos os registros fica None.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_restart_requeues_stopped_error_canceled_and_orphan_paused -v
```

<a id="workercontroltests-test_restart_retries_an_actual_failed_job"></a>

## `WorkerControlTests.test_restart_retries_an_actual_failed_job`

**Identificador:** `test_worker_control.WorkerControlTests.test_restart_retries_an_actual_failed_job`.

**Código:** [test_worker_control.py, linha 177](../../tests/test_worker_control.py#L177).

**Objetivo:** Repetir job que falhou de verdade após retirar a causa.

**Condições de entrada:** Fixture com fail e finish, produzindo código 2.

**Como é feito:** Iniciar até error; remover fail e reiniciar Worker.

**Condições de saída e aprovação:** Job done na segunda tentativa e starts contém duas linhas.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_restart_retries_an_actual_failed_job -v
```

<a id="workercontroltests-test_cancel_running_job_is_not_overwritten_and_queue_continues"></a>

## `WorkerControlTests.test_cancel_running_job_is_not_overwritten_and_queue_continues`

**Identificador:** `test_worker_control.WorkerControlTests.test_cancel_running_job_is_not_overwritten_and_queue_continues`.

**Código:** [test_worker_control.py, linha 188](../../tests/test_worker_control.py#L188).

**Objetivo:** Manter cancelamento do ativo e continuar a fila.

**Condições de entrada:** Job ativo e segundo pendente com finish.

**Como é feito:** Cancelar ativo e aguardar segundo concluir.

**Condições de saída e aprovação:** cancel_job retorna True, primeiro permanece canceled e segundo done.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_cancel_running_job_is_not_overwritten_and_queue_continues -v
```

<a id="workercontroltests-test_cancel_pending_then_restart"></a>

## `WorkerControlTests.test_cancel_pending_then_restart`

**Identificador:** `test_worker_control.WorkerControlTests.test_cancel_pending_then_restart`.

**Código:** [test_worker_control.py, linha 196](../../tests/test_worker_control.py#L196).

**Objetivo:** Reexecutar job cancelado enquanto pendente por restart.

**Condições de entrada:** Job pendente ainda não iniciado.

**Como é feito:** Cancelar, criar finish e invocar restart.

**Condições de saída e aprovação:** Cancelamento retorna True e job conclui done após reinício.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_cancel_pending_then_restart -v
```

<a id="workercontroltests-test_requeue_all_keeps_active_paused_job_suspended"></a>

## `WorkerControlTests.test_requeue_all_keeps_active_paused_job_suspended`

**Identificador:** `test_worker_control.WorkerControlTests.test_requeue_all_keeps_active_paused_job_suspended`.

**Código:** [test_worker_control.py, linha 203](../../tests/test_worker_control.py#L203).

**Objetivo:** Não reenfileirar job pausado que ainda possui processo ativo.

**Condições de entrada:** Job em execução pausado; tamanho de ticks capturado.

**Como é feito:** Chamar requeue_all, aguardar 0,15 s; retomar, criar finish e aguardar.

**Condições de saída e aprovação:** requeue_all retorna 0; status paused e ticks estáveis; depois done e uma única inicialização.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_requeue_all_keeps_active_paused_job_suspended -v
```

<a id="workercontroltests-test_cancel_paused_job_then_restart"></a>

## `WorkerControlTests.test_cancel_paused_job_then_restart`

**Identificador:** `test_worker_control.WorkerControlTests.test_cancel_paused_job_then_restart`.

**Código:** [test_worker_control.py, linha 216](../../tests/test_worker_control.py#L216).

**Objetivo:** Cancelar processo pausado e reiniciar posteriormente.

**Condições de entrada:** Job ativo pausado.

**Como é feito:** Cancelar, aguardar liberação de active_job_id, criar finish e reiniciar Worker.

**Condições de saída e aprovação:** cancel_job retorna True; canceled intermediário; done e duas inicializações ao final.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_cancel_paused_job_then_restart -v
```

<a id="workercontroltests-test_pause_and_stop_include_child_processes"></a>

## `WorkerControlTests.test_pause_and_stop_include_child_processes`

**Identificador:** `test_worker_control.WorkerControlTests.test_pause_and_stop_include_child_processes`.

**Código:** [test_worker_control.py, linha 227](../../tests/test_worker_control.py#L227).

**Objetivo:** Aplicar pausa, retomada e parada também ao processo filho.

**Condições de entrada:** Fixture executada com child=True; filho real gravando child/ticks.

**Como é feito:** Pausar e comparar ticks após 0,2 s; retomar até crescer; parar e repetir comparação.

**Condições de saída e aprovação:** Filho deixa de avançar em pausa, volta a avançar em resume e permanece parado após stop; Worker encerrado e job stopped.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_pause_and_stop_include_child_processes -v
```

<a id="workercontroltests-test_panel_buttons_operate_real_jobs_and_show_new_statuses"></a>

## `WorkerControlTests.test_panel_buttons_operate_real_jobs_and_show_new_statuses`

**Identificador:** `test_worker_control.WorkerControlTests.test_panel_buttons_operate_real_jobs_and_show_new_statuses`.

**Código:** [test_worker_control.py, linha 244](../../tests/test_worker_control.py#L244).

**Objetivo:** Validar botões reais, grade e filtros da tela do Worker.

**Condições de entrada:** Tk disponível, fila temporária e fixture real.

**Como é feito:** Invocar Iniciar/Pausar/Retomar/Parar/Reiniciar; concluir; atualizar grade duas vezes com seleção; inspecionar filtros.

**Condições de saída e aprovação:** JobStore percorre paused/running/stopped/done, com duas inicializações; seleção preservada, grade mostra Concluído em português e filtros incluem Pausados/Parados. Os identificadores internos continuam em inglês. SKIP se Tk falhar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerControlTests.test_panel_buttons_operate_real_jobs_and_show_new_statuses -v
```

<a id="workerenvironmentuitests-test_main_panel_keeps_top_controls_and_moves_environment_out"></a>

## `WorkerEnvironmentUiTests.test_main_panel_keeps_top_controls_and_moves_environment_out`

**Identificador:** `test_worker_control.WorkerEnvironmentUiTests.test_main_panel_keeps_top_controls_and_moves_environment_out`.

**Código:** [test_worker_control.py, linha 356](../../tests/test_worker_control.py#L356).

**Objetivo:** Preservar cinco controles globais no topo e remover informações e botões do rodapé.

**Condições de entrada:** Tela real do Worker com fila e configuração temporárias.

**Como é feito:** Inspecionar widgets e seus containers, lado de alinhamento do botão Ambiente e ausência de campos e controles retirados.

**Condições de saída e aprovação:** Iniciar/Parar/Pausar/Retomar/Reiniciar compartilham a barra do botão Ambiente; Ambiente alinhado à direita; sem Estado, intervalo, contagens, Spinbox, gestão por job ou Fechar na tela principal. Ambiente usa o mesmo estilo e cor de Reiniciar. Fechar aba também está na barra superior.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerEnvironmentUiTests.test_main_panel_keeps_top_controls_and_moves_environment_out -v
```

<a id="workerenvironmentuitests-test_environment_shows_paths_and_translated_counts_without_duplicates"></a>

## `WorkerEnvironmentUiTests.test_environment_shows_paths_and_translated_counts_without_duplicates`

**Identificador:** `test_worker_control.WorkerEnvironmentUiTests.test_environment_shows_paths_and_translated_counts_without_duplicates`.

**Código:** [test_worker_control.py, linha 374](../../tests/test_worker_control.py#L374).

**Objetivo:** Exibir ambiente e contadores em português em um único popup.

**Condições de entrada:** Fila temporária com 1 pendente, 2 running, 3 paused, 4 stopped, 5 done, 6 error e 7 canceled; sem iniciar processos.

**Como é feito:** Abrir Ambiente pelo botão real; conferir seções, caminhos e valores associados aos rótulos; clicar Ambiente novamente. Selecionar cada opção traduzida de Filtrar e invocar Atualizar, comparando quantidade de linhas e status interno; voltar a Todos.

**Condições de saída e aprovação:** Campos Estado, intervalo, Ambiente e Contagem presentes; caminhos corretos; Pendentes/Em execução/Pausados/Parados/Concluídos/Com erro/Cancelados mostram 1 a 7; segunda abertura reutiliza a janela, sem duplicá-la. Combo oferece oito opções em português; cada filtro retorna somente o status correspondente e Todos restaura os 28 registros. As linhas da tabela exibem Pendente, Em execução, Pausado, Parado, Concluído, Com erro e Cancelado, mantendo filtros e chaves internas originais.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerEnvironmentUiTests.test_environment_shows_paths_and_translated_counts_without_duplicates -v
```

<a id="workerenvironmentuitests-test_environment_updates_during_real_worker_controls"></a>

## `WorkerEnvironmentUiTests.test_environment_updates_during_real_worker_controls`

**Identificador:** `test_worker_control.WorkerEnvironmentUiTests.test_environment_updates_during_real_worker_controls`.

**Código:** [test_worker_control.py, linha 406](../../tests/test_worker_control.py#L406).

**Objetivo:** Atualizar estado e contagens do popup durante execução real.

**Condições de entrada:** Popup aberto, fixture de processo real e job pendente em fila temporária.

**Como é feito:** Acionar Iniciar, aguardar running com event loop ativo; Pausar, Retomar e Parar pelos botões do topo, lendo estado e contadores após cada ação.

**Condições de saída e aprovação:** Estado Em execução/Pausado/Em execução/Parado; contagem do estado ativo vale 1; job termina stopped e nenhum erro de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerEnvironmentUiTests.test_environment_updates_during_real_worker_controls -v
```

<a id="workerenvironmentuitests-test_refresh_interval_survives_reopen_and_popup_closes_with_panel"></a>

## `WorkerEnvironmentUiTests.test_refresh_interval_survives_reopen_and_popup_closes_with_panel`

**Identificador:** `test_worker_control.WorkerEnvironmentUiTests.test_refresh_interval_survives_reopen_and_popup_closes_with_panel`.

**Código:** [test_worker_control.py, linha 425](../../tests/test_worker_control.py#L425).

**Objetivo:** Compartilhar intervalo do popup com a atualização da tela e encerrar popup com a aba.

**Condições de entrada:** Popup Ambiente aberto com Spinbox padrão e Worker parado.

**Como é feito:** Definir intervalo 200, fechar e reabrir popup, inserir job e aguardar contagem automática; registrar aba no Notebook e invocar Fechar aba.

**Condições de saída e aprovação:** Variável do app e novo Spinbox preservam 200; contagem de pendentes atualiza sem ação manual; botão Fechar aba remove a aba do Notebook, destrói painel e fecha popup sem erro de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerEnvironmentUiTests.test_refresh_interval_survives_reopen_and_popup_closes_with_panel -v
```

<a id="workerenvironmentuitests-test_batch_cleanup_offers_all_statuses_and_removes_only_matching_jobs"></a>

## `WorkerEnvironmentUiTests.test_batch_cleanup_offers_all_statuses_and_removes_only_matching_jobs`

**Identificador:** `test_worker_control.WorkerEnvironmentUiTests.test_batch_cleanup_offers_all_statuses_and_removes_only_matching_jobs`.

**Código:** [test_worker_control.py, linha 448](../../tests/test_worker_control.py#L448).

**Objetivo:** Oferecer limpeza de todos os status pela tela real.

**Condições de entrada:** Dois jobs por cada um dos sete estados, logs em cada job, arquivo marcador e painel Tk real.

**Como é feito:** Selecionar cada opção do combo Ação em lote e invocar Executar com confirmação simulada positiva; comparar IDs e logs antes/depois.

**Condições de saída e aprovação:** As sete opções correspondem a todos os status do Worker; somente jobs/logs do estado escolhido são removidos, arquivo marcador preservado e nenhum erro de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerEnvironmentUiTests.test_batch_cleanup_offers_all_statuses_and_removes_only_matching_jobs -v
```

<a id="workerenvironmentuitests-test_canceling_cleanup_preserves_paused_stopped_records_and_logs"></a>

## `WorkerEnvironmentUiTests.test_canceling_cleanup_preserves_paused_stopped_records_and_logs`

**Identificador:** `test_worker_control.WorkerEnvironmentUiTests.test_canceling_cleanup_preserves_paused_stopped_records_and_logs`.

**Código:** [test_worker_control.py, linha 475](../../tests/test_worker_control.py#L475).

**Objetivo:** Preservar registros e logs quando limpeza é cancelada.

**Condições de entrada:** Jobs pausado e parado com logs em fila temporária, painel Tk real.

**Como é feito:** Selecionar Limpar pausados e Limpar parados, recusando a confirmação.

**Condições de saída e aprovação:** Diálogo chamado em cada ação, status/logs intactos e nenhum erro de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerEnvironmentUiTests.test_canceling_cleanup_preserves_paused_stopped_records_and_logs -v
```

<a id="workerenvironmentuitests-test_clear_paused_preserves_suspended_process_and_resets_safe_pause_reference"></a>

## `WorkerEnvironmentUiTests.test_clear_paused_preserves_suspended_process_and_resets_safe_pause_reference`

**Identificador:** `test_worker_control.WorkerEnvironmentUiTests.test_clear_paused_preserves_suspended_process_and_resets_safe_pause_reference`.

**Código:** [test_worker_control.py, linha 490](../../tests/test_worker_control.py#L490).

**Objetivo:** Não abandonar processo suspenso nem conservar referência a job apagado.

**Condições de entrada:** Worker e processo reais pausados; depois, referência a um job pausado inativo simula pausa segura confirmada.

**Como é feito:** Limpar pausados com processo vivo; retomar e concluir. Criar registro pausado inativo, removê-lo e retomar fila global.

**Condições de saída e aprovação:** Processo ativo e job/logs permanecem; registro inativo é removido, referência interna é liberada e retomada global funciona.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -k WorkerEnvironmentUiTests.test_clear_paused_preserves_suspended_process_and_resets_safe_pause_reference -v
```
