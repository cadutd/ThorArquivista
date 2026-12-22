# Comparação de manifestos por conteúdo

[Voltar ao catálogo](README.md)

Total: **14 testes**.

## Preparação e método comuns

Manifestos TXT/JSON e relatórios reais em TemporaryDirectory; caminhos de arquivos originais são fictícios e não são abertos. CLI, trava, Worker, eventos PREMIS, menu MainApp, tela e popup Tk reais. Enqueue da tela é simulado. Falhas de publicação e mutação de entrada são injetadas; hardlink é conferido quando permitido pelo filesystem.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -v
```

## Casos documentados

- [CompareManifestTests.test_requested_counts_and_b_absence_use_content_not_paths](#comparemanifesttests-test_requested_counts_and_b_absence_use_content_not_paths)
- [CompareManifestTests.test_duplicate_lists_are_independent_and_off_by_default](#comparemanifesttests-test_duplicate_lists_are_independent_and_off_by_default)
- [CompareManifestTests.test_duplicate_count_is_excess_copies_and_repeated_rows_are_not_files](#comparemanifesttests-test_duplicate_count_is_excess_copies_and_repeated_rows_are_not_files)
- [CompareManifestTests.test_empty_bom_comments_and_checksum_syntax_without_originals](#comparemanifesttests-test_empty_bom_comments_and_checksum_syntax_without_originals)
- [CompareManifestTests.test_malformed_conflicting_and_mixed_hash_rows_preserve_previous_report](#comparemanifesttests-test_malformed_conflicting_and_mixed_hash_rows_preserve_previous_report)
- [CompareManifestTests.test_incompatible_algorithms_are_rejected_even_when_digest_lengths_match](#comparemanifesttests-test_incompatible_algorithms_are_rejected_even_when_digest_lengths_match)
- [CompareManifestTests.test_report_and_auxiliaries_cannot_overwrite_inputs](#comparemanifesttests-test_report_and_auxiliaries_cannot_overwrite_inputs)
- [CompareManifestTests.test_publication_failure_or_changed_input_preserves_previous_report](#comparemanifesttests-test_publication_failure_or_changed_input_preserves_previous_report)
- [CompareManifestTests.test_real_output_lock_rejects_concurrent_execution](#comparemanifesttests-test_real_output_lock_rejects_concurrent_execution)
- [CompareManifestTests.test_real_worker_creates_report_and_logs_comparison_event](#comparemanifesttests-test_real_worker_creates_report_and_logs_comparison_event)
- [CompareManifestTests.test_real_screen_defaults_flags_off_and_reaches_cli_and_report_popup](#comparemanifesttests-test_real_screen_defaults_flags_off_and_reaches_cli_and_report_popup)
- [CompareManifestTests.test_real_menu_opens_new_comparison_tab](#comparemanifesttests-test_real_menu_opens_new_comparison_tab)
- [CompareManifestTests.test_default_report_same_manifest_and_duplicate_job_validation](#comparemanifesttests-test_default_report_same_manifest_and_duplicate_job_validation)
- [CompareManifestTests.test_complete_source_manifest_json_compares_with_text_and_rejects_bad_schema](#comparemanifesttests-test_complete_source_manifest_json_compares_with_text_and_rejects_bad_schema)

<a id="comparemanifesttests-test_requested_counts_and_b_absence_use_content_not_paths"></a>

## `CompareManifestTests.test_requested_counts_and_b_absence_use_content_not_paths`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_requested_counts_and_b_absence_use_content_not_paths`.

