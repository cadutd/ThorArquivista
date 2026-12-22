# Worker: pausa, retomada e reinício por estado

[Voltar ao catálogo](README.md)

Total: **6 testes**.

## Preparação e método comuns

Backups, fila e processos reais em pastas temporárias, com barreira na cópia de b.txt. Usa helpers do modo cooperativo sem herdar seus métodos de teste. Tela Tk real verifica seleção, estado e callback do botão Retomar apenas para pausados nos modos protegido e sem proteção; fechamento preserva pausa confirmada/pendente. O backend recusa resume em outros estados; somente a prioridade da pausa global usa Worker simulado.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_worker_selected_resume.py -v
```

## Casos documentados

- [WorkerSelectedResumeTests.test_top_button_resumes_paused_graceful_backup_after_shutdown](#workerselectedresumetests-test_top_button_resumes_paused_graceful_backup_after_shutdown)
- [WorkerSelectedResumeTests.test_top_button_resumes_paused_protected_backup_after_shutdown](#workerselectedresumetests-test_top_button_resumes_paused_protected_backup_after_shutdown)
- [WorkerSelectedResumeTests.test_selection_and_backend_refuse_nonpaused_jobs_and_restart_stopped](#workerselectedresumetests-test_selection_and_backend_refuse_nonpaused_jobs_and_restart_stopped)
- [WorkerSelectedResumeTests.test_shutdown_during_pending_safe_pause_keeps_paused_checkpoint](#workerselectedresumetests-test_shutdown_during_pending_safe_pause_keeps_paused_checkpoint)
- [WorkerSelectedResumeTests.test_running_job_resume_is_refused_until_pause](#workerselectedresumetests-test_running_job_resume_is_refused_until_pause)
- [WorkerSelectedResumeTests.test_paused_worker_takes_priority_over_selected_stopped_job](#workerselectedresumetests-test_paused_worker_takes_priority_over_selected_stopped_job)

<a id="workerselectedresumetests-test_top_button_resumes_paused_graceful_backup_after_shutdown"></a>

## `WorkerSelectedResumeTests.test_top_button_resumes_paused_graceful_backup_after_shutdown`

**Identificador:** `test_worker_selected_resume.WorkerSelectedResumeTests.test_top_button_resumes_paused_graceful_backup_after_shutdown`.

**Código:** [test_worker_selected_resume.py, linha 42](../../tests/test_worker_selected_resume.py#L42).

**Objetivo:** Preservar pausa cooperativa ao fechar e retomar pela grade.

**Condições de entrada:** Backup real sem proteção abrupta, bloqueado em b.txt.

**Como é feito:** Invocar Pausar no botão real e verificar Retomar desabilitado durante preparação; backend recusa resume antes da confirmação. Liberar arquivo, aguardar paused; encerrar preservando pausa; selecionar job e Retomar pela tela.

**Condições de saída e aprovação:** Job e checkpoint permanecem paused/PAUSED após encerrar; Retomar habilita com seleção, mantém run_id e não recopia a/b.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_selected_resume.py -k WorkerSelectedResumeTests.test_top_button_resumes_paused_graceful_backup_after_shutdown -v
```

<a id="workerselectedresumetests-test_top_button_resumes_paused_protected_backup_after_shutdown"></a>

## `WorkerSelectedResumeTests.test_top_button_resumes_paused_protected_backup_after_shutdown`

**Identificador:** `test_worker_selected_resume.WorkerSelectedResumeTests.test_top_button_resumes_paused_protected_backup_after_shutdown`.

