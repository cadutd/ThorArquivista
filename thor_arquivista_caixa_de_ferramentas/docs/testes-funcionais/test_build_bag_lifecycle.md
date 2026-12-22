# Geração de pacotes BagIt

[Voltar ao catálogo](README.md)

Total: **22 testes**.

## Preparação e método comuns

BagFunctionalTests cria source/a.txt=a, source/b.txt=b e destino packages/bag em TemporaryDirectory; executa CLI real ou build_bag diretamente para injetar falhas. valid() confere o validador e os bytes de a/b. BagLifecycleTests acrescenta fila e processo real com barreira waiting/release na leitura de b; consulta tabela bag_files do checkpoint SQLite. O cenário de interface usa Tk real, sem profiles locais.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -v
```

## Casos documentados

- [BagFunctionalTests.test_copy_link_move_algorithms_and_tagmanifest](#bagfunctionaltests-test_copy_link_move_algorithms_and_tagmanifest)
- [BagFunctionalTests.test_profile_metadata_and_named_destination](#bagfunctionaltests-test_profile_metadata_and_named_destination)
- [BagFunctionalTests.test_hidden_folders_and_glob_selection](#bagfunctionaltests-test_hidden_folders_and_glob_selection)
- [BagFunctionalTests.test_unowned_destination_is_preserved](#bagfunctionaltests-test_unowned_destination_is_preserved)
- [BagFunctionalTests.test_overlapping_source_and_destination_are_rejected](#bagfunctionaltests-test_overlapping_source_and_destination_are_rejected)
- [BagFunctionalTests.test_copy_failure_does_not_publish_or_remove_move_sources](#bagfunctionaltests-test_copy_failure_does_not_publish_or_remove_move_sources)
- [BagFunctionalTests.test_failure_writing_tags_resumes_transferred_payload](#bagfunctionaltests-test_failure_writing_tags_resumes_transferred_payload)
- [BagFunctionalTests.test_move_cleanup_interruption_resumes_and_restart_preserves_data](#bagfunctionaltests-test_move_cleanup_interruption_resumes_and_restart_preserves_data)
- [BagFunctionalTests.test_restart_preserves_old_package_and_recovers_interrupted_publication](#bagfunctionaltests-test_restart_preserves_old_package_and_recovers_interrupted_publication)
- [BagFunctionalTests.test_recovery_after_rename_before_published_checkpoint](#bagfunctionaltests-test_recovery_after_rename_before_published_checkpoint)
- [BagFunctionalTests.test_changed_move_source_after_publication_is_preserved](#bagfunctionaltests-test_changed_move_source_after_publication_is_preserved)
- [BagFunctionalTests.test_move_restart_recovers_after_previous_package_was_renamed](#bagfunctionaltests-test_move_restart_recovers_after_previous_package_was_renamed)
- [BagFunctionalTests.test_hardlink_fallback_to_copy](#bagfunctionaltests-test_hardlink_fallback_to_copy)
- [BagFunctionalTests.test_source_files_sharing_inode_can_be_packaged_with_hardlinks](#bagfunctionaltests-test_source_files_sharing_inode_can_be_packaged_with_hardlinks)
- [BagLifecycleTests.test_pause_and_resume_same_process](#baglifecycletests-test_pause_and_resume_same_process)
- [BagLifecycleTests.test_stop_and_restart_move_preserves_source_until_completion](#baglifecycletests-test_stop_and_restart_move_preserves_source_until_completion)
- [BagLifecycleTests.test_restart_paused_job_rebuilds](#baglifecycletests-test_restart_paused_job_rebuilds)
- [BagLifecycleTests.test_restart_rebuilds_changed_or_damaged_file](#baglifecycletests-test_restart_rebuilds_changed_or_damaged_file)
- [BagLifecycleTests.test_error_and_canceled_jobs_restart](#baglifecycletests-test_error_and_canceled_jobs_restart)
- [BagLifecycleTests.test_duplicate_destination_rejected_by_ui_and_script](#baglifecycletests-test_duplicate_destination_rejected_by_ui_and_script)
- [BagLifecycleTests.test_global_restart_rebuilds_restarted_bag](#baglifecycletests-test_global_restart_rebuilds_restarted_bag)
- [BagLifecycleTests.test_actual_bag_screen_only_enqueues_and_worker_controls_job](#baglifecycletests-test_actual_bag_screen_only_enqueues_and_worker_controls_job)

<a id="bagfunctionaltests-test_copy_link_move_algorithms_and_tagmanifest"></a>

## `BagFunctionalTests.test_copy_link_move_algorithms_and_tagmanifest`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_copy_link_move_algorithms_and_tagmanifest`.

