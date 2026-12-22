# Fixidez: checkpoint e controles

[Voltar ao catálogo](README.md)

Total: **18 testes**.

## Preparação e método comuns

FixityFunctionalTests cria a.txt=a, sub/ação com espaços.txt=b, manifesto SHA-256 e relatório dentro da raiz; CLI real com um worker. FixityLifecycleTests substitui o segundo arquivo por b.txt, prepara relatório anterior e usa fila/processo reais, log attempts e barreira waiting/release em b. Consulta tabela hashes no SQLite. finish() espera done e confere contagens de íntegros/corrompidos.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -v
```

## Casos documentados

- [FixityFunctionalTests.test_resume_reuses_only_unchanged_files_and_rescans_extras](#fixityfunctionaltests-test_resume_reuses_only_unchanged_files_and_rescans_extras)
- [FixityFunctionalTests.test_restart_rechecks_all_files](#fixityfunctionaltests-test_restart_rechecks_all_files)
- [FixityFunctionalTests.test_changed_manifest_invalidates_checkpoint](#fixityfunctionaltests-test_changed_manifest_invalidates_checkpoint)
- [FixityFunctionalTests.test_missing_and_access_errors_are_retried_after_resume](#fixityfunctionaltests-test_missing_and_access_errors_are_retried_after_resume)
- [FixityFunctionalTests.test_report_publish_failure_preserves_existing_report_and_checkpoint](#fixityfunctionaltests-test_report_publish_failure_preserves_existing_report_and_checkpoint)
- [FixityFunctionalTests.test_default_report_and_generation_artifacts_are_not_extras](#fixityfunctionaltests-test_default_report_and_generation_artifacts_are_not_extras)
- [FixityFunctionalTests.test_malformed_and_nonrelative_manifest_preserve_report](#fixityfunctionaltests-test_malformed_and_nonrelative_manifest_preserve_report)
- [FixityFunctionalTests.test_report_cannot_overwrite_manifest_or_source](#fixityfunctionaltests-test_report_cannot_overwrite_manifest_or_source)
- [FixityLifecycleTests.test_pause_and_resume_same_process](#fixitylifecycletests-test_pause_and_resume_same_process)
- [FixityLifecycleTests.test_stop_requires_restart_and_rechecks_files](#fixitylifecycletests-test_stop_requires_restart_and_rechecks_files)
- [FixityLifecycleTests.test_restart_paused_job_rechecks_all_files](#fixitylifecycletests-test_restart_paused_job_rechecks_all_files)
- [FixityLifecycleTests.test_file_changed_while_paused_is_checked_again](#fixitylifecycletests-test_file_changed_while_paused_is_checked_again)
- [FixityLifecycleTests.test_restart_stopped_job_rechecks_changed_file](#fixitylifecycletests-test_restart_stopped_job_rechecks_changed_file)
- [FixityLifecycleTests.test_restart_error_and_canceled_job](#fixitylifecycletests-test_restart_error_and_canceled_job)
- [FixityLifecycleTests.test_global_restart_rechecks_restarted_job](#fixitylifecycletests-test_global_restart_rechecks_restarted_job)
- [FixityLifecycleTests.test_duplicate_report_rejected_by_ui_and_script](#fixitylifecycletests-test_duplicate_report_rejected_by_ui_and_script)
- [FixityLifecycleTests.test_panel_validates_inputs_without_enqueuing](#fixitylifecycletests-test_panel_validates_inputs_without_enqueuing)
- [FixityLifecycleTests.test_only_worker_screen_manages_verification_job](#fixitylifecycletests-test_only_worker_screen_manages_verification_job)

<a id="fixityfunctionaltests-test_resume_reuses_only_unchanged_files_and_rescans_extras"></a>

## `FixityFunctionalTests.test_resume_reuses_only_unchanged_files_and_rescans_extras`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_resume_reuses_only_unchanged_files_and_rescans_extras`.