**Código:** [test_worker_selected_resume.py, linha 66](../../tests/test_worker_selected_resume.py#L66).

**Objetivo:** Preservar pausa nativa de backup protegido ao fechar.

**Condições de entrada:** Backup protegido real suspenso no processo.

**Como é feito:** Pausar; encerrar worker preservando pausa; selecionar job pausado na tela e Retomar.

**Condições de saída e aprovação:** Job e checkpoint permanecem paused/PAUSED; novo subprocesso retoma o mesmo run_id e não recopia a.txt; nenhum erro Tk.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_selected_resume.py -k WorkerSelectedResumeTests.test_top_button_resumes_paused_protected_backup_after_shutdown -v
```

<a id="workerselectedresumetests-test_selection_and_backend_refuse_nonpaused_jobs_and_restart_stopped"></a>

## `WorkerSelectedResumeTests.test_selection_and_backend_refuse_nonpaused_jobs_and_restart_stopped`

**Identificador:** `test_worker_selected_resume.WorkerSelectedResumeTests.test_selection_and_backend_refuse_nonpaused_jobs_and_restart_stopped`.

**Código:** [test_worker_selected_resume.py, linha 85](../../tests/test_worker_selected_resume.py#L85).

**Objetivo:** Restringir Retomar a pausados na tela e no backend.

**Condições de entrada:** Backup real parado, outro job pausado sem checkpoint e tela Tk.

**Como é feito:** Selecionar job nos estados stopped/error/canceled/done/pending; testar botão e control_job resume; testar seleção múltipla/vazia; reiniciar parado.

**Condições de saída e aprovação:** Botão desabilitado e ValueError nos estados não pausados; nenhuma retomada de job sem checkpoint; Reiniciar conclui com novo run_id.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_selected_resume.py -k WorkerSelectedResumeTests.test_selection_and_backend_refuse_nonpaused_jobs_and_restart_stopped -v
```

<a id="workerselectedresumetests-test_shutdown_during_pending_safe_pause_keeps_paused_checkpoint"></a>

## `WorkerSelectedResumeTests.test_shutdown_during_pending_safe_pause_keeps_paused_checkpoint`

**Identificador:** `test_worker_selected_resume.WorkerSelectedResumeTests.test_shutdown_during_pending_safe_pause_keeps_paused_checkpoint`.

**Código:** [test_worker_selected_resume.py, linha 108](../../tests/test_worker_selected_resume.py#L108).

**Objetivo:** Não converter uma pausa pendente em parada ao fechar.

**Condições de entrada:** Backup cooperativo bloqueado durante arquivo atual.

**Como é feito:** Solicitar pause e logo stop(preserve_paused=True); liberar arquivo e aguardar encerramento.

**Condições de saída e aprovação:** Job continua running enquanto prepara o checkpoint e termina paused, com estado PAUSED e safe_checkpoint verdadeiro.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_selected_resume.py -k WorkerSelectedResumeTests.test_shutdown_during_pending_safe_pause_keeps_paused_checkpoint -v
```

<a id="workerselectedresumetests-test_running_job_resume_is_refused_until_pause"></a>

## `WorkerSelectedResumeTests.test_running_job_resume_is_refused_until_pause`

**Identificador:** `test_worker_selected_resume.WorkerSelectedResumeTests.test_running_job_resume_is_refused_until_pause`.

**Código:** [test_worker_selected_resume.py, linha 120](../../tests/test_worker_selected_resume.py#L120).

**Objetivo:** Recusar Retomar antes de haver pausa.

**Condições de entrada:** Backup cooperativo real em execução.

**Como é feito:** Solicitar resume em running e exigir erro; pausar, liberar arquivo, esperar confirmação e Retomar.

**Condições de saída e aprovação:** ValueError em running; pausa confirmada fica paused e Retomar permite conclusão.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_selected_resume.py -k WorkerSelectedResumeTests.test_running_job_resume_is_refused_until_pause -v
```

<a id="workerselectedresumetests-test_paused_worker_takes_priority_over_selected_stopped_job"></a>

## `WorkerSelectedResumeTests.test_paused_worker_takes_priority_over_selected_stopped_job`

**Identificador:** `test_worker_selected_resume.WorkerSelectedResumeTests.test_paused_worker_takes_priority_over_selected_stopped_job`.

**Código:** [test_worker_selected_resume.py, linha 130](../../tests/test_worker_selected_resume.py#L130).

**Objetivo:** Preservar prioridade da retomada global de pausa.

**Condições de entrada:** Worker simulado ativo/pausado e Treeview simulada.

**Como é feito:** Chamar helper Retomar com grade disponível.

**Condições de saída e aprovação:** Worker.resume chamado uma vez; nenhuma consulta à seleção nem chamada control_job.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_worker_selected_resume.py -k WorkerSelectedResumeTests.test_paused_worker_takes_priority_over_selected_stopped_job -v
```
