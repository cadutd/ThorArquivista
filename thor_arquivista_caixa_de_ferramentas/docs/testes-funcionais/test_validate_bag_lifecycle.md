# Validação de pacotes BagIt

[Voltar ao catálogo](README.md)

Total: **23 testes**.

## Preparação e método comuns

BagValidationFunctionalTests gera pacote real com a/b, SHA-256 e tagmanifest; relatório padrão fica fora do pacote. snapshot() captura caminhos e bytes dos arquivos. BagValidationLifecycleTests usa relatório previous, JobStore/Worker reais e wrapper com attempts e barreira waiting/release em b; consulta tabela hashes no SQLite. finish(valid=True) espera done/VÁLIDO; valid=False espera error/INVÁLIDO.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -v
```

## Casos documentados

- [BagValidationFunctionalTests.test_valid_package_report_and_read_only_validation](#bagvalidationfunctionaltests-test_valid_package_report_and_read_only_validation)
- [BagValidationFunctionalTests.test_resume_reuses_all_completed_hashes_and_restart_rechecks](#bagvalidationfunctionaltests-test_resume_reuses_all_completed_hashes_and_restart_rechecks)
- [BagValidationFunctionalTests.test_payload_and_tag_corruption_and_missing_are_reported](#bagvalidationfunctionaltests-test_payload_and_tag_corruption_and_missing_are_reported)
- [BagValidationFunctionalTests.test_structure_and_extras_are_always_rechecked](#bagvalidationfunctionaltests-test_structure_and_extras_are_always_rechecked)
- [BagValidationFunctionalTests.test_manifest_changes_invalidate_checkpoint](#bagvalidationfunctionaltests-test_manifest_changes_invalidate_checkpoint)
- [BagValidationFunctionalTests.test_missing_and_access_error_are_not_reused](#bagvalidationfunctionaltests-test_missing_and_access_error_are_not_reused)
- [BagValidationFunctionalTests.test_report_failure_preserves_previous_report_and_cache](#bagvalidationfunctionaltests-test_report_failure_preserves_previous_report_and_cache)
- [BagValidationFunctionalTests.test_report_inside_package_is_rejected_without_modifying_package](#bagvalidationfunctionaltests-test_report_inside_package_is_rejected_without_modifying_package)
- [BagValidationFunctionalTests.test_incomplete_extra_scan_invalidates_result](#bagvalidationfunctionaltests-test_incomplete_extra_scan_invalidates_result)
- [BagValidationFunctionalTests.test_duplicate_manifest_entries_are_invalid](#bagvalidationfunctionaltests-test_duplicate_manifest_entries_are_invalid)
- [BagValidationFunctionalTests.test_algorithm_filter_and_unsupported_algorithm](#bagvalidationfunctionaltests-test_algorithm_filter_and_unsupported_algorithm)
- [BagValidationLifecycleTests.test_pause_and_resume_same_process](#bagvalidationlifecycletests-test_pause_and_resume_same_process)
- [BagValidationLifecycleTests.test_stop_requires_restart_and_revalidates_files](#bagvalidationlifecycletests-test_stop_requires_restart_and_revalidates_files)
- [BagValidationLifecycleTests.test_restart_paused_job_rechecks_everything](#bagvalidationlifecycletests-test_restart_paused_job_rechecks_everything)
- [BagValidationLifecycleTests.test_changed_file_while_paused_cannot_produce_valid_result](#bagvalidationlifecycletests-test_changed_file_while_paused_cannot_produce_valid_result)
- [BagValidationLifecycleTests.test_structure_changed_while_paused_is_rechecked_without_tagmanifest](#bagvalidationlifecycletests-test_structure_changed_while_paused_is_rechecked_without_tagmanifest)
- [BagValidationLifecycleTests.test_invalid_job_can_restart_after_repair](#bagvalidationlifecycletests-test_invalid_job_can_restart_after_repair)
- [BagValidationLifecycleTests.test_error_and_canceled_jobs_restart](#bagvalidationlifecycletests-test_error_and_canceled_jobs_restart)
- [BagValidationLifecycleTests.test_global_restart_rechecks_restarted_validation](#bagvalidationlifecycletests-test_global_restart_rechecks_restarted_validation)
- [BagValidationLifecycleTests.test_duplicate_report_rejected_by_ui_and_script](#bagvalidationlifecycletests-test_duplicate_report_rejected_by_ui_and_script)
- [BagValidationLifecycleTests.test_pending_job_can_be_stopped_and_restarted](#bagvalidationlifecycletests-test_pending_job_can_be_stopped_and_restarted)
- [BagValidationLifecycleTests.test_panel_rejects_invalid_inputs](#bagvalidationlifecycletests-test_panel_rejects_invalid_inputs)
- [BagValidationLifecycleTests.test_actual_validation_screen_only_enqueues_and_worker_manages_job](#bagvalidationlifecycletests-test_actual_validation_screen_only_enqueues_and_worker_manages_job)

<a id="bagvalidationfunctionaltests-test_valid_package_report_and_read_only_validation"></a>

## `BagValidationFunctionalTests.test_valid_package_report_and_read_only_validation`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_valid_package_report_and_read_only_validation`.

