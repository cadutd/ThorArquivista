# Integração entre scripts de preservação

[Voltar ao catálogo](README.md)

Total: **16 testes**.

## Preparação e método comuns

Pastas temporárias por teste, salvo diff em memória. Helpers criam plano backup_teste, origem src e destino Backup; BackupRunner roda diretamente. Entradas CLI são reproduzidas ajustando/restaurando sys.argv e chamando main no processo do teste; stdout/stderr são capturados. backup_verify pode executar seus scripts filhos. Não testa os painéis nem o enfileiramento desses fluxos.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -v
```

## Casos documentados

- [PreservationBackupScriptTests.test_manifest_build_covers_prefix_hidden_and_hash_algorithm](#preservationbackupscripttests-test_manifest_build_covers_prefix_hidden_and_hash_algorithm)
- [PreservationBackupScriptTests.test_manifest_build_follow_symlinks_when_available](#preservationbackupscripttests-test_manifest_build_follow_symlinks_when_available)
- [PreservationBackupScriptTests.test_manifest_diff_covers_new_changed_same_and_removed](#preservationbackupscripttests-test_manifest_diff_covers_new_changed_same_and_removed)
- [PreservationBackupScriptTests.test_backup_runner_creates_source_manifests_and_premis_events](#preservationbackupscripttests-test_backup_runner_creates_source_manifests_and_premis_events)
- [PreservationBackupScriptTests.test_backup_runner_incremental_versions_changed_and_preserves_removed](#preservationbackupscripttests-test_backup_runner_incremental_versions_changed_and_preserves_removed)
- [PreservationBackupScriptTests.test_backup_runner_pause_and_resume_via_stop_checkpoint](#preservationbackupscripttests-test_backup_runner_pause_and_resume_via_stop_checkpoint)
- [PreservationBackupScriptTests.test_backup_runner_options_ignore_hidden_and_sha512](#preservationbackupscripttests-test_backup_runner_options_ignore_hidden_and_sha512)
- [PreservationBackupScriptTests.test_backup_runner_reports_failure_for_invalid_source](#preservationbackupscripttests-test_backup_runner_reports_failure_for_invalid_source)
- [PreservationBackupScriptTests.test_backup_verify_records_fixity_event](#preservationbackupscripttests-test_backup_verify_records_fixity_event)
- [PreservationBackupScriptTests.test_validate_bag_accepts_package_created_by_build_bag](#preservationbackupscripttests-test_validate_bag_accepts_package_created_by_build_bag)
- [PreservationBackupScriptTests.test_validate_bag_reports_corrupt_and_extra_payload_files](#preservationbackupscripttests-test_validate_bag_reports_corrupt_and_extra_payload_files)
- [PreservationBackupScriptTests.test_verify_fixity_report_lists_integrity_missing_and_extra_counts](#preservationbackupscripttests-test_verify_fixity_report_lists_integrity_missing_and_extra_counts)
- [PreservationBackupScriptTests.test_verify_fixity_report_shows_zero_sections](#preservationbackupscripttests-test_verify_fixity_report_shows_zero_sections)
- [PreservationBackupScriptTests.test_verify_fixity_large_lists_are_capped_in_stdout_and_written_to_file](#preservationbackupscripttests-test_verify_fixity_large_lists_are_capped_in_stdout_and_written_to_file)
- [PreservationBackupScriptTests.test_incremental_backup_from_fixity_copies_missing_and_corrupt_records](#preservationbackupscripttests-test_incremental_backup_from_fixity_copies_missing_and_corrupt_records)
- [PreservationBackupScriptTests.test_incremental_backup_from_fixity_dry_run_does_not_copy](#preservationbackupscripttests-test_incremental_backup_from_fixity_dry_run_does_not_copy)

<a id="preservationbackupscripttests-test_manifest_build_covers_prefix_hidden_and_hash_algorithm"></a>

## `PreservationBackupScriptTests.test_manifest_build_covers_prefix_hidden_and_hash_algorithm`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_manifest_build_covers_prefix_hidden_and_hash_algorithm`.