**Código:** [test_compare_manifests.py, linha 49](../../tests/test_compare_manifests.py#L49).

**Objetivo:** Conferir as seis contagens e a listagem B ausente em A pelo hash.

**Condições de entrada:** A e B com quatro caminhos cada, um grupo duplicado cada, conteúdo renomeado e mesmo nome com hash diferente.

**Como é feito:** Executar CLI real e conferir resumo, relatório e bytes dos manifestos.

**Condições de saída e aprovação:** Totais 4/4, ausências B→A=3 e A→B=2, duplicatas 1/1; renomeado não aparece como ausente, mesmo nome com conteúdo novo aparece; entradas intactas e nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_requested_counts_and_b_absence_use_content_not_paths -v
```

<a id="comparemanifesttests-test_duplicate_lists_are_independent_and_off_by_default"></a>

## `CompareManifestTests.test_duplicate_lists_are_independent_and_off_by_default`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_duplicate_lists_are_independent_and_off_by_default`.

**Código:** [test_compare_manifests.py, linha 66](../../tests/test_compare_manifests.py#L66).

**Objetivo:** Controlar listagens A e B independentemente.

**Condições de entrada:** Manifestos com duplicatas internas em A e B.

**Como é feito:** Executar CLI nas quatro combinações de flags e ler TXT.

**Condições de saída e aprovação:** Listagens aparecem somente quando solicitadas; contagens continuam presentes em todas as combinações; grupos contêm todos os caminhos correspondentes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_duplicate_lists_are_independent_and_off_by_default -v
```

<a id="comparemanifesttests-test_duplicate_count_is_excess_copies_and_repeated_rows_are_not_files"></a>

## `CompareManifestTests.test_duplicate_count_is_excess_copies_and_repeated_rows_are_not_files`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_duplicate_count_is_excess_copies_and_repeated_rows_are_not_files`.

**Código:** [test_compare_manifests.py, linha 82](../../tests/test_compare_manifests.py#L82).

**Objetivo:** Definir duplicatas como N−1 caminhos adicionais por hash.

**Condições de entrada:** A contém três caminhos com mesmo hash, um caminho único e uma linha repetida do mesmo caminho.

**Como é feito:** Comparar e gerar listagem A.

**Condições de saída e aprovação:** Quatro arquivos distintos, duas duplicatas adicionais, um grupo com três arquivos e uma linha repetida ignorada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_duplicate_count_is_excess_copies_and_repeated_rows_are_not_files -v
```

<a id="comparemanifesttests-test_empty_bom_comments_and_checksum_syntax_without_originals"></a>

## `CompareManifestTests.test_empty_bom_comments_and_checksum_syntax_without_originals`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_empty_bom_comments_and_checksum_syntax_without_originals`.

**Código:** [test_compare_manifests.py, linha 92](../../tests/test_compare_manifests.py#L92).

**Objetivo:** Aceitar manifestos vazios, BOM, comentários e formatos de checksum usuais.

**Condições de entrada:** A vazio com comentário; B com Unicode, espaço, prefixo ./, barra invertida, checksum GNU binário e tabulação.

**Como é feito:** Comparar por API e CLI sem criar os arquivos originais; esvaziar B e comparar novamente.

**Condições de saída e aprovação:** Caminhos normalizados corretamente, 3/0 ausências, uma duplicata em B; manifestos vazios aceitos e listas sem duplicatas explicitadas.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_empty_bom_comments_and_checksum_syntax_without_originals -v
```

<a id="comparemanifesttests-test_malformed_conflicting_and_mixed_hash_rows_preserve_previous_report"></a>

## `CompareManifestTests.test_malformed_conflicting_and_mixed_hash_rows_preserve_previous_report`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_malformed_conflicting_and_mixed_hash_rows_preserve_previous_report`.

**Código:** [test_compare_manifests.py, linha 105](../../tests/test_compare_manifests.py#L105).

**Objetivo:** Recusar entradas ambíguas ou malformadas sem substituir relatório anterior.

**Condições de entrada:** TXT previous existente e B válido.

**Como é feito:** Para linha inválida, mesmo caminho com hashes conflitantes e tamanhos de hash misturados, executar CLI.

**Condições de saída e aprovação:** Retorno 2 em todos os casos; relatório previous e bytes fornecidos no manifesto permanecem intactos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_malformed_conflicting_and_mixed_hash_rows_preserve_previous_report -v
```

<a id="comparemanifesttests-test_incompatible_algorithms_are_rejected_even_when_digest_lengths_match"></a>

## `CompareManifestTests.test_incompatible_algorithms_are_rejected_even_when_digest_lengths_match`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_incompatible_algorithms_are_rejected_even_when_digest_lengths_match`.

**Código:** [test_compare_manifests.py, linha 113](../../tests/test_compare_manifests.py#L113).

**Objetivo:** Impedir comparação por conteúdo entre algoritmos incompatíveis.

**Condições de entrada:** Arquivos nomeados manifest-sha256.txt e manifest-blake2s.txt com hashes do mesmo tamanho.

**Como é feito:** Comparar por API; repetir CLI com hashes de comprimentos diferentes.

**Condições de saída e aprovação:** ValueError/retorno 2 indicando algoritmos incompatíveis; nome reconhecido e comprimento são considerados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_incompatible_algorithms_are_rejected_even_when_digest_lengths_match -v
```

<a id="comparemanifesttests-test_report_and_auxiliaries_cannot_overwrite_inputs"></a>

## `CompareManifestTests.test_report_and_auxiliaries_cannot_overwrite_inputs`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_report_and_auxiliaries_cannot_overwrite_inputs`.

**Código:** [test_compare_manifests.py, linha 123](../../tests/test_compare_manifests.py#L123).

**Objetivo:** Proteger manifestos contra saída ou auxiliares coincidentes.

**Condições de entrada:** Dois manifestos reais; entrada coincidente com relatório, .partial, .lock e hardlink quando suportado.

**Como é feito:** Solicitar relatório nos caminhos conflitantes.

**Condições de saída e aprovação:** ValueError em cada conflito; entradas originais preservadas. A variante hardlink é exercitada apenas se o filesystem permitir os.link.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_report_and_auxiliaries_cannot_overwrite_inputs -v
```

<a id="comparemanifesttests-test_publication_failure_or_changed_input_preserves_previous_report"></a>

## `CompareManifestTests.test_publication_failure_or_changed_input_preserves_previous_report`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_publication_failure_or_changed_input_preserves_previous_report`.

**Código:** [test_compare_manifests.py, linha 142](../../tests/test_compare_manifests.py#L142).

**Objetivo:** Publicar relatório somente após escrita completa e entradas estáveis.

**Condições de entrada:** Relatório previous e dois manifestos válidos.

**Como é feito:** Injetar falha em fsync; depois alterar A durante fsync do relatório parcial.

**Condições de saída e aprovação:** OSError e RuntimeError esperados, respectivamente; relatório anterior não substituído.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_publication_failure_or_changed_input_preserves_previous_report -v
```

<a id="comparemanifesttests-test_real_output_lock_rejects_concurrent_execution"></a>

## `CompareManifestTests.test_real_output_lock_rejects_concurrent_execution`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_real_output_lock_rejects_concurrent_execution`.

**Código:** [test_compare_manifests.py, linha 158](../../tests/test_compare_manifests.py#L158).

**Objetivo:** Impedir dois comparadores escrevendo no mesmo relatório.

**Condições de entrada:** Trava real do relatório mantida por ManifestCheckpoint desabilitado.

**Como é feito:** Executar subprocesso CLI com a trava ocupada.

**Condições de saída e aprovação:** Retorno 2, mensagem de execução ativa e relatório anterior preservado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_real_output_lock_rejects_concurrent_execution -v
```

<a id="comparemanifesttests-test_real_worker_creates_report_and_logs_comparison_event"></a>

## `CompareManifestTests.test_real_worker_creates_report_and_logs_comparison_event`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_real_worker_creates_report_and_logs_comparison_event`.

**Código:** [test_compare_manifests.py, linha 165](../../tests/test_compare_manifests.py#L165).

**Objetivo:** Executar comparação completa pela fila e registrar evento PREMIS.

**Condições de entrada:** JobStore e logs temporários, script real e caminho de relatório Unicode.

**Como é feito:** Enfileirar COMPARE_MANIFESTS com listagem B, iniciar Worker e aguardar done.

**Condições de saída e aprovação:** TXT gerado com lista B, contagens legíveis nos logs, evento manifest comparison apontando para o relatório; Worker encerra no cleanup.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_real_worker_creates_report_and_logs_comparison_event -v
```

<a id="comparemanifesttests-test_real_screen_defaults_flags_off_and_reaches_cli_and_report_popup"></a>

## `CompareManifestTests.test_real_screen_defaults_flags_off_and_reaches_cli_and_report_popup`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_real_screen_defaults_flags_off_and_reaches_cli_and_report_popup`.

**Código:** [test_compare_manifests.py, linha 189](../../tests/test_compare_manifests.py#L189).

**Objetivo:** Verificar opções padrão, enfileiramento e visualização do relatório.

**Condições de entrada:** Aba Tk real, manifestos temporários e enqueue simulado.

**Como é feito:** Conferir duas checkboxes desmarcadas; executar, marcar apenas A e repetir; conferir builder; gerar relatório e abrir popup real.

**Condições de saída e aprovação:** Flags começam falsas; somente --listar-duplicatas-a propagada após marcação; popup mostra relatório em Text desabilitado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_real_screen_defaults_flags_off_and_reaches_cli_and_report_popup -v
```

<a id="comparemanifesttests-test_real_menu_opens_new_comparison_tab"></a>

## `CompareManifestTests.test_real_menu_opens_new_comparison_tab`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_real_menu_opens_new_comparison_tab`.

**Código:** [test_compare_manifests.py, linha 239](../../tests/test_compare_manifests.py#L239).

**Objetivo:** Disponibilizar o novo módulo pelo menu real da aplicação.

**Condições de entrada:** MainApp com fila e logs temporários, Worker real vazio e ambiente Tk disponível.

**Como é feito:** Invocar Tarefas > Comparar manifestos.

**Condições de saída e aprovação:** Nova aba selecionada com título correto e nenhum job enfileirado até Executar; aplicação e Worker encerrados no cleanup.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_real_menu_opens_new_comparison_tab -v
```

<a id="comparemanifesttests-test_default_report_same_manifest_and_duplicate_job_validation"></a>

## `CompareManifestTests.test_default_report_same_manifest_and_duplicate_job_validation`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_default_report_same_manifest_and_duplicate_job_validation`.

**Código:** [test_compare_manifests.py, linha 262](../../tests/test_compare_manifests.py#L262).

**Objetivo:** Validar saída padrão e parâmetros da fila.

**Condições de entrada:** Dois manifestos válidos e enqueue simulado.

**Como é feito:** Enfileirar sem saída explícita, conferir flags ausentes; tentar repetir relatório ativo e opções string; comparar A consigo mesmo.

**Condições de saída e aprovação:** Saída padrão ao lado de B; listagens desabilitadas; jobs conflitantes e strings recusados; comparar o mesmo manifesto gera zero ausências nas duas direções.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_default_report_same_manifest_and_duplicate_job_validation -v
```

<a id="comparemanifesttests-test_complete_source_manifest_json_compares_with_text_and_rejects_bad_schema"></a>

## `CompareManifestTests.test_complete_source_manifest_json_compares_with_text_and_rejects_bad_schema`

**Identificador:** `test_compare_manifests.CompareManifestTests.test_complete_source_manifest_json_compares_with_text_and_rejects_bad_schema`.

**Código:** [test_compare_manifests.py, linha 285](../../tests/test_compare_manifests.py#L285).

**Objetivo:** Comparar manifesto completo de origem JSON com TXT.

**Condições de entrada:** JSON Thor versão 1 com hash SHA-256 e B em TXT.

**Como é feito:** Comparar conteúdo renomeado entre formatos; repetir com versão desconhecida, algoritmo inválido e digest inválido.

**Condições de saída e aprovação:** JSON/TXT gera três ausências em B e nenhuma em A; schemas e hashes inválidos causam ValueError.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -k CompareManifestTests.test_complete_source_manifest_json_compares_with_text_and_rejects_bad_schema -v
```
