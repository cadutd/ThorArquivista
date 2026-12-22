# Geração de manifestos

[Voltar ao catálogo](README.md)

Total: **20 testes**.

## Preparação e método comuns

HashManifestTests cria uma raiz temporária e manifesto dentro dela; run_cli executa o script real com timeout e confere retorno. ManifestLifecycleTests usa a.txt=a, b.txt=b, manifesto anterior, JobStore/Worker reais e wrapper que registra attempts e bloqueia b em waiting/release; o cálculo e o checkpoint são os de produção. finish() espera done e compara o manifesto inteiro com os dois hashes esperados.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -v
```

## Casos documentados

- [HashManifestTests.test_all_algorithms_and_sorted_relative_paths](#hashmanifesttests-test_all_algorithms_and_sorted_relative_paths)
- [HashManifestTests.test_empty_directory_and_output_artifacts_are_excluded](#hashmanifesttests-test_empty_directory_and_output_artifacts_are_excluded)
- [HashManifestTests.test_hidden_extension_size_and_pattern_filters](#hashmanifesttests-test_hidden_extension_size_and_pattern_filters)
- [HashManifestTests.test_resume_reuses_only_unchanged_files_and_drops_removed_paths](#hashmanifesttests-test_resume_reuses_only_unchanged_files_and_drops_removed_paths)
- [HashManifestTests.test_restart_recalculates_every_file](#hashmanifesttests-test_restart_recalculates_every_file)
- [HashManifestTests.test_changed_configuration_invalidates_checkpoint](#hashmanifesttests-test_changed_configuration_invalidates_checkpoint)
- [HashManifestTests.test_hash_failure_preserves_previous_manifest_and_returns_error](#hashmanifesttests-test_hash_failure_preserves_previous_manifest_and_returns_error)
- [HashManifestTests.test_source_change_during_hash_fails_without_publishing](#hashmanifesttests-test_source_change_during_hash_fails_without_publishing)
- [HashManifestTests.test_invalid_source_preserves_output](#hashmanifesttests-test_invalid_source_preserves_output)
- [HashManifestTests.test_scan_failure_does_not_publish_incomplete_manifest](#hashmanifesttests-test_scan_failure_does_not_publish_incomplete_manifest)
- [HashManifestTests.test_failure_publishing_preserves_previous_manifest_and_checkpoint](#hashmanifesttests-test_failure_publishing_preserves_previous_manifest_and_checkpoint)
- [ManifestLifecycleTests.test_manifest_pause_and_resume_same_process](#manifestlifecycletests-test_manifest_pause_and_resume_same_process)
- [ManifestLifecycleTests.test_manifest_stop_requires_restart_and_recalculates](#manifestlifecycletests-test_manifest_stop_requires_restart_and_recalculates)
- [ManifestLifecycleTests.test_manifest_restart_discards_checkpoint](#manifestlifecycletests-test_manifest_restart_discards_checkpoint)
- [ManifestLifecycleTests.test_manifest_stop_does_not_stop_other_jobs](#manifestlifecycletests-test_manifest_stop_does_not_stop_other_jobs)
- [ManifestLifecycleTests.test_duplicate_output_is_rejected_by_ui_and_script_lock](#manifestlifecycletests-test_duplicate_output_is_rejected_by_ui_and_script_lock)
- [ManifestLifecycleTests.test_panel_validates_required_fields](#manifestlifecycletests-test_panel_validates_required_fields)
- [ManifestLifecycleTests.test_manifest_restart_error_and_canceled_from_checkpoint](#manifestlifecycletests-test_manifest_restart_error_and_canceled_from_checkpoint)
- [ManifestLifecycleTests.test_global_worker_restart_recalculates_restarted_manifest](#manifestlifecycletests-test_global_worker_restart_recalculates_restarted_manifest)
- [ManifestLifecycleTests.test_actual_manifest_panel_buttons](#manifestlifecycletests-test_actual_manifest_panel_buttons)

<a id="hashmanifesttests-test_all_algorithms_and_sorted_relative_paths"></a>

## `HashManifestTests.test_all_algorithms_and_sorted_relative_paths`

**Identificador:** `test_hash_manifest.HashManifestTests.test_all_algorithms_and_sorted_relative_paths`.

**Código:** [test_hash_manifest.py, linha 54](../../tests/test_hash_manifest.py#L54).

**Objetivo:** Gerar hashes corretos e caminhos relativos ordenados em todos os algoritmos da tela.

**Condições de entrada:** Origem com z.txt=b'z', a.bin=b'a' e sub/ação com espaços.txt=b'acao'.

**Como é feito:** Para cada valor de panel.ALGOS, executar a CLI real com dois workers e progresso; ler as linhas do manifesto e recalcular os hashes de referência.

**Condições de saída e aprovação:** Retorno 0; exatamente três entradas, em ordem alfabética, com digest igual ao conteúdo de cada arquivo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_all_algorithms_and_sorted_relative_paths -v
```