**Código:** [test_preservation_backup_scripts.py, linha 48](../../tests/test_preservation_backup_scripts.py#L48).

**Objetivo:** Gerar manifesto com prefixo, filtro de ocultos e SHA-512.

**Condições de entrada:** Pasta temporária com visible.txt e .hidden.txt.

**Como é feito:** Chamar build_manifest com prefix=origem, algo=sha512 e ignore_hidden=True.

**Condições de saída e aprovação:** Entrada origem/visible.txt presente, origem/.hidden.txt ausente e digest visível com 128 caracteres.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_manifest_build_covers_prefix_hidden_and_hash_algorithm -v
```

<a id="preservationbackupscripttests-test_manifest_build_follow_symlinks_when_available"></a>

## `PreservationBackupScriptTests.test_manifest_build_follow_symlinks_when_available`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_manifest_build_follow_symlinks_when_available`.

**Código:** [test_preservation_backup_scripts.py, linha 60](../../tests/test_preservation_backup_scripts.py#L60).

**Objetivo:** Aplicar follow_symlinks na geração de manifesto.

**Condições de entrada:** target.txt e link simbólico link.txt criado com os.symlink real.

**Como é feito:** Gerar manifesto com follow_symlinks=False e True.

**Condições de saída e aprovação:** Link ausente sem follow e presente com follow. SKIP quando criação de symlink lança OSError ou NotImplementedError.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_manifest_build_follow_symlinks_when_available -v
```

<a id="preservationbackupscripttests-test_manifest_diff_covers_new_changed_same_and_removed"></a>

## `PreservationBackupScriptTests.test_manifest_diff_covers_new_changed_same_and_removed`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_manifest_diff_covers_new_changed_same_and_removed`.

**Código:** [test_preservation_backup_scripts.py, linha 77](../../tests/test_preservation_backup_scripts.py#L77).

**Objetivo:** Classificar diferenças entre manifestos.

**Condições de entrada:** Origem em memória a=1,b=2,c=3; destino b=old,c=3,d=4.

**Como é feito:** Chamar diff_manifests.

**Condições de saída e aprovação:** Listas exatas new=[a], changed=[b], same=[c] e removed=[d]. Não acessa disco.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_manifest_diff_covers_new_changed_same_and_removed -v
```

<a id="preservationbackupscripttests-test_backup_runner_creates_source_manifests_and_premis_events"></a>

## `PreservationBackupScriptTests.test_backup_runner_creates_source_manifests_and_premis_events`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_backup_runner_creates_source_manifests_and_premis_events`.

**Código:** [test_preservation_backup_scripts.py, linha 88](../../tests/test_preservation_backup_scripts.py#L88).

**Objetivo:** Criar backup inicial com manifesto por origem e eventos PREMIS.

**Condições de entrada:** Plano backup_teste, origem src/a.txt=alpha e log PREMIS temporário.

**Como é feito:** Executar BackupRunner; inspecionar destino, manifesto e JSONL.

**Condições de saída e aprovação:** Retorno 0; origem/a.txt=alpha, manifesto inclui a; sem estrutura BagIt na raiz (bagit/bag-info/tagmanifest/data); eventos BACKUP_STARTED e BACKUP_COMPLETED presentes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_backup_runner_creates_source_manifests_and_premis_events -v
```

<a id="preservationbackupscripttests-test_backup_runner_incremental_versions_changed_and_preserves_removed"></a>

## `PreservationBackupScriptTests.test_backup_runner_incremental_versions_changed_and_preserves_removed`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_backup_runner_incremental_versions_changed_and_preserves_removed`.

**Código:** [test_preservation_backup_scripts.py, linha 112](../../tests/test_preservation_backup_scripts.py#L112).

**Objetivo:** Versionar alterados e preservar removidos durante incremental.

**Condições de entrada:** Backup inicial com a.txt=alpha e remove.txt=keep old.

**Como é feito:** Alterar a para alpha changed, excluir remove e executar novo backup.

**Condições de saída e aprovação:** Ambas as execuções retornam 0; destino a atualizado, removido preservado e listado no manifesto; exatamente uma versão de a com alpha.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_backup_runner_incremental_versions_changed_and_preserves_removed -v
```

<a id="preservationbackupscripttests-test_backup_runner_pause_and_resume_via_stop_checkpoint"></a>

## `PreservationBackupScriptTests.test_backup_runner_pause_and_resume_via_stop_checkpoint`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_backup_runner_pause_and_resume_via_stop_checkpoint`.

**Código:** [test_preservation_backup_scripts.py, linha 135](../../tests/test_preservation_backup_scripts.py#L135).

**Objetivo:** Parar cooperativamente por STOP e retomar checkpoint.

**Condições de entrada:** Plano com a.txt e arquivo thor-backup/checkpoints/STOP criado antes da execução.

**Como é feito:** Executar backup, ler estado; excluir STOP e repetir com resume=True.

**Condições de saída e aprovação:** Primeira chamada retorna 75 e PAUSED; segunda retorna 0 e checkpoint COMPLETED.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_backup_runner_pause_and_resume_via_stop_checkpoint -v
```

<a id="preservationbackupscripttests-test_backup_runner_options_ignore_hidden_and_sha512"></a>

## `PreservationBackupScriptTests.test_backup_runner_options_ignore_hidden_and_sha512`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_backup_runner_options_ignore_hidden_and_sha512`.

**Código:** [test_preservation_backup_scripts.py, linha 156](../../tests/test_preservation_backup_scripts.py#L156).

**Objetivo:** Aplicar SHA-512 e filtro de ocultos no backup.

**Condições de entrada:** Origem com visible.txt e .hidden.txt; opções sha512, ignore_hidden=True e follow_symlinks=False.

**Como é feito:** Executar BackupRunner e ler manifest-sha512.txt da origem.

**Condições de saída e aprovação:** Retorno 0, manifesto existente, visível listado, oculto ausente e hash com 128 caracteres.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_backup_runner_options_ignore_hidden_and_sha512 -v
```

<a id="preservationbackupscripttests-test_backup_runner_reports_failure_for_invalid_source"></a>

## `PreservationBackupScriptTests.test_backup_runner_reports_failure_for_invalid_source`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_backup_runner_reports_failure_for_invalid_source`.

**Código:** [test_preservation_backup_scripts.py, linha 173](../../tests/test_preservation_backup_scripts.py#L173).

**Objetivo:** Registrar erro para origem inválida.

**Condições de entrada:** Plano aponta para pasta missing inexistente.

**Como é feito:** Executar BackupRunner e ler estado backup_teste.state.json.

**Condições de saída e aprovação:** Retorno 2 e status FAILED.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_backup_runner_reports_failure_for_invalid_source -v
```

<a id="preservationbackupscripttests-test_backup_verify_records_fixity_event"></a>

## `PreservationBackupScriptTests.test_backup_verify_records_fixity_event`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_backup_verify_records_fixity_event`.

**Código:** [test_preservation_backup_scripts.py, linha 186](../../tests/test_preservation_backup_scripts.py#L186).

**Objetivo:** Emitir evento de fixidez ao verificar backup íntegro.

**Condições de entrada:** Backup válido com a.txt=alpha e caminho temporário verify.jsonl.

**Como é feito:** Ajustar sys.argv para backup_verify e chamar main com saída capturada; ler último evento.

**Condições de saída e aprovação:** Retorno 0, eventType=FIXITY_CHECK e eventOutcome=success.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_backup_verify_records_fixity_event -v
```

<a id="preservationbackupscripttests-test_validate_bag_accepts_package_created_by_build_bag"></a>

## `PreservationBackupScriptTests.test_validate_bag_accepts_package_created_by_build_bag`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_validate_bag_accepts_package_created_by_build_bag`.

**Código:** [test_preservation_backup_scripts.py, linha 210](../../tests/test_preservation_backup_scripts.py#L210).

**Objetivo:** Integrar geração e validação de pacote BagIt.

**Condições de entrada:** Origem temporária com a.txt e sub/b.txt.

**Como é feito:** Chamar build_bag com sha256 e tagmanifest=True; chamar main do validador no mesmo processo e capturar stdout.

**Condições de saída e aprovação:** Retorno 0, VÁLIDO, dois payloads e três tags íntegros e zero extras.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_validate_bag_accepts_package_created_by_build_bag -v
```

<a id="preservationbackupscripttests-test_validate_bag_reports_corrupt_and_extra_payload_files"></a>

## `PreservationBackupScriptTests.test_validate_bag_reports_corrupt_and_extra_payload_files`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_validate_bag_reports_corrupt_and_extra_payload_files`.

**Código:** [test_preservation_backup_scripts.py, linha 239](../../tests/test_preservation_backup_scripts.py#L239).

**Objetivo:** Detectar payload corrompido e extra em pacote gerado.

**Condições de entrada:** BagIt SHA-256 inicialmente válido com a.txt.

**Como é feito:** Alterar data/a para changed, criar data/extra e chamar main do validador capturando saída.

**Condições de saída e aprovação:** Retorno 2, INVÁLIDO, um payload corrompido e um extra; saída contém data/a.txt :: MISMATCH e data/extra.txt.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_validate_bag_reports_corrupt_and_extra_payload_files -v
```

<a id="preservationbackupscripttests-test_verify_fixity_report_lists_integrity_missing_and_extra_counts"></a>

## `PreservationBackupScriptTests.test_verify_fixity_report_lists_integrity_missing_and_extra_counts`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_verify_fixity_report_lists_integrity_missing_and_extra_counts`.

**Código:** [test_preservation_backup_scripts.py, linha 270](../../tests/test_preservation_backup_scripts.py#L270).

**Objetivo:** Listar íntegros, corrompidos, ausentes e extras na fixidez.

**Condições de entrada:** ok íntegro, bad alterado após gerar hash, extra e entrada missing no manifesto; manifesto dentro da raiz.

**Como é feito:** Invocar main do verificador com sys.argv e --report-extras; capturar stdout.

**Condições de saída e aprovação:** Retorno 1; uma ocorrência de cada categoria, caminhos missing/bad/extra presentes e manifesto não listado como extra.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_verify_fixity_report_lists_integrity_missing_and_extra_counts -v
```

<a id="preservationbackupscripttests-test_verify_fixity_report_shows_zero_sections"></a>

## `PreservationBackupScriptTests.test_verify_fixity_report_shows_zero_sections`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_verify_fixity_report_shows_zero_sections`.

**Código:** [test_preservation_backup_scripts.py, linha 319](../../tests/test_preservation_backup_scripts.py#L319).

**Objetivo:** Mostrar seções vazias e omitir registros OK no TSV.

**Condições de entrada:** Um ok.txt íntegro e manifesto; caminho explícito de relatório.

**Como é feito:** Chamar main do verificador e ler stdout/TXT.

**Condições de saída e aprovação:** Retorno 0, um íntegro e zeros nas demais categorias; seções vazias exibem Nenhum; TXT tem cabeçalho TSV e aviso de omissão de OK, sem linha OK do arquivo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_verify_fixity_report_shows_zero_sections -v
```

<a id="preservationbackupscripttests-test_verify_fixity_large_lists_are_capped_in_stdout_and_written_to_file"></a>

## `PreservationBackupScriptTests.test_verify_fixity_large_lists_are_capped_in_stdout_and_written_to_file`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_verify_fixity_large_lists_are_capped_in_stdout_and_written_to_file`.

**Código:** [test_preservation_backup_scripts.py, linha 362](../../tests/test_preservation_backup_scripts.py#L362).

**Objetivo:** Compactar listas no stdout mantendo relatório completo.

**Condições de entrada:** Manifesto com cinco arquivos missing_0 até missing_4 inexistentes e limite de lista=2.

**Como é feito:** Chamar main com --max-list-items 2 e saída TXT explícita.

**Condições de saída e aprovação:** Retorno 1; stdout contém missing_0/1 e aviso de três omitidos, não contém missing_4 e informa caminho do TXT; TXT contém missing_4 humano e TSV MISSING.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_verify_fixity_large_lists_are_capped_in_stdout_and_written_to_file -v
```

<a id="preservationbackupscripttests-test_incremental_backup_from_fixity_copies_missing_and_corrupt_records"></a>

## `PreservationBackupScriptTests.test_incremental_backup_from_fixity_copies_missing_and_corrupt_records`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_incremental_backup_from_fixity_copies_missing_and_corrupt_records`.

**Código:** [test_preservation_backup_scripts.py, linha 403](../../tests/test_preservation_backup_scripts.py#L403).

**Objetivo:** Aplicar incremental aos estados acionáveis e preservar extras.

**Condições de entrada:** Relatório sintético TSV com CORRUPT a, MISSING b, ERROR c, EXTRA extra e OK; origem com a/b/c; destino com a antigo e extra.

**Como é feito:** Chamar main do incremental no processo do teste com relatório de saída explícito.

**Condições de saída e aprovação:** Retorno 0; a/b/c copiados com conteúdo esperado, extra permanece; relatório informa três copiados, um OK ignorado e um EXTRA ignorado. Hashes do TSV são strings sintéticas; não comprova validação pós-cópia nem integração com Worker.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_incremental_backup_from_fixity_copies_missing_and_corrupt_records -v
```

<a id="preservationbackupscripttests-test_incremental_backup_from_fixity_dry_run_does_not_copy"></a>

## `PreservationBackupScriptTests.test_incremental_backup_from_fixity_dry_run_does_not_copy`

**Identificador:** `test_preservation_backup_scripts.PreservationBackupScriptTests.test_incremental_backup_from_fixity_dry_run_does_not_copy`.

**Código:** [test_preservation_backup_scripts.py, linha 458](../../tests/test_preservation_backup_scripts.py#L458).

**Objetivo:** Simular incremental sem copiar dados.

**Condições de entrada:** Relatório TSV com somente MISSING a e arquivo a existente na origem; destino vazio.

**Como é feito:** Chamar main do incremental com --dry-run e relatório de aplicação explícito.

**Condições de saída e aprovação:** Retorno 0, a não criado no destino; relatório indica Modo simulação: sim e zero registros OK ignorados. O relatório de aplicação é gravado mesmo no dry-run.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_scripts.py -k PreservationBackupScriptTests.test_incremental_backup_from_fixity_dry_run_does_not_copy -v
```
