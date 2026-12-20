# Layout e relatórios do backup

[Voltar ao catálogo](README.md)

Total: **11 testes**.

## Preparação e método comuns

O helper plan() cria duas origens documentos/imagens com sub/arquivo.txt e um plano acervo em TemporaryDirectory. BackupRunner roda diretamente; backup_verify e backup_report rodam em subprocessos nos cenários que os chamam. Outros cenários validam funções ou callbacks isolados com mocks. Não monta Tk real.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -v
```

## Casos documentados

- [PreservationBackupLayoutTests.test_two_origins_have_independent_relative_manifests_and_history](#preservationbackuplayouttests-test_two_origins_have_independent_relative_manifests_and_history)
- [PreservationBackupLayoutTests.test_verification_detects_all_origins_and_sha512_without_algorithm_argument](#preservationbackuplayouttests-test_verification_detects_all_origins_and_sha512_without_algorithm_argument)
- [PreservationBackupLayoutTests.test_empty_origin_has_manifest_and_can_be_verified](#preservationbackuplayouttests-test_empty_origin_has_manifest_and_can_be_verified)
- [PreservationBackupLayoutTests.test_final_report_is_readable_and_matches_incremental_results](#preservationbackuplayouttests-test_final_report_is_readable_and_matches_incremental_results)
- [PreservationBackupLayoutTests.test_verification_fails_when_one_expected_manifest_is_missing](#preservationbackuplayouttests-test_verification_fails_when_one_expected_manifest_is_missing)
- [PreservationBackupLayoutTests.test_stop_with_only_unchanged_files_and_resume_rechecks_changed_source](#preservationbackuplayouttests-test_stop_with_only_unchanged_files_and_resume_rechecks_changed_source)
- [PreservationBackupLayoutTests.test_pause_and_resume_with_two_origins_preserves_completed_copies](#preservationbackuplayouttests-test_pause_and_resume_with_two_origins_preserves_completed_copies)
- [PreservationBackupLayoutTests.test_old_destination_and_checkpoint_are_untouched](#preservationbackuplayouttests-test_old_destination_and_checkpoint_are_untouched)
- [PreservationBackupLayoutTests.test_reserved_and_colliding_names_are_rejected](#preservationbackuplayouttests-test_reserved_and_colliding_names_are_rejected)
- [PreservationBackupLayoutTests.test_destination_inside_source_is_rejected_without_creating_backup](#preservationbackuplayouttests-test_destination_inside_source_is_rejected_without_creating_backup)
- [PreservationBackupLayoutTests.test_gui_and_worker_leave_algorithm_detection_to_verifier](#preservationbackuplayouttests-test_gui_and_worker_leave_algorithm_detection_to_verifier)

<a id="preservationbackuplayouttests-test_two_origins_have_independent_relative_manifests_and_history"></a>

## `PreservationBackupLayoutTests.test_two_origins_have_independent_relative_manifests_and_history`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_two_origins_have_independent_relative_manifests_and_history`.