<a id="hashmanifesttests-test_empty_directory_and_output_artifacts_are_excluded"></a>

## `HashManifestTests.test_empty_directory_and_output_artifacts_are_excluded`

**Identificador:** `test_hash_manifest.HashManifestTests.test_empty_directory_and_output_artifacts_are_excluded`.

**Código:** [test_hash_manifest.py, linha 67](../../tests/test_hash_manifest.py#L67).

**Objetivo:** Excluir os próprios auxiliares da geração e aceitar origem vazia.

**Condições de entrada:** Pasta de origem vazia; caminho do manifesto dentro dela.

**Como é feito:** Executar a CLI; criar <saída>.partial contendo texto e executar novamente com --resume.

**Condições de saída e aprovação:** Ambas as execuções retornam 0 e o manifesto permanece vazio; o parcial não aparece como dado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_empty_directory_and_output_artifacts_are_excluded -v
```

<a id="hashmanifesttests-test_hidden_extension_size_and_pattern_filters"></a>

## `HashManifestTests.test_hidden_extension_size_and_pattern_filters`

**Identificador:** `test_hash_manifest.HashManifestTests.test_hidden_extension_size_and_pattern_filters`.

**Código:** [test_hash_manifest.py, linha 74](../../tests/test_hash_manifest.py#L74).

**Objetivo:** Aplicar filtros combinados de extensão, ocultos, tamanho e padrão.

**Condições de entrada:** sub contém TXT de 1, 4 e 8 bytes e JPG de 4 bytes; .hidden contém TXT de 4 bytes.

**Como é feito:** Executar com include-ext=txt, ignore-hidden, min-size=2, max-size=6 e pattern=sub/*; repetir com exclude-ext=txt e ignore-hidden.

**Condições de saída e aprovação:** Primeiro manifesto contém somente sub/a.txt; segundo contém somente sub/photo.jpg; retorno 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_hidden_extension_size_and_pattern_filters -v
```

<a id="hashmanifesttests-test_resume_reuses_only_unchanged_files_and_drops_removed_paths"></a>

## `HashManifestTests.test_resume_reuses_only_unchanged_files_and_drops_removed_paths`

**Identificador:** `test_hash_manifest.HashManifestTests.test_resume_reuses_only_unchanged_files_and_drops_removed_paths`.

**Código:** [test_hash_manifest.py, linha 86](../../tests/test_hash_manifest.py#L86).

**Objetivo:** Reutilizar apenas hashes válidos ao retomar e retirar arquivos removidos.

**Condições de entrada:** Manifesto inicial de same.txt, change.txt e remove.txt.

**Como é feito:** Gerar; trocar old por new em change.txt, criar new.txt, excluir remove.txt e executar --resume.

**Condições de saída e aprovação:** Log informa um hash reutilizado; três entradas same/change/new; hash de change corresponde a new; removido não consta.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_resume_reuses_only_unchanged_files_and_drops_removed_paths -v
```

<a id="hashmanifesttests-test_restart_recalculates_every_file"></a>

## `HashManifestTests.test_restart_recalculates_every_file`

**Identificador:** `test_hash_manifest.HashManifestTests.test_restart_recalculates_every_file`.

**Código:** [test_hash_manifest.py, linha 99](../../tests/test_hash_manifest.py#L99).

**Objetivo:** Forçar recálculo completo por reinício explícito.

**Condições de entrada:** Origem com a.txt e geração anterior concluída.

**Como é feito:** Executar geração, --resume e --restart em sequência.

**Condições de saída e aprovação:** Retomada informa um hash reutilizado; reinício informa zero; todas as chamadas retornam 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_restart_recalculates_every_file -v
```

<a id="hashmanifesttests-test_changed_configuration_invalidates_checkpoint"></a>

## `HashManifestTests.test_changed_configuration_invalidates_checkpoint`

**Identificador:** `test_hash_manifest.HashManifestTests.test_changed_configuration_invalidates_checkpoint`.

**Código:** [test_hash_manifest.py, linha 105](../../tests/test_hash_manifest.py#L105).

**Objetivo:** Invalidar o checkpoint ao trocar a configuração de algoritmo.

**Condições de entrada:** Geração anterior SHA-256 de a.txt.

**Como é feito:** Executar --resume com --algo sha512.

**Condições de saída e aprovação:** Retorno 0; zero hashes reutilizados; digest de a.txt tem 128 caracteres.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_changed_configuration_invalidates_checkpoint -v
```

<a id="hashmanifesttests-test_hash_failure_preserves_previous_manifest_and_returns_error"></a>

## `HashManifestTests.test_hash_failure_preserves_previous_manifest_and_returns_error`

**Identificador:** `test_hash_manifest.HashManifestTests.test_hash_failure_preserves_previous_manifest_and_returns_error`.

**Código:** [test_hash_manifest.py, linha 112](../../tests/test_hash_manifest.py#L112).

**Objetivo:** Preservar manifesto anterior diante de erro de leitura.

**Condições de entrada:** a.txt existente e saída contendo manifesto anterior.

**Como é feito:** Chamar main com sys.argv controlado e hash_file simulando PermissionError.

**Condições de saída e aprovação:** main retorna 1; texto anterior permanece intacto.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_hash_failure_preserves_previous_manifest_and_returns_error -v
```

<a id="hashmanifesttests-test_source_change_during_hash_fails_without_publishing"></a>

## `HashManifestTests.test_source_change_during_hash_fails_without_publishing`

**Identificador:** `test_hash_manifest.HashManifestTests.test_source_change_during_hash_fails_without_publishing`.

**Código:** [test_hash_manifest.py, linha 120](../../tests/test_hash_manifest.py#L120).

**Objetivo:** Rejeitar origem alterada durante o cálculo do hash.

**Condições de entrada:** a.txt=old e saída contendo anterior.

**Como é feito:** Substituir hash_file por função que calcula o digest real e depois grava changed na origem; chamar main.

**Condições de saída e aprovação:** Retorno 1; saída anterior preservada; arquivo de origem contém changed, confirmando a mutação injetada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_source_change_during_hash_fails_without_publishing -v
```

<a id="hashmanifesttests-test_invalid_source_preserves_output"></a>

## `HashManifestTests.test_invalid_source_preserves_output`

**Identificador:** `test_hash_manifest.HashManifestTests.test_invalid_source_preserves_output`.

**Código:** [test_hash_manifest.py, linha 136](../../tests/test_hash_manifest.py#L136).

**Objetivo:** Rejeitar origem inexistente sem destruir a saída.

**Condições de entrada:** Manifesto anterior existente; caminho de origem missing inexistente.

**Como é feito:** Executar o script em subprocesso com a raiz inválida.

**Condições de saída e aprovação:** Código diferente de zero e saída ainda contém anterior.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_invalid_source_preserves_output -v
```

<a id="hashmanifesttests-test_scan_failure_does_not_publish_incomplete_manifest"></a>

## `HashManifestTests.test_scan_failure_does_not_publish_incomplete_manifest`

**Identificador:** `test_hash_manifest.HashManifestTests.test_scan_failure_does_not_publish_incomplete_manifest`.

**Código:** [test_hash_manifest.py, linha 143](../../tests/test_hash_manifest.py#L143).

**Objetivo:** Não publicar manifesto parcial quando a enumeração falha.

**Condições de entrada:** Saída anterior existente.

**Como é feito:** Chamar main com iter_files simulando PermissionError.

**Condições de saída e aprovação:** Retorno 1; manifesto anterior preservado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_scan_failure_does_not_publish_incomplete_manifest -v
```

<a id="hashmanifesttests-test_failure_publishing_preserves_previous_manifest_and_checkpoint"></a>

## `HashManifestTests.test_failure_publishing_preserves_previous_manifest_and_checkpoint`

**Identificador:** `test_hash_manifest.HashManifestTests.test_failure_publishing_preserves_previous_manifest_and_checkpoint`.

**Código:** [test_hash_manifest.py, linha 150](../../tests/test_hash_manifest.py#L150).

**Objetivo:** Preservar saída e reutilizar checkpoint após falha de publicação.

**Condições de entrada:** a.txt existente e manifesto anterior.

**Como é feito:** Simular OSError em os.fsync na chamada de main; retirar a simulação e executar CLI --resume.

**Condições de saída e aprovação:** Falha inicial retorna 1 e preserva anterior; retomada tem retorno 0 e reutiliza um hash.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k HashManifestTests.test_failure_publishing_preserves_previous_manifest_and_checkpoint -v
```

<a id="manifestlifecycletests-test_manifest_pause_and_resume_same_process"></a>

## `ManifestLifecycleTests.test_manifest_pause_and_resume_same_process`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_manifest_pause_and_resume_same_process`.

**Código:** [test_hash_manifest.py, linha 227](../../tests/test_hash_manifest.py#L227).

**Objetivo:** Pausar e continuar a geração no processo em execução.

**Condições de entrada:** Fixture de ciclo de vida: a.txt concluído no SQLite, b.txt bloqueado pela barreira e manifesto anterior.

**Como é feito:** Iniciar job, guardar objeto do processo, pausar, liberar barreira e aguardar 0,2 s; retomar e finalizar.

**Condições de saída e aprovação:** Enquanto pausado há um hash salvo, estado paused e saída anterior; ao final job done, manifesto correto e processo original termina com código 0.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_manifest_pause_and_resume_same_process -v
```

<a id="manifestlifecycletests-test_manifest_stop_requires_restart_and_recalculates"></a>

## `ManifestLifecycleTests.test_manifest_stop_requires_restart_and_recalculates`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_manifest_stop_requires_restart_and_recalculates`.

**Código:** [test_hash_manifest.py, linha 240](../../tests/test_hash_manifest.py#L240).

**Objetivo:** Exigir Reiniciar para geração de manifesto após parada.

**Condições de entrada:** Job bloqueado em b.txt, com hash de a.txt persistido.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Parar o job, aguardar liberação do ativo, verificar estado e saída; reiniciar e liberar barreira.

**Condições de saída e aprovação:** Retomar é recusado; reinício conclui com manifesto/relatório correto; a.txt e b.txt têm duas tentativas cada, sem reutilização do cache pelo Worker.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_manifest_stop_requires_restart_and_recalculates -v
```

<a id="manifestlifecycletests-test_manifest_restart_discards_checkpoint"></a>

## `ManifestLifecycleTests.test_manifest_restart_discards_checkpoint`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_manifest_restart_discards_checkpoint`.

**Código:** [test_hash_manifest.py, linha 256](../../tests/test_hash_manifest.py#L256).

**Objetivo:** Descartar o checkpoint ao reiniciar job pausado.

**Condições de entrada:** Job com a.txt salvo e b.txt bloqueado.

**Como é feito:** Pausar, solicitar restart e liberar a barreira.

**Condições de saída e aprovação:** Job done e manifesto correto; contador mostra duas leituras de a.txt.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_manifest_restart_discards_checkpoint -v
```

<a id="manifestlifecycletests-test_manifest_stop_does_not_stop_other_jobs"></a>

## `ManifestLifecycleTests.test_manifest_stop_does_not_stop_other_jobs`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_manifest_stop_does_not_stop_other_jobs`.

**Código:** [test_hash_manifest.py, linha 263](../../tests/test_hash_manifest.py#L263).

**Objetivo:** Parar um manifesto sem interromper outros jobs da fila.

**Condições de entrada:** Primeiro job bloqueado; segundo manifesto pendente, em outra raiz com c.txt.

**Como é feito:** Parar apenas o primeiro e aguardar o segundo concluir.

**Condições de saída e aprovação:** Segundo done, primeiro stopped e thread do Worker permanece ativa.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_manifest_stop_does_not_stop_other_jobs -v
```

<a id="manifestlifecycletests-test_duplicate_output_is_rejected_by_ui_and_script_lock"></a>

## `ManifestLifecycleTests.test_duplicate_output_is_rejected_by_ui_and_script_lock`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_duplicate_output_is_rejected_by_ui_and_script_lock`.

**Código:** [test_hash_manifest.py, linha 275](../../tests/test_hash_manifest.py#L275).

**Objetivo:** Bloquear duas gerações para a mesma saída.

**Condições de entrada:** Primeiro job detém a trava e está bloqueado em b.txt.

**Como é feito:** Tentar enfileirar o mesmo payload e executar simultaneamente a CLI direta; depois liberar o primeiro.

**Condições de saída e aprovação:** Painel lança ValueError contendo ativo; CLI retorna 1; manifesto anterior permanece até a conclusão válida do primeiro job.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_duplicate_output_is_rejected_by_ui_and_script_lock -v
```

<a id="manifestlifecycletests-test_panel_validates_required_fields"></a>

## `ManifestLifecycleTests.test_panel_validates_required_fields`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_panel_validates_required_fields`.

**Código:** [test_hash_manifest.py, linha 283](../../tests/test_hash_manifest.py#L283).

**Objetivo:** Validar campos do painel de manifesto.

**Condições de entrada:** Payload vazio; saída vazia; ou algoritmo bad com raiz e saída preenchidas.

**Como é feito:** Chamar _enqueue_manifest para cada payload dentro de assertRaises.

**Condições de saída e aprovação:** Todos os casos lançam ValueError; este método não contém asserção explícita de fila vazia.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_panel_validates_required_fields -v
```

<a id="manifestlifecycletests-test_manifest_restart_error_and_canceled_from_checkpoint"></a>

## `ManifestLifecycleTests.test_manifest_restart_error_and_canceled_from_checkpoint`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_manifest_restart_error_and_canceled_from_checkpoint`.

**Código:** [test_hash_manifest.py, linha 289](../../tests/test_hash_manifest.py#L289).

**Objetivo:** Exigir Reiniciar para geração de manifesto com erro ou cancelado.

**Condições de entrada:** Geração parada com checkpoint de a.txt.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Para error e canceled, definir estado, reiniciar, aguardar running e parar; depois reiniciar definitivamente.

**Condições de saída e aprovação:** Cada solicitação Retomar é recusada; Reiniciar permite novas execuções até conclusão. a.txt é tentado ao menos duas vezes; nenhum resultado parcial é publicado como completo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_manifest_restart_error_and_canceled_from_checkpoint -v
```

<a id="manifestlifecycletests-test_global_worker_restart_recalculates_restarted_manifest"></a>

## `ManifestLifecycleTests.test_global_worker_restart_recalculates_restarted_manifest`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_global_worker_restart_recalculates_restarted_manifest`.

**Código:** [test_hash_manifest.py, linha 309](../../tests/test_hash_manifest.py#L309).

**Objetivo:** Reexecutar geração de manifesto com reinício individual seguido de reinício global.

**Condições de entrada:** Job parado e reiniciado; segunda tentativa de b.txt já iniciada.

**Como é feito:** Solicitar Retomar quando o job está parado, com erro ou cancelado e exigir ValueError. Chamar worker.restart, liberar barreira e aguardar conclusão.

**Condições de saída e aprovação:** Retomar é recusado após parada; o reinício individual e o global recalculam a.txt, que é tentado três vezes ao todo; operação final conclui.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_global_worker_restart_recalculates_restarted_manifest -v
```

<a id="manifestlifecycletests-test_actual_manifest_panel_buttons"></a>

## `ManifestLifecycleTests.test_actual_manifest_panel_buttons`

**Identificador:** `test_hash_manifest.ManifestLifecycleTests.test_actual_manifest_panel_buttons`.

**Código:** [test_hash_manifest.py, linha 322](../../tests/test_hash_manifest.py#L322).

**Objetivo:** Operar os botões reais com gestão exclusiva no Controle do Worker.

**Condições de entrada:** Tk inicializável, fila temporária e fixture bloqueada de geração.

**Como é feito:** Montar painel, preencher raiz/saída e invocar Executar; selecionar job na grade do Worker e acionar Pausar, Retomar, Parar e Reiniciar. Os controles acionados são os cinco botões globais do topo; após Parar usa Reiniciar, pois Retomar se aplica ao Worker pausado.

**Condições de saída e aprovação:** Painel de manifesto não oferece botões de gestão; estados paused/running/stopped conferidos; job termina done com manifesto correto e sem diálogo de erro. SKIP se Tk não inicializar.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -k ManifestLifecycleTests.test_actual_manifest_panel_buttons -v
```