**Código:** [test_fixity_lifecycle.py, linha 58](../../tests/test_fixity_lifecycle.py#L58).

**Objetivo:** Reutilizar verificações válidas e refazer a busca de extras na retomada.

**Condições de entrada:** Dois arquivos íntegros e manifesto SHA-256 da fixture funcional.

**Como é feito:** Verificar e retomar; alterar a.txt para c e criar extra.txt; retomar, excluir extra e retomar novamente.

**Condições de saída e aprovação:** Primeira retomada reutiliza dois resultados; após mutação reutiliza um e retorna 1; relatório contém CORRUPT e EXTRA, exclui o próprio report.txt; extra removido desaparece no relatório seguinte.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_resume_reuses_only_unchanged_files_and_rescans_extras -v
```

<a id="fixityfunctionaltests-test_restart_rechecks_all_files"></a>

## `FixityFunctionalTests.test_restart_rechecks_all_files`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_restart_rechecks_all_files`.

**Código:** [test_fixity_lifecycle.py, linha 74](../../tests/test_fixity_lifecycle.py#L74).

**Objetivo:** Reverificar todos os arquivos no reinício.

**Condições de entrada:** Verificação inicial dos dois arquivos concluída.

**Como é feito:** Executar --resume e --restart.

**Condições de saída e aprovação:** Retorno 0; retomada reutiliza dois resultados e reinício reutiliza zero.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_restart_rechecks_all_files -v
```

<a id="fixityfunctionaltests-test_changed_manifest_invalidates_checkpoint"></a>

## `FixityFunctionalTests.test_changed_manifest_invalidates_checkpoint`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_changed_manifest_invalidates_checkpoint`.

**Código:** [test_fixity_lifecycle.py, linha 79](../../tests/test_fixity_lifecycle.py#L79).

**Objetivo:** Invalidar o cache quando o manifesto muda.

**Condições de entrada:** Verificação concluída; manifesto original de a.txt e arquivo Unicode.

**Como é feito:** Trocar no manifesto o hash esperado de a por hash de c; executar --resume.

**Condições de saída e aprovação:** Retorno 1, zero resultados reutilizados e registro CORRUPT para a.txt.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_changed_manifest_invalidates_checkpoint -v
```

<a id="fixityfunctionaltests-test_missing_and_access_errors_are_retried_after_resume"></a>

## `FixityFunctionalTests.test_missing_and_access_errors_are_retried_after_resume`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_missing_and_access_errors_are_retried_after_resume`.

**Código:** [test_fixity_lifecycle.py, linha 87](../../tests/test_fixity_lifecycle.py#L87).

**Objetivo:** Reavaliar ausências e erros de acesso ao retomar.

**Condições de entrada:** a.txt com PermissionError simulado; segundo arquivo removido.

**Como é feito:** Chamar main com um worker e sleep simulado; restaurar o arquivo ausente, retirar falha e executar --resume.

**Condições de saída e aprovação:** Primeira execução retorna 1; retomada retorna 0, reutiliza zero resultados e reporta dois íntegros.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_missing_and_access_errors_are_retried_after_resume -v
```

<a id="fixityfunctionaltests-test_report_publish_failure_preserves_existing_report_and_checkpoint"></a>

## `FixityFunctionalTests.test_report_publish_failure_preserves_existing_report_and_checkpoint`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_report_publish_failure_preserves_existing_report_and_checkpoint`.

**Código:** [test_fixity_lifecycle.py, linha 104](../../tests/test_fixity_lifecycle.py#L104).

**Objetivo:** Preservar relatório e checkpoint diante de falha de gravação.

**Condições de entrada:** Relatório anterior existente e dois arquivos íntegros.

**Como é feito:** Simular OSError em os.fsync durante main; depois executar --resume sem a falha.

**Condições de saída e aprovação:** Primeira chamada retorna 2, mantém anterior; retomada retorna 0 e reutiliza dois resultados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_report_publish_failure_preserves_existing_report_and_checkpoint -v
```

<a id="fixityfunctionaltests-test_default_report_and_generation_artifacts_are_not_extras"></a>

## `FixityFunctionalTests.test_default_report_and_generation_artifacts_are_not_extras`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_default_report_and_generation_artifacts_are_not_extras`.

**Código:** [test_fixity_lifecycle.py, linha 113](../../tests/test_fixity_lifecycle.py#L113).

**Objetivo:** Excluir relatório padrão e auxiliares da geração da lista de extras.

**Condições de entrada:** Manifesto produzido pelo hash_files dentro da própria raiz de dados.

**Como é feito:** Gerar manifesto real; executar verificador real sem report-file em --restart e --resume.

**Condições de saída e aprovação:** Geração e verificações retornam 0; relatório padrão informa zero arquivos ausentes no manifesto.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_default_report_and_generation_artifacts_are_not_extras -v
```

<a id="fixityfunctionaltests-test_malformed_and_nonrelative_manifest_preserve_report"></a>

## `FixityFunctionalTests.test_malformed_and_nonrelative_manifest_preserve_report`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_malformed_and_nonrelative_manifest_preserve_report`.

**Código:** [test_fixity_lifecycle.py, linha 125](../../tests/test_fixity_lifecycle.py#L125).

**Objetivo:** Rejeitar manifesto malformado, caminhos inválidos e repetição.

**Condições de entrada:** Relatório anterior existente.

**Como é feito:** Repetir CLI com linha invalid, caminho ../outside, C:/outside, /outside e duas entradas a.txt.

**Condições de saída e aprovação:** Cada subprocesso retorna 2 e mantém o relatório anterior intacto.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_malformed_and_nonrelative_manifest_preserve_report -v
```

<a id="fixityfunctionaltests-test_report_cannot_overwrite_manifest_or_source"></a>

## `FixityFunctionalTests.test_report_cannot_overwrite_manifest_or_source`

**Identificador:** `test_fixity_lifecycle.FixityFunctionalTests.test_report_cannot_overwrite_manifest_or_source`.

**Código:** [test_fixity_lifecycle.py, linha 134](../../tests/test_fixity_lifecycle.py#L134).

**Objetivo:** Impedir que o relatório sobrescreva manifesto ou arquivo de origem.

**Condições de entrada:** Manifesto e a.txt existentes; conteúdo de cada alvo capturado antes da execução.

**Como é feito:** Usar cada alvo como --report-file em subprocesso.

**Condições de saída e aprovação:** Ambos retornam 2 e os bytes dos alvos permanecem iguais aos capturados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityFunctionalTests.test_report_cannot_overwrite_manifest_or_source -v
```

<a id="fixitylifecycletests-test_pause_and_resume_same_process"></a>

## `FixityLifecycleTests.test_pause_and_resume_same_process`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_pause_and_resume_same_process`.

**Código:** [test_fixity_lifecycle.py, linha 217](../../tests/test_fixity_lifecycle.py#L217).

**Objetivo:** Pausar e retomar o processo de fixidez.

**Condições de entrada:** Dois arquivos a/b íntegros, um hash salvo, b bloqueado e relatório anterior.

**Como é feito:** Iniciar, guardar processo, pausar e liberar barreira; aguardar 0,2 s; retomar e finalizar.

**Condições de saída e aprovação:** Durante pausa há um hash salvo e estado paused; final done, dois íntegros, zero corrompidos e processo original com retorno 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_pause_and_resume_same_process -v
```

<a id="fixitylifecycletests-test_stop_requires_restart_and_rechecks_files"></a>

## `FixityLifecycleTests.test_stop_requires_restart_and_rechecks_files`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_stop_requires_restart_and_rechecks_files`.

**Código:** [test_fixity_lifecycle.py, linha 229](../../tests/test_fixity_lifecycle.py#L229).

**Objetivo:** Exigir Reiniciar para verificação de fixidez após parada.

**Condições de entrada:** Verificação bloqueada após persistir a.txt.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Parar, conferir relatório anterior; reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado; reinício conclui com manifesto/relatório correto; a.txt e b.txt têm duas tentativas cada, sem reutilização do cache pelo Worker.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_stop_requires_restart_and_rechecks_files -v
```

<a id="fixitylifecycletests-test_restart_paused_job_rechecks_all_files"></a>

## `FixityLifecycleTests.test_restart_paused_job_rechecks_all_files`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_restart_paused_job_rechecks_all_files`.

**Código:** [test_fixity_lifecycle.py, linha 241](../../tests/test_fixity_lifecycle.py#L241).

**Objetivo:** Reverificar desde o início ao reiniciar job pausado.

**Condições de entrada:** Job bloqueado com resultado de a.txt salvo.

**Como é feito:** Pausar, restart e liberar barreira.

**Condições de saída e aprovação:** done, dois íntegros e duas tentativas de a.txt.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_restart_paused_job_rechecks_all_files -v
```

<a id="fixitylifecycletests-test_file_changed_while_paused_is_checked_again"></a>

## `FixityLifecycleTests.test_file_changed_while_paused_is_checked_again`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_file_changed_while_paused_is_checked_again`.

**Código:** [test_fixity_lifecycle.py, linha 248](../../tests/test_fixity_lifecycle.py#L248).

**Objetivo:** Detectar arquivo alterado enquanto o processo está pausado.

**Condições de entrada:** Job bloqueado após verificar a.txt=a.

**Como é feito:** Pausar, gravar c em a.txt, retomar e liberar barreira.

**Condições de saída e aprovação:** done com divergência; um íntegro e um corrompido; a.txt verificado duas vezes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_file_changed_while_paused_is_checked_again -v
```

<a id="fixitylifecycletests-test_restart_stopped_job_rechecks_changed_file"></a>

## `FixityLifecycleTests.test_restart_stopped_job_rechecks_changed_file`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_restart_stopped_job_rechecks_changed_file`.

**Código:** [test_fixity_lifecycle.py, linha 256](../../tests/test_fixity_lifecycle.py#L256).

**Objetivo:** Reavaliar dados alterados ao reiniciar verificação de fixidez parada.

**Condições de entrada:** Verificação parada com relatório anterior preservado.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Alterar a.txt de a para c; reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado; Reiniciar reavalia os arquivos alterados e conclui com cópias corretas ou relatório de divergência conforme o cenário. a.txt é novamente processado quando contado no teste.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_restart_stopped_job_rechecks_changed_file -v
```

<a id="fixitylifecycletests-test_restart_error_and_canceled_job"></a>

## `FixityLifecycleTests.test_restart_error_and_canceled_job`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_restart_error_and_canceled_job`.

**Código:** [test_fixity_lifecycle.py, linha 267](../../tests/test_fixity_lifecycle.py#L267).

**Objetivo:** Exigir Reiniciar para verificação de fixidez com erro ou cancelado.

**Condições de entrada:** Job interrompido com a.txt salvo no checkpoint.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Definir cada estado, reiniciar até running e parar; fazer reinicialização final.

**Condições de saída e aprovação:** Cada solicitação Retomar é recusada; Reiniciar permite novas execuções até conclusão. a.txt é tentado ao menos duas vezes; nenhum resultado parcial é publicado como completo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_restart_error_and_canceled_job -v
```

<a id="fixitylifecycletests-test_global_restart_rechecks_restarted_job"></a>

## `FixityLifecycleTests.test_global_restart_rechecks_restarted_job`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_global_restart_rechecks_restarted_job`.

**Código:** [test_fixity_lifecycle.py, linha 285](../../tests/test_fixity_lifecycle.py#L285).

**Objetivo:** Reexecutar verificação de fixidez com reinício individual seguido de reinício global.

**Condições de entrada:** Verificação parada e reinicialização até a segunda tentativa de b.txt.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Executar worker.restart e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado após parada; o reinício individual e o global recalculam a.txt, que é tentado três vezes ao todo; operação final conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_global_restart_rechecks_restarted_job -v
```

<a id="fixitylifecycletests-test_duplicate_report_rejected_by_ui_and_script"></a>

## `FixityLifecycleTests.test_duplicate_report_rejected_by_ui_and_script`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_duplicate_report_rejected_by_ui_and_script`.

**Código:** [test_fixity_lifecycle.py, linha 297](../../tests/test_fixity_lifecycle.py#L297).

**Objetivo:** Impedir verificações concorrentes para o mesmo relatório.

**Condições de entrada:** Job ativo detém a trava de relatório.

**Como é feito:** Reenfileirar pelo painel e invocar CLI direta; liberar o primeiro.

**Condições de saída e aprovação:** ValueError contendo ativo no painel; CLI retorna 2; relatório anterior preservado até conclusão do job original.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_duplicate_report_rejected_by_ui_and_script -v
```

<a id="fixitylifecycletests-test_panel_validates_inputs_without_enqueuing"></a>

## `FixityLifecycleTests.test_panel_validates_inputs_without_enqueuing`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_panel_validates_inputs_without_enqueuing`.

**Código:** [test_fixity_lifecycle.py, linha 305](../../tests/test_fixity_lifecycle.py#L305).

**Objetivo:** Bloquear entradas inválidas antes de enfileirar.

**Condições de entrada:** Payload vazio, limite de lista -1 ou relatório apontando para o manifesto.

**Como é feito:** Chamar _enqueue_verification para cada payload.

**Condições de saída e aprovação:** Todos lançam ValueError e lista de jobs continua vazia.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_panel_validates_inputs_without_enqueuing -v
```

<a id="fixitylifecycletests-test_only_worker_screen_manages_verification_job"></a>

## `FixityLifecycleTests.test_only_worker_screen_manages_verification_job`

**Identificador:** `test_fixity_lifecycle.FixityLifecycleTests.test_only_worker_screen_manages_verification_job`.

**Código:** [test_fixity_lifecycle.py, linha 312](../../tests/test_fixity_lifecycle.py#L312).

**Objetivo:** Centralizar os controles reais de fixidez na tela Worker.

**Condições de entrada:** Tk disponível, raiz/manifesto/relatório preenchidos e fila temporária.

**Como é feito:** Invocar Executar no painel; selecionar job no Worker; acionar Pausar, Retomar, Parar e Reiniciar aguardando habilitação dos botões. Os controles acionados são os cinco botões globais do topo; após Parar usa Reiniciar, pois Retomar se aplica ao Worker pausado.

**Condições de saída e aprovação:** Painel de fixidez sem botões de gestão, sem erro ao enfileirar; estados paused e stopped conferidos; done com dois íntegros ao final. SKIP se Tk falhar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -k FixityLifecycleTests.test_only_worker_screen_manages_verification_job -v
```