**Código:** [test_build_bag_lifecycle.py, linha 64](../../tests/test_build_bag_lifecycle.py#L64).

**Objetivo:** Construir pacotes válidos nos modos e algoritmos suportados pelo cenário.

**Condições de entrada:** Origem a.txt=a e b.txt=b; destinos separados por combinação.

**Como é feito:** Para copy/link/move e sha256/sha512/md5, executar CLI com tagmanifest; validar pacote e ler manifesto.

**Condições de saída e aprovação:** Nove combinações com retorno 0, pacote válido e digest correto de a.txt; origem a.txt existe em copy/link e é removida em move.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_copy_link_move_algorithms_and_tagmanifest -v
```

<a id="bagfunctionaltests-test_profile_metadata_and_named_destination"></a>

## `BagFunctionalTests.test_profile_metadata_and_named_destination`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_profile_metadata_and_named_destination`.

**Código:** [test_build_bag_lifecycle.py, linha 76](../../tests/test_build_bag_lifecycle.py#L76).

**Objetivo:** Aplicar metadados de profile e nome do destino.

**Condições de entrada:** Profile com organization, transfer_id e dst como placeholders; dois arquivos da fixture.

**Como é feito:** Construir via CLI com organization=Arquivo e transfer_id=TR1; validar e inspecionar bag-info; montar argv com dst pai e bag_name.

**Condições de saída e aprovação:** Pacote válido; Identifier=TR1, Destination correto e Payload-Oxum=2.2; argv aponta para pai/bag.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_profile_metadata_and_named_destination -v
```

<a id="bagfunctionaltests-test_hidden_folders_and_glob_selection"></a>

## `BagFunctionalTests.test_hidden_folders_and_glob_selection`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_hidden_folders_and_glob_selection`.

**Código:** [test_build_bag_lifecycle.py, linha 89](../../tests/test_build_bag_lifecycle.py#L89).

**Objetivo:** Filtrar conteúdo por glob e ignorar pasta oculta.

**Condições de entrada:** a/b TXT, .hidden/secret.txt e photo.jpg.

**Como é feito:** Construir pela CLI com --pattern **/*.txt e validar pacote.

**Condições de saída e aprovação:** Retorno 0, a/b preservados; data/.hidden e data/photo.jpg inexistentes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_hidden_folders_and_glob_selection -v
```

<a id="bagfunctionaltests-test_unowned_destination_is_preserved"></a>

## `BagFunctionalTests.test_unowned_destination_is_preserved`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_unowned_destination_is_preserved`.

**Código:** [test_build_bag_lifecycle.py, linha 99](../../tests/test_build_bag_lifecycle.py#L99).

**Objetivo:** Preservar destino não pertencente a uma execução recuperável.

**Condições de entrada:** Destino não vazio com important.txt=preserve; origem a/b.

**Como é feito:** Executar CLI --restart sobre o destino ocupado.

**Condições de saída e aprovação:** Retorno 2; sentinel intacto e a.txt da origem inalterado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_unowned_destination_is_preserved -v
```

<a id="bagfunctionaltests-test_overlapping_source_and_destination_are_rejected"></a>

## `BagFunctionalTests.test_overlapping_source_and_destination_are_rejected`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_overlapping_source_and_destination_are_rejected`.

**Código:** [test_build_bag_lifecycle.py, linha 107](../../tests/test_build_bag_lifecycle.py#L107).

**Objetivo:** Rejeitar sobreposição entre origem e destino.

**Condições de entrada:** Destino igual à origem, descendente nested ou ancestral base.

**Como é feito:** Executar CLI para cada destino.

**Condições de saída e aprovação:** Todos retornam 2 e a.txt da origem continua com bytes a.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_overlapping_source_and_destination_are_rejected -v
```

<a id="bagfunctionaltests-test_copy_failure_does_not_publish_or_remove_move_sources"></a>

## `BagFunctionalTests.test_copy_failure_does_not_publish_or_remove_move_sources`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_copy_failure_does_not_publish_or_remove_move_sources`.

**Código:** [test_build_bag_lifecycle.py, linha 114](../../tests/test_build_bag_lifecycle.py#L114).

**Objetivo:** Não publicar cópia incorreta nem remover origem no modo move.

**Condições de entrada:** Origem a/b e destino inexistente.

**Como é feito:** Simular shutil.copyfile gravando bad; chamar build em move; depois retomar pela CLI real sem simulação.

**Condições de saída e aprovação:** RuntimeError contendo integridade, pacote não publicado e a.txt ainda na origem; retomada retorna 0 e produz pacote válido.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_copy_failure_does_not_publish_or_remove_move_sources -v
```

<a id="bagfunctionaltests-test_failure_writing_tags_resumes_transferred_payload"></a>

## `BagFunctionalTests.test_failure_writing_tags_resumes_transferred_payload`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_failure_writing_tags_resumes_transferred_payload`.

**Código:** [test_build_bag_lifecycle.py, linha 125](../../tests/test_build_bag_lifecycle.py#L125).

**Objetivo:** Reutilizar transferências depois de falha na escrita das tags.

**Condições de entrada:** Dois arquivos da origem e pacote não publicado.

**Como é feito:** Simular OSError em builder.write_text; chamar build; retirar falha e executar --resume.

**Condições de saída e aprovação:** Exceção inicial e destino inexistente; retomada reutiliza duas transferências e gera pacote válido.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_failure_writing_tags_resumes_transferred_payload -v
```

<a id="bagfunctionaltests-test_move_cleanup_interruption_resumes_and_restart_preserves_data"></a>

## `BagFunctionalTests.test_move_cleanup_interruption_resumes_and_restart_preserves_data`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_move_cleanup_interruption_resumes_and_restart_preserves_data`.

**Código:** [test_build_bag_lifecycle.py, linha 134](../../tests/test_build_bag_lifecycle.py#L134).

**Objetivo:** Recuperar limpeza interrompida da origem e reinício de move.

**Condições de entrada:** Origem a/b; falha simulada ao excluir b.txt.

**Como é feito:** Construir move com Path.unlink falhando em b; validar pacote; retomar move e depois reiniciar move.

**Condições de saída e aprovação:** Pacote válido mesmo após exceção; a removido e b preservado até retomada; após resume b removido; restart preserva um pacote anterior com a.txt=a.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_move_cleanup_interruption_resumes_and_restart_preserves_data -v
```

<a id="bagfunctionaltests-test_restart_preserves_old_package_and_recovers_interrupted_publication"></a>

## `BagFunctionalTests.test_restart_preserves_old_package_and_recovers_interrupted_publication`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_restart_preserves_old_package_and_recovers_interrupted_publication`.

**Código:** [test_build_bag_lifecycle.py, linha 153](../../tests/test_build_bag_lifecycle.py#L153).

**Objetivo:** Recuperar publicação interrompida preservando pacote anterior.

**Condições de entrada:** Pacote inicial válido; origem b.txt alterada para new.

**Como é feito:** Simular falha de rename da área de trabalho para destino durante restart; inspecionar versão anterior; executar --resume.

**Condições de saída e aprovação:** Exceção inicial; backup anterior contém b; retomada publica pacote válido com b.txt=new.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_restart_preserves_old_package_and_recovers_interrupted_publication -v
```

<a id="bagfunctionaltests-test_recovery_after_rename_before_published_checkpoint"></a>

## `BagFunctionalTests.test_recovery_after_rename_before_published_checkpoint`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_recovery_after_rename_before_published_checkpoint`.

**Código:** [test_build_bag_lifecycle.py, linha 169](../../tests/test_build_bag_lifecycle.py#L169).

**Objetivo:** Recuperar rename concluído antes de salvar fase published.

**Condições de entrada:** Build em move e origem a/b.

**Como é feito:** Simular falha de BagSession.save quando fase é published; validar pacote existente; executar --resume em move.

**Condições de saída e aprovação:** Exceção inicial, pacote válido e origem a ainda existe; retomada remove a e mantém pacote válido.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_recovery_after_rename_before_published_checkpoint -v
```

<a id="bagfunctionaltests-test_changed_move_source_after_publication_is_preserved"></a>

## `BagFunctionalTests.test_changed_move_source_after_publication_is_preserved`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_changed_move_source_after_publication_is_preserved`.

**Código:** [test_build_bag_lifecycle.py, linha 183](../../tests/test_build_bag_lifecycle.py#L183).

**Objetivo:** Preservar origem que muda após a publicação do pacote move.

**Condições de entrada:** Construção move da origem a/b.

**Como é feito:** Interceptar BagSession.finish para gravar new data em b antes da limpeza; chamar função original.

**Condições de saída e aprovação:** RuntimeError contendo preservado; origem b contém new data e cópia publicada conserva b original.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_changed_move_source_after_publication_is_preserved -v
```

<a id="bagfunctionaltests-test_move_restart_recovers_after_previous_package_was_renamed"></a>

## `BagFunctionalTests.test_move_restart_recovers_after_previous_package_was_renamed`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_move_restart_recovers_after_previous_package_was_renamed`.

**Código:** [test_build_bag_lifecycle.py, linha 193](../../tests/test_build_bag_lifecycle.py#L193).

**Objetivo:** Recuperar restart de move quando o pacote anterior já foi renomeado.

**Condições de entrada:** Pacote criado em move, com dados originais já removidos da origem.

**Como é feito:** Simular OSError no rename da área de trabalho ao reiniciar; executar move --resume.

**Condições de saída e aprovação:** Exceção da tentativa inicial; retomada retorna 0 e pacote é válido com a/b originais.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_move_restart_recovers_after_previous_package_was_renamed -v
```

<a id="bagfunctionaltests-test_hardlink_fallback_to_copy"></a>

## `BagFunctionalTests.test_hardlink_fallback_to_copy`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_hardlink_fallback_to_copy`.

**Código:** [test_build_bag_lifecycle.py, linha 205](../../tests/test_build_bag_lifecycle.py#L205).

**Objetivo:** Usar cópia quando hardlink não pode ser criado.

**Condições de entrada:** Origem a/b; os.link simulando erro other volume.

**Como é feito:** Construir em mode=link com a falha simulada.

**Condições de saída e aprovação:** Pacote válido e conteúdo original de a.txt preservado na origem.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_hardlink_fallback_to_copy -v
```

<a id="bagfunctionaltests-test_source_files_sharing_inode_can_be_packaged_with_hardlinks"></a>

## `BagFunctionalTests.test_source_files_sharing_inode_can_be_packaged_with_hardlinks`

**Identificador:** `test_build_bag_lifecycle.BagFunctionalTests.test_source_files_sharing_inode_can_be_packaged_with_hardlinks`.

**Código:** [test_build_bag_lifecycle.py, linha 211](../../tests/test_build_bag_lifecycle.py#L211).

**Objetivo:** Aceitar arquivos de origem que compartilham inode.

**Condições de entrada:** b.txt substituído por hardlink de a.txt usando os.link real.

**Como é feito:** Executar CLI em modo link e validar o pacote.

**Condições de saída e aprovação:** Retorno 0, pacote válido e data/b.txt contém a. Requer suporte real a hardlinks; não há SKIP específico neste método.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagFunctionalTests.test_source_files_sharing_inode_can_be_packaged_with_hardlinks -v
```

<a id="baglifecycletests-test_pause_and_resume_same_process"></a>

## `BagLifecycleTests.test_pause_and_resume_same_process`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_pause_and_resume_same_process`.

**Código:** [test_build_bag_lifecycle.py, linha 286](../../tests/test_build_bag_lifecycle.py#L286).

**Objetivo:** Pausar build e continuar no mesmo processo.

**Condições de entrada:** Fixture de Worker com transferência a salva e b bloqueado; destino final ainda ausente.

**Como é feito:** Guardar processo, pausar, liberar barreira, aguardar 0,2 s; retomar e finalizar.

**Condições de saída e aprovação:** Enquanto pausado há uma entrada em bag_files e destino final ausente; done, pacote válido e processo original retorna 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_pause_and_resume_same_process -v
```

<a id="baglifecycletests-test_stop_and_restart_move_preserves_source_until_completion"></a>

## `BagLifecycleTests.test_stop_and_restart_move_preserves_source_until_completion`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_stop_and_restart_move_preserves_source_until_completion`.

**Código:** [test_build_bag_lifecycle.py, linha 298](../../tests/test_build_bag_lifecycle.py#L298).

**Objetivo:** Exigir Reiniciar para construção BagIt após parada.

**Condições de entrada:** Job move bloqueado após confirmar a.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Parar, conferir a na origem; reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado; reinício reconstrói pacote validado e tenta a.txt duas vezes. No modo move, a origem é removida somente após a conclusão.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_stop_and_restart_move_preserves_source_until_completion -v
```

<a id="baglifecycletests-test_restart_paused_job_rebuilds"></a>

## `BagLifecycleTests.test_restart_paused_job_rebuilds`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_restart_paused_job_rebuilds`.

**Código:** [test_build_bag_lifecycle.py, linha 310](../../tests/test_build_bag_lifecycle.py#L310).

**Objetivo:** Reiniciar build pausado refazendo conteúdo.

**Condições de entrada:** Job com a salvo e b bloqueado.

**Como é feito:** Pausar, solicitar restart e liberar barreira.

**Condições de saída e aprovação:** Job done, pacote válido e duas tentativas de a.txt.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_restart_paused_job_rebuilds -v
```

<a id="baglifecycletests-test_restart_rebuilds_changed_or_damaged_file"></a>

## `BagLifecycleTests.test_restart_rebuilds_changed_or_damaged_file`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_restart_rebuilds_changed_or_damaged_file`.

**Código:** [test_build_bag_lifecycle.py, linha 317](../../tests/test_build_bag_lifecycle.py#L317).

**Objetivo:** Reavaliar dados alterados ao reiniciar construção BagIt parada.

**Condições de entrada:** Job parado e área .bag.bagit-work-* existente.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Gravar damaged em stage/data/a.txt; reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado; Reiniciar reavalia os arquivos alterados e conclui com cópias corretas ou relatório de divergência conforme o cenário. a.txt é novamente processado quando contado no teste.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_restart_rebuilds_changed_or_damaged_file -v
```

<a id="baglifecycletests-test_error_and_canceled_jobs_restart"></a>

## `BagLifecycleTests.test_error_and_canceled_jobs_restart`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_error_and_canceled_jobs_restart`.

**Código:** [test_build_bag_lifecycle.py, linha 329](../../tests/test_build_bag_lifecycle.py#L329).

**Objetivo:** Exigir Reiniciar para construção BagIt com erro ou cancelado.

**Condições de entrada:** Job parado com a confirmado.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Alternar para error/canceled, reiniciar até running e parar; fazer reinicialização final.

**Condições de saída e aprovação:** Cada solicitação Retomar é recusada; Reiniciar permite novas execuções até conclusão. a.txt é tentado ao menos duas vezes; nenhum resultado parcial é publicado como completo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_error_and_canceled_jobs_restart -v
```

<a id="baglifecycletests-test_duplicate_destination_rejected_by_ui_and_script"></a>

## `BagLifecycleTests.test_duplicate_destination_rejected_by_ui_and_script`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_duplicate_destination_rejected_by_ui_and_script`.

**Código:** [test_build_bag_lifecycle.py, linha 346](../../tests/test_build_bag_lifecycle.py#L346).

**Objetivo:** Bloquear builds concorrentes no mesmo destino.

**Condições de entrada:** Build ativo detém a trava do pacote.

**Como é feito:** Reenfileirar payload pelo painel e executar CLI --restart paralela; concluir primeiro.

**Condições de saída e aprovação:** Painel lança ValueError contendo ativo; CLI retorna 2; job original conclui com pacote válido.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_duplicate_destination_rejected_by_ui_and_script -v
```

<a id="baglifecycletests-test_global_restart_rebuilds_restarted_bag"></a>

## `BagLifecycleTests.test_global_restart_rebuilds_restarted_bag`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_global_restart_rebuilds_restarted_bag`.

**Código:** [test_build_bag_lifecycle.py, linha 353](../../tests/test_build_bag_lifecycle.py#L353).

**Objetivo:** Reexecutar construção BagIt com reinício individual seguido de reinício global.

**Condições de entrada:** Job parado e reiniciado até a segunda tentativa de b.txt.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Chamar worker.restart, liberar barreira e finalizar.

**Condições de saída e aprovação:** Retomar é recusado após parada; o reinício individual e o global recalculam a.txt, que é tentado três vezes ao todo; operação final conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_global_restart_rebuilds_restarted_bag -v
```

<a id="baglifecycletests-test_actual_bag_screen_only_enqueues_and_worker_controls_job"></a>

## `BagLifecycleTests.test_actual_bag_screen_only_enqueues_and_worker_controls_job`

**Identificador:** `test_build_bag_lifecycle.BagLifecycleTests.test_actual_bag_screen_only_enqueues_and_worker_controls_job`.

**Código:** [test_build_bag_lifecycle.py, linha 365](../../tests/test_build_bag_lifecycle.py#L365).

**Objetivo:** Enfileirar BagIt pela tela e gerir no Worker usando widgets reais.

**Condições de entrada:** Tk inicializável, origem/destino/nome preenchidos e descoberta de profiles simulada vazia.

**Como é feito:** Invocar Executar; selecionar job no Worker; acionar Pausar, Retomar, Parar e Reiniciar. Os controles acionados são os cinco botões globais do topo; após Parar usa Reiniciar, pois Retomar se aplica ao Worker pausado.

**Condições de saída e aprovação:** Painel BagIt sem botões de gestão, sem erro ao enfileirar; estado paused conferido e conclusão done com pacote válido. SKIP se Tk falhar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -k BagLifecycleTests.test_actual_bag_screen_only_enqueues_and_worker_controls_job -v
```