**Código:** [test_validate_bag_lifecycle.py, linha 54](../../tests/test_validate_bag_lifecycle.py#L54).

**Objetivo:** Validar pacote íntegro sem modificar seus dados.

**Condições de entrada:** BagIt real com a/b e tagmanifest; snapshot dos arquivos do pacote.

**Como é feito:** Executar CLI, inspecionar stdout e comparar snapshot final.

**Condições de saída e aprovação:** Retorno 0, VÁLIDO, dois payloads e três tags íntegros, relatório criado fora do pacote e bytes do pacote inalterados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_valid_package_report_and_read_only_validation -v
```

<a id="bagvalidationfunctionaltests-test_resume_reuses_all_completed_hashes_and_restart_rechecks"></a>

## `BagValidationFunctionalTests.test_resume_reuses_all_completed_hashes_and_restart_rechecks`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_resume_reuses_all_completed_hashes_and_restart_rechecks`.

**Código:** [test_validate_bag_lifecycle.py, linha 63](../../tests/test_validate_bag_lifecycle.py#L63).

**Objetivo:** Reutilizar cinco verificações na retomada e nenhuma no reinício.

**Condições de entrada:** Pacote da fixture e validação inicial concluída.

**Como é feito:** Executar --resume e --restart e ler stdout.

**Condições de saída e aprovação:** Retorno 0; cinco verificações reutilizadas em resume e zero em restart.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_resume_reuses_all_completed_hashes_and_restart_rechecks -v
```

<a id="bagvalidationfunctionaltests-test_payload_and_tag_corruption_and_missing_are_reported"></a>

## `BagValidationFunctionalTests.test_payload_and_tag_corruption_and_missing_are_reported`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_payload_and_tag_corruption_and_missing_are_reported`.

**Código:** [test_validate_bag_lifecycle.py, linha 68](../../tests/test_validate_bag_lifecycle.py#L68).

**Objetivo:** Identificar corrupção e ausência em payload e tags.

**Condições de entrada:** Snapshot do pacote válido.

**Como é feito:** Em subtestes, corromper a, remover b, corromper bag-info e remover bag-info; validar com --resume e restaurar snapshot após cada caso.

**Condições de saída e aprovação:** Todas as validações retornam 2; relatório contém MISMATCH do alvo corrompido ou contagem de um payload/tag ausente.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_payload_and_tag_corruption_and_missing_are_reported -v
```

<a id="bagvalidationfunctionaltests-test_structure_and_extras_are_always_rechecked"></a>

## `BagValidationFunctionalTests.test_structure_and_extras_are_always_rechecked`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_structure_and_extras_are_always_rechecked`.

**Código:** [test_validate_bag_lifecycle.py, linha 83](../../tests/test_validate_bag_lifecycle.py#L83).

**Objetivo:** Refazer conferência de estrutura e extras mesmo com checkpoint.

**Condições de entrada:** Validação concluída, conteúdo de bagit.txt guardado.

**Como é feito:** Adicionar data/extra.txt, remover bagit.txt e retomar; depois reparar ambos e retomar novamente.

**Condições de saída e aprovação:** Primeira retomada retorna 2 e lista bagit.txt ausente e extra; após reparo retorna 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_structure_and_extras_are_always_rechecked -v
```

<a id="bagvalidationfunctionaltests-test_manifest_changes_invalidate_checkpoint"></a>

## `BagValidationFunctionalTests.test_manifest_changes_invalidate_checkpoint`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_manifest_changes_invalidate_checkpoint`.

**Código:** [test_validate_bag_lifecycle.py, linha 96](../../tests/test_validate_bag_lifecycle.py#L96).

**Objetivo:** Invalidar hashes em cache após alteração do manifesto.

**Condições de entrada:** Validação inicial concluída.

**Como é feito:** Trocar no manifesto hash de a por hash de z; executar --resume.

**Condições de saída e aprovação:** Retorno 2, zero verificações reutilizadas e MISMATCH de data/a.txt.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_manifest_changes_invalidate_checkpoint -v
```

<a id="bagvalidationfunctionaltests-test_missing_and_access_error_are_not_reused"></a>

## `BagValidationFunctionalTests.test_missing_and_access_error_are_not_reused`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_missing_and_access_error_are_not_reused`.

**Código:** [test_validate_bag_lifecycle.py, linha 105](../../tests/test_validate_bag_lifecycle.py#L105).

**Objetivo:** Não reutilizar resultados de ausência ou acesso negado.

**Condições de entrada:** data/b removido; digest de a simula PermissionError.

**Como é feito:** Chamar main, retirar simulação, restaurar b e executar --resume.

**Condições de saída e aprovação:** Primeira chamada retorna 2; retomada retorna 0 e reutiliza apenas três resultados de tags, reavaliando os dois payloads.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_missing_and_access_error_are_not_reused -v
```

<a id="bagvalidationfunctionaltests-test_report_failure_preserves_previous_report_and_cache"></a>

## `BagValidationFunctionalTests.test_report_failure_preserves_previous_report_and_cache`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_report_failure_preserves_previous_report_and_cache`.

**Código:** [test_validate_bag_lifecycle.py, linha 118](../../tests/test_validate_bag_lifecycle.py#L118).

**Objetivo:** Preservar relatório e cache quando a publicação falha.

**Condições de entrada:** Relatório contendo previous e pacote válido.

**Como é feito:** Simular OSError em os.fsync durante main; depois executar CLI --resume.

**Condições de saída e aprovação:** Falha inicial retorna 3 e mantém previous; retomada retorna 0 e reutiliza cinco verificações.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_report_failure_preserves_previous_report_and_cache -v
```

<a id="bagvalidationfunctionaltests-test_report_inside_package_is_rejected_without_modifying_package"></a>

## `BagValidationFunctionalTests.test_report_inside_package_is_rejected_without_modifying_package`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_report_inside_package_is_rejected_without_modifying_package`.

**Código:** [test_validate_bag_lifecycle.py, linha 126](../../tests/test_validate_bag_lifecycle.py#L126).

**Objetivo:** Rejeitar relatório dentro do próprio pacote.

**Condições de entrada:** Pacote válido e snapshot de bytes inicial.

**Como é feito:** Executar CLI com --report-file apontando para data/report.txt.

**Condições de saída e aprovação:** Retorno 3 e snapshot final idêntico ao inicial.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_report_inside_package_is_rejected_without_modifying_package -v
```

<a id="bagvalidationfunctionaltests-test_incomplete_extra_scan_invalidates_result"></a>

## `BagValidationFunctionalTests.test_incomplete_extra_scan_invalidates_result`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_incomplete_extra_scan_invalidates_result`.

**Código:** [test_validate_bag_lifecycle.py, linha 131](../../tests/test_validate_bag_lifecycle.py#L131).

**Objetivo:** Invalidar resultado quando não é possível completar a busca de extras.

**Condições de entrada:** Pacote válido; enumeração iter_data_files simula PermissionError.

**Como é feito:** Chamar main capturando stdout.

**Condições de saída e aprovação:** Retorno 2 e texto Busca de extras incompleta.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_incomplete_extra_scan_invalidates_result -v
```

<a id="bagvalidationfunctionaltests-test_duplicate_manifest_entries_are_invalid"></a>

## `BagValidationFunctionalTests.test_duplicate_manifest_entries_are_invalid`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_duplicate_manifest_entries_are_invalid`.

**Código:** [test_validate_bag_lifecycle.py, linha 137](../../tests/test_validate_bag_lifecycle.py#L137).

**Objetivo:** Rejeitar entradas duplicadas no manifesto.

**Condições de entrada:** Manifesto de payload do pacote válido.

**Como é feito:** Acrescentar ao manifesto uma repetição da primeira linha e executar CLI.

**Condições de saída e aprovação:** Retorno 2 e mensagem caminho repetido.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_duplicate_manifest_entries_are_invalid -v
```

<a id="bagvalidationfunctionaltests-test_algorithm_filter_and_unsupported_algorithm"></a>

## `BagValidationFunctionalTests.test_algorithm_filter_and_unsupported_algorithm`

**Identificador:** `test_validate_bag_lifecycle.BagValidationFunctionalTests.test_algorithm_filter_and_unsupported_algorithm`.

**Código:** [test_validate_bag_lifecycle.py, linha 142](../../tests/test_validate_bag_lifecycle.py#L142).

**Objetivo:** Respeitar filtro de algoritmo e informar manifesto ausente.

**Condições de entrada:** Pacote possui manifesto SHA-256, sem manifesto SHA-512.

**Como é feito:** Executar CLI --algo sha256 e depois --algo sha512.

**Condições de saída e aprovação:** SHA-256 retorna 0; SHA-512 retorna 2 com manifesto de payload ausente. O teste não usa algoritmo desconhecido, apesar do nome do método.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationFunctionalTests.test_algorithm_filter_and_unsupported_algorithm -v
```

<a id="bagvalidationlifecycletests-test_pause_and_resume_same_process"></a>

## `BagValidationLifecycleTests.test_pause_and_resume_same_process`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_pause_and_resume_same_process`.

**Código:** [test_validate_bag_lifecycle.py, linha 213](../../tests/test_validate_bag_lifecycle.py#L213).

**Objetivo:** Pausar e retomar validação sem modificar o pacote.

**Condições de entrada:** Snapshot do pacote; a salvo no checkpoint e b bloqueado.

**Como é feito:** Guardar processo, pausar, liberar barreira e aguardar 0,2 s; retomar e concluir.

**Condições de saída e aprovação:** Durante pausa um hash salvo e estado paused; final done, VÁLIDO, processo original com código 0 e snapshot inalterado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_pause_and_resume_same_process -v
```

<a id="bagvalidationlifecycletests-test_stop_requires_restart_and_revalidates_files"></a>

## `BagValidationLifecycleTests.test_stop_requires_restart_and_revalidates_files`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_stop_requires_restart_and_revalidates_files`.

**Código:** [test_validate_bag_lifecycle.py, linha 227](../../tests/test_validate_bag_lifecycle.py#L227).

**Objetivo:** Exigir Reiniciar para validação BagIt após parada.

**Condições de entrada:** a salvo, b bloqueado e relatório previous.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Parar e confirmar preservação do relatório; reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado e reinício publica validação correta. O arquivo a.txt é revalidado duas vezes no cenário com execução anterior; job parado ainda pendente começa do início.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_stop_requires_restart_and_revalidates_files -v
```

<a id="bagvalidationlifecycletests-test_restart_paused_job_rechecks_everything"></a>

## `BagValidationLifecycleTests.test_restart_paused_job_rechecks_everything`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_restart_paused_job_rechecks_everything`.

**Código:** [test_validate_bag_lifecycle.py, linha 237](../../tests/test_validate_bag_lifecycle.py#L237).

**Objetivo:** Reverificar tudo ao reiniciar validação pausada.

**Condições de entrada:** Job bloqueado com a salvo.

**Como é feito:** Pausar, restart e liberar barreira.

**Condições de saída e aprovação:** done, VÁLIDO e duas tentativas de a.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_restart_paused_job_rechecks_everything -v
```

<a id="bagvalidationlifecycletests-test_changed_file_while_paused_cannot_produce_valid_result"></a>

## `BagValidationLifecycleTests.test_changed_file_while_paused_cannot_produce_valid_result`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_changed_file_while_paused_cannot_produce_valid_result`.

**Código:** [test_validate_bag_lifecycle.py, linha 244](../../tests/test_validate_bag_lifecycle.py#L244).

**Objetivo:** Impedir validação positiva de arquivo alterado durante pausa.

**Condições de entrada:** a já verificado no job bloqueado.

**Como é feito:** Pausar, gravar c em data/a.txt, retomar e liberar barreira.

**Condições de saída e aprovação:** Job error, relatório INVÁLIDO e a lido duas vezes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_changed_file_while_paused_cannot_produce_valid_result -v
```

<a id="bagvalidationlifecycletests-test_structure_changed_while_paused_is_rechecked_without_tagmanifest"></a>

## `BagValidationLifecycleTests.test_structure_changed_while_paused_is_rechecked_without_tagmanifest`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_structure_changed_while_paused_is_rechecked_without_tagmanifest`.

**Código:** [test_validate_bag_lifecycle.py, linha 252](../../tests/test_validate_bag_lifecycle.py#L252).

**Objetivo:** Reavaliar cabeçalho alterado durante pausa mesmo sem tagmanifest.

**Condições de entrada:** Remover tagmanifest antes de iniciar; validação bloqueada em b.

**Como é feito:** Pausar, gravar invalid header em bagit.txt, retomar e liberar barreira.

**Condições de saída e aprovação:** Job error, relatório INVÁLIDO com bagit.txt sem BagIt-Version.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_structure_changed_while_paused_is_rechecked_without_tagmanifest -v
```

<a id="bagvalidationlifecycletests-test_invalid_job_can_restart_after_repair"></a>

## `BagValidationLifecycleTests.test_invalid_job_can_restart_after_repair`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_invalid_job_can_restart_after_repair`.

**Código:** [test_validate_bag_lifecycle.py, linha 261](../../tests/test_validate_bag_lifecycle.py#L261).

**Objetivo:** Reiniciar validação inválida após reparo do payload.

**Condições de entrada:** Job parado após a confirmado.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Corromper a, reiniciar e concluir inválido; restaurar a e reiniciar novamente.

**Condições de saída e aprovação:** Retomar é recusado tanto em stopped quanto em error; primeiro reinício publica INVÁLIDO, reparo seguido de novo reinício publica VÁLIDO.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_invalid_job_can_restart_after_repair -v
```

<a id="bagvalidationlifecycletests-test_error_and_canceled_jobs_restart"></a>

## `BagValidationLifecycleTests.test_error_and_canceled_jobs_restart`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_error_and_canceled_jobs_restart`.

**Código:** [test_validate_bag_lifecycle.py, linha 276](../../tests/test_validate_bag_lifecycle.py#L276).

**Objetivo:** Exigir Reiniciar para validação BagIt com erro ou cancelado.

**Condições de entrada:** Job parado, com a salvo.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Alternar cada estado, reiniciar até running e parar; concluir com nova reinicialização.

**Condições de saída e aprovação:** Cada solicitação Retomar é recusada; Reiniciar permite novas execuções até conclusão. a.txt é tentado ao menos duas vezes; nenhum resultado parcial é publicado como completo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_error_and_canceled_jobs_restart -v
```

<a id="bagvalidationlifecycletests-test_global_restart_rechecks_restarted_validation"></a>

## `BagValidationLifecycleTests.test_global_restart_rechecks_restarted_validation`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_global_restart_rechecks_restarted_validation`.

**Código:** [test_validate_bag_lifecycle.py, linha 293](../../tests/test_validate_bag_lifecycle.py#L293).

**Objetivo:** Reexecutar validação BagIt com reinício individual seguido de reinício global.

**Condições de entrada:** Job parado e reiniciado até segunda tentativa de b.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Chamar worker.restart e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado após parada; o reinício individual e o global recalculam a.txt, que é tentado três vezes ao todo; operação final conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_global_restart_rechecks_restarted_validation -v
```

<a id="bagvalidationlifecycletests-test_duplicate_report_rejected_by_ui_and_script"></a>

## `BagValidationLifecycleTests.test_duplicate_report_rejected_by_ui_and_script`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_duplicate_report_rejected_by_ui_and_script`.

**Código:** [test_validate_bag_lifecycle.py, linha 305](../../tests/test_validate_bag_lifecycle.py#L305).

**Objetivo:** Bloquear relatório de validação concorrente.

**Condições de entrada:** Primeiro job ativo com trava.

**Como é feito:** Tentar enfileirar novamente e invocar CLI --restart; depois concluir o primeiro.

**Condições de saída e aprovação:** ValueError contendo ativo no painel; CLI retorna 3; job original termina done/VÁLIDO.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_duplicate_report_rejected_by_ui_and_script -v
```

<a id="bagvalidationlifecycletests-test_pending_job_can_be_stopped_and_restarted"></a>

## `BagValidationLifecycleTests.test_pending_job_can_be_stopped_and_restarted`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_pending_job_can_be_stopped_and_restarted`.

**Código:** [test_validate_bag_lifecycle.py, linha 312](../../tests/test_validate_bag_lifecycle.py#L312).

**Objetivo:** Exigir Reiniciar para validação BagIt após parada.

**Condições de entrada:** Job enfileirado sem Worker iniciado; relatório previous existente.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Solicitar stop, conferir que barreira nunca foi atingida e depois restart; liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado e reinício publica validação correta. O arquivo a.txt é revalidado duas vezes no cenário com execução anterior; job parado ainda pendente começa do início.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_pending_job_can_be_stopped_and_restarted -v
```

<a id="bagvalidationlifecycletests-test_panel_rejects_invalid_inputs"></a>

## `BagValidationLifecycleTests.test_panel_rejects_invalid_inputs`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_panel_rejects_invalid_inputs`.

**Código:** [test_validate_bag_lifecycle.py, linha 322](../../tests/test_validate_bag_lifecycle.py#L322).

**Objetivo:** Rejeitar parâmetros inválidos do painel sem enfileirar.

**Condições de entrada:** Payload vazio, algoritmo bad ou report_file dentro do pacote.

**Como é feito:** Chamar _enqueue_validation para cada caso.

**Condições de saída e aprovação:** Todos lançam ValueError e fila permanece vazia.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_panel_rejects_invalid_inputs -v
```

<a id="bagvalidationlifecycletests-test_actual_validation_screen_only_enqueues_and_worker_manages_job"></a>

## `BagValidationLifecycleTests.test_actual_validation_screen_only_enqueues_and_worker_manages_job`

**Identificador:** `test_validate_bag_lifecycle.BagValidationLifecycleTests.test_actual_validation_screen_only_enqueues_and_worker_manages_job`.

**Código:** [test_validate_bag_lifecycle.py, linha 329](../../tests/test_validate_bag_lifecycle.py#L329).

**Objetivo:** Enfileirar validação pela tela e gerir por botões reais do Worker.

**Condições de entrada:** Tk disponível, caminho do BagIt preenchido e fixture de Worker.

**Como é feito:** Invocar Executar; selecionar job no Worker; acionar Pausar, Retomar, Parar e Reiniciar. Os controles acionados são os cinco botões globais do topo; após Parar usa Reiniciar, pois Retomar se aplica ao Worker pausado.

**Condições de saída e aprovação:** Painel de validação sem controles de gestão e sem erro de enfileiramento; estado paused conferido; done/VÁLIDO ao final. SKIP se Tk não inicializar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -k BagValidationLifecycleTests.test_actual_validation_screen_only_enqueues_and_worker_manages_job -v
```
