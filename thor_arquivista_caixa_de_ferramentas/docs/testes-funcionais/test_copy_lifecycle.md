# Cópia validada

[Voltar ao catálogo](README.md)

Total: **22 testes**.

## Preparação e método comuns

CopyFunctionalTests cria source/a.txt=a, source/b.txt=b e dois destinos isolados. assert_copies() compara cada arquivo atual da origem com cada destino e confere o SHA-256 de todas as entradas dos manifestos de controle. CopyLifecycleTests usa Worker real e barreira waiting/release na leitura de b, confirmando uma cópia salva por destino no SQLite antes de operar controles. Interface real apenas no teste actual_copy_screen.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -v
```

## Casos documentados

- [CopyFunctionalTests.test_multiple_destinations_unicode_hidden_and_empty_directories](#copyfunctionaltests-test_multiple_destinations_unicode_hidden_and_empty_directories)
- [CopyFunctionalTests.test_resume_reuses_files_and_restart_copies_again](#copyfunctionaltests-test_resume_reuses_files_and_restart_copies_again)
- [CopyFunctionalTests.test_resume_rechecks_source_and_repairs_changed_destination](#copyfunctionaltests-test_resume_rechecks_source_and_repairs_changed_destination)
- [CopyFunctionalTests.test_existing_manifest_in_source_is_copied_without_collision](#copyfunctionaltests-test_existing_manifest_in_source_is_copied_without_collision)
- [CopyFunctionalTests.test_extra_destination_files_and_deleted_source_files_are_preserved](#copyfunctionaltests-test_extra_destination_files_and_deleted_source_files_are_preserved)
- [CopyFunctionalTests.test_overlap_and_invalid_source_are_rejected_before_creating_destinations](#copyfunctionaltests-test_overlap_and_invalid_source_are_rejected_before_creating_destinations)
- [CopyFunctionalTests.test_duplicate_destinations_are_deduplicated](#copyfunctionaltests-test_duplicate_destinations_are_deduplicated)
- [CopyFunctionalTests.test_partial_copy_failure_preserves_old_file_and_resume_cleans_temporary](#copyfunctionaltests-test_partial_copy_failure_preserves_old_file_and_resume_cleans_temporary)
- [CopyFunctionalTests.test_wrong_bytes_fail_hash_check_without_replacing_old_file](#copyfunctionaltests-test_wrong_bytes_fail_hash_check_without_replacing_old_file)
- [CopyFunctionalTests.test_checkpoint_is_independent_for_each_destination](#copyfunctionaltests-test_checkpoint_is_independent_for_each_destination)
- [CopyFunctionalTests.test_manifest_and_report_are_preserved_if_source_changes_mid_copy](#copyfunctionaltests-test_manifest_and_report_are_preserved_if_source_changes_mid_copy)
- [CopyFunctionalTests.test_unrecognized_control_directory_is_preserved](#copyfunctionaltests-test_unrecognized_control_directory_is_preserved)
- [CopyFunctionalTests.test_readonly_files_can_be_copied_restarted_and_recovered](#copyfunctionaltests-test_readonly_files_can_be_copied_restarted_and_recovered)
- [CopyLifecycleTests.test_pause_resume_same_process](#copylifecycletests-test_pause_resume_same_process)
- [CopyLifecycleTests.test_stop_requires_restart_and_copies_again](#copylifecycletests-test_stop_requires_restart_and_copies_again)
- [CopyLifecycleTests.test_restart_paused_job_copies_again](#copylifecycletests-test_restart_paused_job_copies_again)
- [CopyLifecycleTests.test_restart_detects_modified_source_and_destination](#copylifecycletests-test_restart_detects_modified_source_and_destination)
- [CopyLifecycleTests.test_error_and_canceled_jobs_restart](#copylifecycletests-test_error_and_canceled_jobs_restart)
- [CopyLifecycleTests.test_global_restart_repeats_individual_copy_restart](#copylifecycletests-test_global_restart_repeats_individual_copy_restart)
- [CopyLifecycleTests.test_duplicate_paths_rejected_by_ui_and_script_lock](#copylifecycletests-test_duplicate_paths_rejected_by_ui_and_script_lock)
- [CopyLifecycleTests.test_invalid_form_does_not_enqueue](#copylifecycletests-test_invalid_form_does_not_enqueue)
- [CopyLifecycleTests.test_actual_copy_screen_only_enqueues_and_worker_controls](#copylifecycletests-test_actual_copy_screen_only_enqueues_and_worker_controls)

<a id="copyfunctionaltests-test_multiple_destinations_unicode_hidden_and_empty_directories"></a>

## `CopyFunctionalTests.test_multiple_destinations_unicode_hidden_and_empty_directories`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_multiple_destinations_unicode_hidden_and_empty_directories`.