**Código:** [test_preservation_backup_layout.py, linha 49](../../tests/test_preservation_backup_layout.py#L49).

**Objetivo:** Separar manifestos relativos e histórico de duas origens.

**Condições de entrada:** Plano acervo com documentos e imagens; cada origem tem sub/arquivo.txt com seu nome como conteúdo.

**Como é feito:** Executar BackupRunner, ler manifestos atuais e históricos; chamar backup_verify e backup_report reais em subprocessos.

**Condições de saída e aprovação:** Backup/verificação/relatório retornam 0; diretório contém documentos/imagens/thor-backup; hashes e caminhos relativos corretos, alteracoes.json existe, sem verify* dentro da origem copiada e JSON informa dois manifestos históricos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_two_origins_have_independent_relative_manifests_and_history -v
```

<a id="preservationbackuplayouttests-test_verification_detects_all_origins_and_sha512_without_algorithm_argument"></a>

## `PreservationBackupLayoutTests.test_verification_detects_all_origins_and_sha512_without_algorithm_argument`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_verification_detects_all_origins_and_sha512_without_algorithm_argument`.

**Código:** [test_preservation_backup_layout.py, linha 70](../../tests/test_preservation_backup_layout.py#L70).

**Objetivo:** Detectar SHA-512 e verificar todas as origens automaticamente.

**Condições de entrada:** Plano com duas origens usando SHA-512, sem argumento algo para o verificador.

**Como é feito:** Executar backup e verificação íntegra; corromper documentos e remover arquivo de imagens; verificar com log PREMIS; tentar --algo md5.

**Condições de saída e aprovação:** Primeiras chamadas retornam 0; divergências retornam não zero e dois eventos failure; filtro MD5 ausente retorna 2.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_verification_detects_all_origins_and_sha512_without_algorithm_argument -v
```

<a id="preservationbackuplayouttests-test_empty_origin_has_manifest_and_can_be_verified"></a>

## `PreservationBackupLayoutTests.test_empty_origin_has_manifest_and_can_be_verified`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_empty_origin_has_manifest_and_can_be_verified`.

**Código:** [test_preservation_backup_layout.py, linha 86](../../tests/test_preservation_backup_layout.py#L86).

**Objetivo:** Aceitar origens vazias e reportar seções zero.

**Condições de entrada:** Plano de duas origens; arquivos removidos antes do primeiro backup.

**Como é feito:** Executar backup, ler manifestos, verificar backup e inspecionar relatório TXT.

**Condições de saída e aprovação:** Backup e verificação retornam 0; manifestos existentes e vazios; relatório com total 0 e seções de novos/falhas exibindo Nenhum.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_empty_origin_has_manifest_and_can_be_verified -v
```

<a id="preservationbackuplayouttests-test_final_report_is_readable_and_matches_incremental_results"></a>

## `PreservationBackupLayoutTests.test_final_report_is_readable_and_matches_incremental_results`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_final_report_is_readable_and_matches_incremental_results`.

**Código:** [test_preservation_backup_layout.py, linha 103](../../tests/test_preservation_backup_layout.py#L103).

**Objetivo:** Produzir relatório incremental coerente com arquivos novos, alterados, iguais e removidos.

**Condições de entrada:** Backup inicial com documentos/imagens e removido.txt; depois removido excluído, arquivo de documentos alterado e novo adicionado.

**Como é feito:** Executar incremental; obter relatório pelo checkpoint; inspecionar TXT e evento PREMIS final.

**Condições de saída e aprovação:** Retorno 0; TXT tem quatro registros, 1 novo, 1 alterado, 1 igual, 1 removido preservado, 2 cópias conferidas, zero falhas; hashes antigos/novos e caminho de versão presentes; não há CSV; PREMIS referencia TXT.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_final_report_is_readable_and_matches_incremental_results -v
```

<a id="preservationbackuplayouttests-test_verification_fails_when_one_expected_manifest_is_missing"></a>

## `PreservationBackupLayoutTests.test_verification_fails_when_one_expected_manifest_is_missing`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_verification_fails_when_one_expected_manifest_is_missing`.

**Código:** [test_preservation_backup_layout.py, linha 140](../../tests/test_preservation_backup_layout.py#L140).

**Objetivo:** Falhar se faltar um manifesto esperado de origem.

**Condições de entrada:** Backup válido de duas origens.

**Como é feito:** Excluir manifesto de imagens e chamar backup_verify real.

**Condições de saída e aprovação:** Código de retorno 2.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_verification_fails_when_one_expected_manifest_is_missing -v
```

<a id="preservationbackuplayouttests-test_stop_with_only_unchanged_files_and_resume_rechecks_changed_source"></a>

## `PreservationBackupLayoutTests.test_stop_with_only_unchanged_files_and_resume_rechecks_changed_source`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_stop_with_only_unchanged_files_and_resume_rechecks_changed_source`.

**Código:** [test_preservation_backup_layout.py, linha 148](../../tests/test_preservation_backup_layout.py#L148).

**Objetivo:** Respeitar STOP mesmo sem mudanças e reavaliar origem ao retomar.

**Condições de entrada:** Backup inicial concluído; STOP criado; arquivos inicialmente inalterados.

**Como é feito:** Executar até pausa; alterar arquivo de documentos para nova versão, retirar STOP e executar com resume=True.

**Condições de saída e aprovação:** Retorno inicial 75 e PAUSED; retomada retorna 0, destino atualizado e exatamente uma versão anterior com conteúdo documentos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_stop_with_only_unchanged_files_and_resume_rechecks_changed_source -v
```

<a id="preservationbackuplayouttests-test_pause_and_resume_with_two_origins_preserves_completed_copies"></a>

## `PreservationBackupLayoutTests.test_pause_and_resume_with_two_origins_preserves_completed_copies`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_pause_and_resume_with_two_origins_preserves_completed_copies`.

**Código:** [test_preservation_backup_layout.py, linha 166](../../tests/test_preservation_backup_layout.py#L166).

**Objetivo:** Retomar plano de duas origens sem gerar versões indevidas.

**Condições de entrada:** Plano novo e STOP existente antes da execução.

**Como é feito:** Executar até pausa, remover STOP, retomar e verificar por subprocesso.

**Condições de saída e aprovação:** Retorno 75/PAUSED inicialmente; resume e verificação retornam 0; nenhuma versão TXT criada. O método não conta explicitamente cópias já realizadas antes da pausa.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_pause_and_resume_with_two_origins_preserves_completed_copies -v
```

<a id="preservationbackuplayouttests-test_old_destination_and_checkpoint_are_untouched"></a>

## `PreservationBackupLayoutTests.test_old_destination_and_checkpoint_are_untouched`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_old_destination_and_checkpoint_are_untouched`.

**Código:** [test_preservation_backup_layout.py, linha 181](../../tests/test_preservation_backup_layout.py#L181).

**Objetivo:** Preservar destino e checkpoint de layout antigo.

**Condições de entrada:** Destino com manifesto legado contendo anterior e checkpoint PAUSED que referencia esse arquivo.

**Como é feito:** Executar backup sem e com resume, comparando os bytes originais após cada tentativa.

**Condições de saída e aprovação:** Ambas retornam 2; checkpoint e manifesto intactos e pasta documentos não é criada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_old_destination_and_checkpoint_are_untouched -v
```

<a id="preservationbackuplayouttests-test_reserved_and_colliding_names_are_rejected"></a>

## `PreservationBackupLayoutTests.test_reserved_and_colliding_names_are_rejected`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_reserved_and_colliding_names_are_rejected`.

**Código:** [test_preservation_backup_layout.py, linha 198](../../tests/test_preservation_backup_layout.py#L198).

**Objetivo:** Rejeitar nomes reservados e colisões após normalização.

**Condições de entrada:** Nomes thor-backup, par Docs/docs e par meus docs/meus/docs.

**Como é feito:** Chamar normalize_sources para cada conjunto em subtestes.

**Condições de saída e aprovação:** Todos geram ValueError; cenário de validação em memória, sem cópia real.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_reserved_and_colliding_names_are_rejected -v
```

<a id="preservationbackuplayouttests-test_destination_inside_source_is_rejected_without_creating_backup"></a>

## `PreservationBackupLayoutTests.test_destination_inside_source_is_rejected_without_creating_backup`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_destination_inside_source_is_rejected_without_creating_backup`.

**Código:** [test_preservation_backup_layout.py, linha 203](../../tests/test_preservation_backup_layout.py#L203).

**Objetivo:** Recusar destino dentro da origem sem criar repositório.

**Condições de entrada:** Plano cuja origem é a raiz temporária e destino é Backup dentro dela.

**Como é feito:** Executar BackupRunner.

**Condições de saída e aprovação:** Retorno 2 e destino Backup inexistente.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_destination_inside_source_is_rejected_without_creating_backup -v
```

<a id="preservationbackuplayouttests-test_gui_and_worker_leave_algorithm_detection_to_verifier"></a>

## `PreservationBackupLayoutTests.test_gui_and_worker_leave_algorithm_detection_to_verifier`

**Identificador:** `test_preservation_backup_layout.PreservationBackupLayoutTests.test_gui_and_worker_leave_algorithm_detection_to_verifier`.

**Código:** [test_preservation_backup_layout.py, linha 212](../../tests/test_preservation_backup_layout.py#L212).

**Objetivo:** Deixar detecção de algoritmo para o verificador por padrão.

**Condições de entrada:** Variável de destino E:/Backup; teste de existência de pasta e diálogo simulados.

**Como é feito:** Chamar _enqueue_verify; gerar argv sem algo e com algo=sha512 explícito.

**Condições de saída e aprovação:** Tipo BACKUP_VERIFY, payload e argv padrão sem algo/--algo; caso explícito inclui --algo sha512.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -k PreservationBackupLayoutTests.test_gui_and_worker_leave_algorithm_detection_to_verifier -v
```