**Código:** [test_copy_lifecycle.py, linha 60](../../tests/test_copy_lifecycle.py#L60).

**Objetivo:** Copiar vários destinos incluindo Unicode, ocultos e diretórios vazios.

**Condições de entrada:** Dois destinos; a/b, sub/ação com espaços.txt, .hidden e pasta empty na origem.

**Como é feito:** Executar CLI real, comparar bytes e conferir hashes do manifesto de controle em cada destino.

**Condições de saída e aprovação:** Retorno 0; arquivos iguais à origem, diretório vazio presente e relatórios com Resultado: CONCLUÍDO em ambos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_multiple_destinations_unicode_hidden_and_empty_directories -v
```

<a id="copyfunctionaltests-test_resume_reuses_files_and_restart_copies_again"></a>

## `CopyFunctionalTests.test_resume_reuses_files_and_restart_copies_again`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_resume_reuses_files_and_restart_copies_again`.

**Código:** [test_copy_lifecycle.py, linha 71](../../tests/test_copy_lifecycle.py#L71).

**Objetivo:** Reutilizar arquivos na retomada e recopiá-los no reinício.

**Condições de entrada:** Cópia inicial concluída em dois destinos; inode de a.txt capturado.

**Como é feito:** Executar --resume e depois --restart.

**Condições de saída e aprovação:** Resume informa duas cópias reutilizadas em cada destino e preserva inode; restart informa zero reutilizações em cada destino.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_resume_reuses_files_and_restart_copies_again -v
```

<a id="copyfunctionaltests-test_resume_rechecks_source_and_repairs_changed_destination"></a>

## `CopyFunctionalTests.test_resume_rechecks_source_and_repairs_changed_destination`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_resume_rechecks_source_and_repairs_changed_destination`.

**Código:** [test_copy_lifecycle.py, linha 79](../../tests/test_copy_lifecycle.py#L79).

**Objetivo:** Reparar destino e atualizar origem alterados ao retomar.

**Condições de entrada:** Cópia inicial; a.txt da origem alterado e b.txt do segundo destino danificado.

**Como é feito:** Executar --resume e comparar todas as cópias e hashes.

**Condições de saída e aprovação:** Retorno 0; log contém reutilizações 1 e 0; bytes e manifestos corretos nos dois destinos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_resume_rechecks_source_and_repairs_changed_destination -v
```

<a id="copyfunctionaltests-test_existing_manifest_in_source_is_copied_without_collision"></a>

## `CopyFunctionalTests.test_existing_manifest_in_source_is_copied_without_collision`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_existing_manifest_in_source_is_copied_without_collision`.

**Código:** [test_copy_lifecycle.py, linha 88](../../tests/test_copy_lifecycle.py#L88).

**Objetivo:** Copiar manifesto já pertencente à origem sem colisão de controle.

**Condições de entrada:** Origem também contém manifest-sha256.txt=source manifest.

**Como é feito:** Executar CLI; conferir cópias e manifesto de controle separado.

**Condições de saída e aprovação:** Retorno 0; manifesto original copiado com bytes intactos para ambos os destinos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_existing_manifest_in_source_is_copied_without_collision -v
```

<a id="copyfunctionaltests-test_extra_destination_files_and_deleted_source_files_are_preserved"></a>

## `CopyFunctionalTests.test_extra_destination_files_and_deleted_source_files_are_preserved`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_extra_destination_files_and_deleted_source_files_are_preserved`.

**Código:** [test_copy_lifecycle.py, linha 95](../../tests/test_copy_lifecycle.py#L95).

**Objetivo:** Preservar extras do destino e arquivos removidos da origem.

**Condições de entrada:** Cópia concluída; b removido da origem e important.txt=keep adicionado a cada destino.

**Como é feito:** Executar --resume e inspecionar destinos e relatórios.

**Condições de saída e aprovação:** b original e important preservados; cada relatório informa dois extras preservados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_extra_destination_files_and_deleted_source_files_are_preserved -v
```

<a id="copyfunctionaltests-test_overlap_and_invalid_source_are_rejected_before_creating_destinations"></a>

## `CopyFunctionalTests.test_overlap_and_invalid_source_are_rejected_before_creating_destinations`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_overlap_and_invalid_source_are_rejected_before_creating_destinations`.

**Código:** [test_copy_lifecycle.py, linha 106](../../tests/test_copy_lifecycle.py#L106).

**Objetivo:** Rejeitar caminhos sobrepostos e origem inexistente antes de criar destinos.

**Condições de entrada:** Destinos dentro da origem, ancestral da origem ou aninhados entre si; cenário adicional de origem missing.

**Como é feito:** Chamar replicate para cada conjunto inválido.

**Condições de saída e aprovação:** ValueError em todos; inside, same e primeiro destino do cenário missing não são criados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_overlap_and_invalid_source_are_rejected_before_creating_destinations -v
```

<a id="copyfunctionaltests-test_duplicate_destinations_are_deduplicated"></a>

## `CopyFunctionalTests.test_duplicate_destinations_are_deduplicated`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_duplicate_destinations_are_deduplicated`.

**Código:** [test_copy_lifecycle.py, linha 117](../../tests/test_copy_lifecycle.py#L117).

**Objetivo:** Eliminar destinos repetidos da execução.

**Condições de entrada:** Lista de destinos contém primeiro destino duas vezes.

**Como é feito:** Executar CLI e contar ocorrências de Destino: no stdout.

**Condições de saída e aprovação:** Retorno 0 e apenas duas ocorrências, correspondentes aos dois destinos distintos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_duplicate_destinations_are_deduplicated -v
```

<a id="copyfunctionaltests-test_partial_copy_failure_preserves_old_file_and_resume_cleans_temporary"></a>

## `CopyFunctionalTests.test_partial_copy_failure_preserves_old_file_and_resume_cleans_temporary`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_partial_copy_failure_preserves_old_file_and_resume_cleans_temporary`.

**Código:** [test_copy_lifecycle.py, linha 122](../../tests/test_copy_lifecycle.py#L122).

**Objetivo:** Preservar arquivo anterior após cópia parcial e limpar temporário na retomada.

**Condições de entrada:** Primeiro destino contém a.txt=old.

**Como é feito:** Simular copyfileobj gravando partial e lançando OSError; depois executar CLI --resume sem a falha.

**Condições de saída e aprovação:** Exceção inicial, a.txt permanece old e parcial existe; retomada corrige cópias e hashes e remove temporários .thor-copy-*.partial.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_partial_copy_failure_preserves_old_file_and_resume_cleans_temporary -v
```

<a id="copyfunctionaltests-test_wrong_bytes_fail_hash_check_without_replacing_old_file"></a>

## `CopyFunctionalTests.test_wrong_bytes_fail_hash_check_without_replacing_old_file`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_wrong_bytes_fail_hash_check_without_replacing_old_file`.

**Código:** [test_copy_lifecycle.py, linha 137](../../tests/test_copy_lifecycle.py#L137).

**Objetivo:** Rejeitar bytes incorretos antes de substituir arquivo anterior.

**Condições de entrada:** Primeiro destino contém a.txt=old.

**Como é feito:** Simular copyfileobj que grava wrong bytes sem lançar erro; chamar replicate.

**Condições de saída e aprovação:** RuntimeError contendo integridade; arquivo anterior mantém old.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_wrong_bytes_fail_hash_check_without_replacing_old_file -v
```

<a id="copyfunctionaltests-test_checkpoint_is_independent_for_each_destination"></a>

## `CopyFunctionalTests.test_checkpoint_is_independent_for_each_destination`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_checkpoint_is_independent_for_each_destination`.

**Código:** [test_copy_lifecycle.py, linha 147](../../tests/test_copy_lifecycle.py#L147).

**Objetivo:** Manter checkpoints independentes por destino.

**Condições de entrada:** Dois destinos; CopyCheckpoint.copy falha somente no segundo.

**Como é feito:** Executar replicate com falha; capturar inode de a no primeiro; retomar pela CLI.

**Condições de saída e aprovação:** Falha inicial levanta OSError; retomada preserva inode do primeiro destino e conclui cópias e hashes corretos nos dois.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_checkpoint_is_independent_for_each_destination -v
```

<a id="copyfunctionaltests-test_manifest_and_report_are_preserved_if_source_changes_mid_copy"></a>

## `CopyFunctionalTests.test_manifest_and_report_are_preserved_if_source_changes_mid_copy`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_manifest_and_report_are_preserved_if_source_changes_mid_copy`.

**Código:** [test_copy_lifecycle.py, linha 160](../../tests/test_copy_lifecycle.py#L160).

**Objetivo:** Preservar relatório anterior se a origem muda durante a cópia.

**Condições de entrada:** Cópias concluídas e bytes dos relatórios capturados.

**Como é feito:** Interceptar CopyCheckpoint.copy para adicionar new.txt na origem após copiar; repetir replicate com resume=True.

**Condições de saída e aprovação:** RuntimeError contendo origem mudou; bytes dos relatórios anteriores preservados. O método não compara diretamente os bytes dos manifestos apesar do nome.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_manifest_and_report_are_preserved_if_source_changes_mid_copy -v
```

<a id="copyfunctionaltests-test_unrecognized_control_directory_is_preserved"></a>

## `CopyFunctionalTests.test_unrecognized_control_directory_is_preserved`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_unrecognized_control_directory_is_preserved`.

**Código:** [test_copy_lifecycle.py, linha 173](../../tests/test_copy_lifecycle.py#L173).

**Objetivo:** Não reutilizar diretório de controle desconhecido.

**Condições de entrada:** Diretório de controle do primeiro destino já existe com important=keep.

**Como é feito:** Executar CLI sobre esse destino.

**Condições de saída e aprovação:** Retorno 2; sentinel intacto e destino de dados não criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_unrecognized_control_directory_is_preserved -v
```

<a id="copyfunctionaltests-test_readonly_files_can_be_copied_restarted_and_recovered"></a>

## `CopyFunctionalTests.test_readonly_files_can_be_copied_restarted_and_recovered`

**Identificador:** `test_copy_lifecycle.CopyFunctionalTests.test_readonly_files_can_be_copied_restarted_and_recovered`.

**Código:** [test_copy_lifecycle.py, linha 181](../../tests/test_copy_lifecycle.py#L181).

**Objetivo:** Copiar e recuperar arquivos somente leitura.

**Condições de entrada:** a.txt da origem sem bit de escrita.

**Como é feito:** Executar cópia e restart; depois simular erro em Path.replace antes de publicar e retomar pela CLI.

**Condições de saída e aprovação:** Cópias e hashes corretos, atributo de origem permanece somente leitura após restart; falha levanta OSError e retomada repara as cópias.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyFunctionalTests.test_readonly_files_can_be_copied_restarted_and_recovered -v
```

<a id="copylifecycletests-test_pause_resume_same_process"></a>

## `CopyLifecycleTests.test_pause_resume_same_process`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_pause_resume_same_process`.

**Código:** [test_copy_lifecycle.py, linha 261](../../tests/test_copy_lifecycle.py#L261).

**Objetivo:** Pausar e retomar processo real de cópia.

**Condições de entrada:** a confirmado nos dois checkpoints; b bloqueado na leitura de origem.

**Como é feito:** Guardar processo, pausar, liberar barreira e aguardar 0,2 s; retomar e finalizar.

**Condições de saída e aprovação:** Estado paused e b ainda inexistente no primeiro destino durante pausa; done, cópias corretas e processo original termina com 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_pause_resume_same_process -v
```

<a id="copylifecycletests-test_stop_requires_restart_and_copies_again"></a>

## `CopyLifecycleTests.test_stop_requires_restart_and_copies_again`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_stop_requires_restart_and_copies_again`.

**Código:** [test_copy_lifecycle.py, linha 273](../../tests/test_copy_lifecycle.py#L273).

**Objetivo:** Exigir Reiniciar para cópia após parada.

**Condições de entrada:** Job bloqueado e inode de a no primeiro destino capturado.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Parar, reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado; reinício confere todos os destinos. a.txt é copiado novamente, possui novo inode no primeiro destino e registra duas tentativas.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_stop_requires_restart_and_copies_again -v
```

<a id="copylifecycletests-test_restart_paused_job_copies_again"></a>

## `CopyLifecycleTests.test_restart_paused_job_copies_again`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_restart_paused_job_copies_again`.

**Código:** [test_copy_lifecycle.py, linha 285](../../tests/test_copy_lifecycle.py#L285).

**Objetivo:** Recopiar arquivos ao reiniciar job pausado.

**Condições de entrada:** Cópia bloqueada após confirmar a.

**Como é feito:** Pausar, restart e liberar barreira.

**Condições de saída e aprovação:** done, cópias corretas e duas tentativas de leitura de a.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_restart_paused_job_copies_again -v
```

<a id="copylifecycletests-test_restart_detects_modified_source_and_destination"></a>

## `CopyLifecycleTests.test_restart_detects_modified_source_and_destination`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_restart_detects_modified_source_and_destination`.

**Código:** [test_copy_lifecycle.py, linha 292](../../tests/test_copy_lifecycle.py#L292).

**Objetivo:** Exigir Reiniciar para cópia após parada.

**Condições de entrada:** Cópia parada; a na origem passa a changed e a no segundo destino a damaged.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado; reinício confere todos os destinos. a.txt é copiado novamente, possui novo inode no primeiro destino e registra duas tentativas.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_restart_detects_modified_source_and_destination -v
```

<a id="copylifecycletests-test_error_and_canceled_jobs_restart"></a>

## `CopyLifecycleTests.test_error_and_canceled_jobs_restart`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_error_and_canceled_jobs_restart`.

**Código:** [test_copy_lifecycle.py, linha 303](../../tests/test_copy_lifecycle.py#L303).

**Objetivo:** Exigir Reiniciar para cópia com erro ou cancelado.

**Condições de entrada:** Job parado com a confirmado em dois destinos.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Definir error/canceled, reiniciar até running e parar para cada estado; reiniciar definitivamente.

**Condições de saída e aprovação:** Cada solicitação Retomar é recusada; Reiniciar permite novas execuções até conclusão. a.txt é tentado ao menos duas vezes; nenhum resultado parcial é publicado como completo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_error_and_canceled_jobs_restart -v
```

<a id="copylifecycletests-test_global_restart_repeats_individual_copy_restart"></a>

## `CopyLifecycleTests.test_global_restart_repeats_individual_copy_restart`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_global_restart_repeats_individual_copy_restart`.

**Código:** [test_copy_lifecycle.py, linha 320](../../tests/test_copy_lifecycle.py#L320).

**Objetivo:** Reexecutar cópia com reinício individual seguido de reinício global.

**Condições de entrada:** Job parado e reiniciado até segunda leitura de b.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Chamar worker.restart e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado após parada; o reinício individual e o global recalculam a.txt, que é tentado três vezes ao todo; operação final conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_global_restart_repeats_individual_copy_restart -v
```

<a id="copylifecycletests-test_duplicate_paths_rejected_by_ui_and_script_lock"></a>

## `CopyLifecycleTests.test_duplicate_paths_rejected_by_ui_and_script_lock`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_duplicate_paths_rejected_by_ui_and_script_lock`.

**Código:** [test_copy_lifecycle.py, linha 332](../../tests/test_copy_lifecycle.py#L332).

**Objetivo:** Impedir concorrência para os mesmos destinos.

**Condições de entrada:** Cópia ativa bloqueada detém as travas.

**Como é feito:** Reenfileirar pelo painel e invocar CLI --resume em paralelo; depois concluir job original.

**Condições de saída e aprovação:** ValueError contendo ativo e CLI com retorno 2; execução original finaliza com cópias corretas.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_duplicate_paths_rejected_by_ui_and_script_lock -v
```

<a id="copylifecycletests-test_invalid_form_does_not_enqueue"></a>

## `CopyLifecycleTests.test_invalid_form_does_not_enqueue`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_invalid_form_does_not_enqueue`.

**Código:** [test_copy_lifecycle.py, linha 339](../../tests/test_copy_lifecycle.py#L339).

**Objetivo:** Rejeitar formulário inválido sem criar jobs.

**Condições de entrada:** Payload vazio, destinos vazios ou destino dentro da origem.

**Como é feito:** Chamar _enqueue_copy para cada caso.

**Condições de saída e aprovação:** Todos geram ValueError e fila permanece vazia.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_invalid_form_does_not_enqueue -v
```

<a id="copylifecycletests-test_actual_copy_screen_only_enqueues_and_worker_controls"></a>

## `CopyLifecycleTests.test_actual_copy_screen_only_enqueues_and_worker_controls`

**Identificador:** `test_copy_lifecycle.CopyLifecycleTests.test_actual_copy_screen_only_enqueues_and_worker_controls`.

**Código:** [test_copy_lifecycle.py, linha 346](../../tests/test_copy_lifecycle.py#L346).

**Objetivo:** Usar tela Copiar para enfileirar e botões reais do Worker para gerir.

**Condições de entrada:** Tk disponível; origem preenchida e dois destinos no Text do painel.

**Como é feito:** Executar; selecionar job na tela Worker; acionar Pausar, Retomar, Parar e Reiniciar. Os controles acionados são os cinco botões globais do topo; após Parar usa Reiniciar, pois Retomar se aplica ao Worker pausado.

**Condições de saída e aprovação:** Painel Copiar sem botões de gestão; sem erro ao enfileirar; estado paused conferido e conclusão done com cópias e hashes corretos. SKIP se Tk falhar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -k CopyLifecycleTests.test_actual_copy_screen_only_enqueues_and_worker_controls -v
```
