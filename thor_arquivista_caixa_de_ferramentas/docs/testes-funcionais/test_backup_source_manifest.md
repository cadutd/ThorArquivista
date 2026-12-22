# Backup: manifesto completo de origem e ordem das cópias

[Voltar ao catálogo](README.md)

Total: **13 testes**.

## Preparação e método comuns

Arquivos, manifestos e checkpoints reais em TemporaryDirectory. STOP pausa após primeira cópia; cache SQLite é removido em um caso e hash de origem é instrumentado/proibido para provar ausência de releitura. Corrompe manifesto, vínculo de execução, destino e origem em cenários isolados. Publicação JSON recebe falha injetada; nenhuma medição física de SSD ou estimativa de tempo é inferida.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -v
```

## Casos documentados

- [BackupSourceManifestTests.test_complete_manifest_is_saved_before_copy_and_resume_skips_source_hashes](#backupsourcemanifesttests-test_complete_manifest_is_saved_before_copy_and_resume_skips_source_hashes)
- [BackupSourceManifestTests.test_changed_new_and_removed_sources_refresh_only_required_hashes](#backupsourcemanifesttests-test_changed_new_and_removed_sources_refresh_only_required_hashes)
- [BackupSourceManifestTests.test_corrupted_manifest_is_rejected_and_source_is_recalculated](#backupsourcemanifesttests-test_corrupted_manifest_is_rejected_and_source_is_recalculated)
- [BackupSourceManifestTests.test_missing_manifest_and_legacy_checkpoint_fall_back_safely](#backupsourcemanifesttests-test_missing_manifest_and_legacy_checkpoint_fall_back_safely)
- [BackupSourceManifestTests.test_valid_checksum_cannot_reuse_manifest_from_another_execution](#backupsourcemanifesttests-test_valid_checksum_cannot_reuse_manifest_from_another_execution)
- [BackupSourceManifestTests.test_protected_resume_uses_manifest_even_if_sqlite_cache_is_missing](#backupsourcemanifesttests-test_protected_resume_uses_manifest_even_if_sqlite_cache_is_missing)
- [BackupSourceManifestTests.test_restart_recalculates_instead_of_using_previous_execution](#backupsourcemanifesttests-test_restart_recalculates_instead_of_using_previous_execution)
- [BackupSourceManifestTests.test_snapshot_publication_failure_prevents_any_copy](#backupsourcemanifesttests-test_snapshot_publication_failure_prevents_any_copy)
- [BackupSourceManifestTests.test_copy_ordinals_include_repairs_and_percentage_counts_confirmed_copies](#backupsourcemanifesttests-test_copy_ordinals_include_repairs_and_percentage_counts_confirmed_copies)
- [BackupSourceManifestTests.test_unchanged_destination_needs_no_copy_and_still_gets_verified](#backupsourcemanifesttests-test_unchanged_destination_needs_no_copy_and_still_gets_verified)
- [BackupSourceManifestTests.test_source_change_during_resumed_copy_is_detected_after_manifest_reuse](#backupsourcemanifesttests-test_source_change_during_resumed_copy_is_detected_after_manifest_reuse)
- [BackupSourceManifestTests.test_multiple_roots_and_empty_source_reuse_complete_manifest](#backupsourcemanifesttests-test_multiple_roots_and_empty_source_reuse_complete_manifest)
- [BackupSourceManifestTests.test_rounded_percentage_never_says_complete_while_files_remain](#backupsourcemanifesttests-test_rounded_percentage_never_says_complete_while_files_remain)

<a id="backupsourcemanifesttests-test_complete_manifest_is_saved_before_copy_and_resume_skips_source_hashes"></a>

## `BackupSourceManifestTests.test_complete_manifest_is_saved_before_copy_and_resume_skips_source_hashes`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_complete_manifest_is_saved_before_copy_and_resume_skips_source_hashes`.

**Código:** [test_backup_source_manifest.py, linha 62](../../tests/test_backup_source_manifest.py#L62).

**Objetivo:** Reutilizar manifesto completo sem reler o conteúdo da origem na retomada.

**Condições de entrada:** Três arquivos; backup sem proteção abrupta pausado por STOP após primeira cópia.

**Como é feito:** Conferir três entradas no manifesto completo e apenas uma no manifesto do destino; retomar com digest_file da origem proibido e comparar bytes/mtime do manifesto completo.

**Condições de saída e aprovação:** Retorno 0, mesmo run_id, três hashes reutilizados e zero recalculados; duas cópias restantes numeradas 1/2 e 2/2; manifesto não regravado, sem SQLite/diário por arquivo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_complete_manifest_is_saved_before_copy_and_resume_skips_source_hashes -v
```

<a id="backupsourcemanifesttests-test_changed_new_and_removed_sources_refresh_only_required_hashes"></a>

## `BackupSourceManifestTests.test_changed_new_and_removed_sources_refresh_only_required_hashes`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_changed_new_and_removed_sources_refresh_only_required_hashes`.

**Código:** [test_backup_source_manifest.py, linha 81](../../tests/test_backup_source_manifest.py#L81).

**Objetivo:** Recalcular somente arquivos novos/alterados e refletir exclusões da seleção.

**Condições de entrada:** Manifesto completo de a/b/c e cópia de a confirmada.

**Como é feito:** Alterar b, remover c, adicionar d; retomar instrumentando digest_file da origem.

**Condições de saída e aprovação:** Somente b e d têm hash calculado; manifesto completo contém a/b/d e cópias finais correspondem à origem.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_changed_new_and_removed_sources_refresh_only_required_hashes -v
```

<a id="backupsourcemanifesttests-test_corrupted_manifest_is_rejected_and_source_is_recalculated"></a>

## `BackupSourceManifestTests.test_corrupted_manifest_is_rejected_and_source_is_recalculated`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_corrupted_manifest_is_rejected_and_source_is_recalculated`.

**Código:** [test_backup_source_manifest.py, linha 94](../../tests/test_backup_source_manifest.py#L94).

**Objetivo:** Recusar manifesto completo com checksum inválido.

**Condições de entrada:** Backup pausado sem cache SQLite.

**Como é feito:** Sobrescrever manifesto com bytes corrompidos e retomar instrumentando hashes.

**Condições de saída e aprovação:** Aviso de checksum divergente; três hashes recalculados, retorno 0 e dados copiados corretamente.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_corrupted_manifest_is_rejected_and_source_is_recalculated -v
```

<a id="backupsourcemanifesttests-test_missing_manifest_and_legacy_checkpoint_fall_back_safely"></a>

## `BackupSourceManifestTests.test_missing_manifest_and_legacy_checkpoint_fall_back_safely`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_missing_manifest_and_legacy_checkpoint_fall_back_safely`.

**Código:** [test_backup_source_manifest.py, linha 104](../../tests/test_backup_source_manifest.py#L104).

**Objetivo:** Aceitar checkpoint legado sem manifesto completo.

**Condições de entrada:** Backup pausado com checkpoint seguro.

**Como é feito:** Excluir manifesto completo e remover sua referência do estado; retomar contando hashes.

**Condições de saída e aprovação:** Aviso de manifesto não registrado; três hashes calculados, manifesto completo criado e cópias corretas.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_missing_manifest_and_legacy_checkpoint_fall_back_safely -v
```

<a id="backupsourcemanifesttests-test_valid_checksum_cannot_reuse_manifest_from_another_execution"></a>

## `BackupSourceManifestTests.test_valid_checksum_cannot_reuse_manifest_from_another_execution`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_valid_checksum_cannot_reuse_manifest_from_another_execution`.

**Código:** [test_backup_source_manifest.py, linha 117](../../tests/test_backup_source_manifest.py#L117).

**Objetivo:** Validar vínculo de execução além da integridade do arquivo.

**Condições de entrada:** Backup pausado com manifesto completo.

**Como é feito:** Alterar campo execution e atualizar checksum no estado; retomar instrumentando cálculo.

**Condições de saída e aprovação:** Manifesto incompatível é recusado; três hashes recalculados e backup concluído corretamente.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_valid_checksum_cannot_reuse_manifest_from_another_execution -v
```

<a id="backupsourcemanifesttests-test_protected_resume_uses_manifest_even_if_sqlite_cache_is_missing"></a>

## `BackupSourceManifestTests.test_protected_resume_uses_manifest_even_if_sqlite_cache_is_missing`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_protected_resume_uses_manifest_even_if_sqlite_cache_is_missing`.

**Código:** [test_backup_source_manifest.py, linha 132](../../tests/test_backup_source_manifest.py#L132).

**Objetivo:** Reutilizar manifesto completo no modo protegido independentemente do cache SQLite.

**Condições de entrada:** Backup protegido pausado após a primeira cópia.

**Como é feito:** Remover SQLite de hashes de origem e retomar proibindo digest_file da origem.

**Condições de saída e aprovação:** Retorno 0, zero hashes recalculados e cópias corretas.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_protected_resume_uses_manifest_even_if_sqlite_cache_is_missing -v
```

<a id="backupsourcemanifesttests-test_restart_recalculates_instead_of_using_previous_execution"></a>

## `BackupSourceManifestTests.test_restart_recalculates_instead_of_using_previous_execution`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_restart_recalculates_instead_of_using_previous_execution`.

**Código:** [test_backup_source_manifest.py, linha 145](../../tests/test_backup_source_manifest.py#L145).

**Objetivo:** Preservar a semântica de Reiniciar como nova varredura.

**Condições de entrada:** Execução pausada com manifesto completo válido.

**Como é feito:** Executar novamente com resume falso e contar hashes de origem.

**Condições de saída e aprovação:** Novo run_id, três hashes recalculados e cópias corretas; manifesto antigo não é reaproveitado pela nova execução.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_restart_recalculates_instead_of_using_previous_execution -v
```

<a id="backupsourcemanifesttests-test_snapshot_publication_failure_prevents_any_copy"></a>

## `BackupSourceManifestTests.test_snapshot_publication_failure_prevents_any_copy`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_snapshot_publication_failure_prevents_any_copy`.

**Código:** [test_backup_source_manifest.py, linha 154](../../tests/test_backup_source_manifest.py#L154).

**Objetivo:** Não iniciar cópias se o manifesto completo não puder ser publicado.

**Condições de entrada:** Backup novo com três arquivos.

**Como é feito:** Injetar OSError em write_json do manifesto completo e instrumentar copy_file.

**Condições de saída e aprovação:** Retorno 2, nenhuma cópia iniciada, manifesto ausente e estado FAILED.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_snapshot_publication_failure_prevents_any_copy -v
```

<a id="backupsourcemanifesttests-test_copy_ordinals_include_repairs_and_percentage_counts_confirmed_copies"></a>

## `BackupSourceManifestTests.test_copy_ordinals_include_repairs_and_percentage_counts_confirmed_copies`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_copy_ordinals_include_repairs_and_percentage_counts_confirmed_copies`.

**Código:** [test_backup_source_manifest.py, linha 162](../../tests/test_backup_source_manifest.py#L162).

**Objetivo:** Contar apenas transferências necessárias incluindo reparo de destino.

**Condições de entrada:** Backup anterior concluído; b da origem alterado e a do destino corrompido.

**Como é feito:** Executar novo incremental e inspecionar log com progresso.

**Condições de saída e aprovação:** Duas cópias: a como 1/2, b como 2/2; percentuais 0%, 50% e 100%, faltam zero; nenhuma terceira cópia e bytes finais corretos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_copy_ordinals_include_repairs_and_percentage_counts_confirmed_copies -v
```

<a id="backupsourcemanifesttests-test_unchanged_destination_needs_no_copy_and_still_gets_verified"></a>

## `BackupSourceManifestTests.test_unchanged_destination_needs_no_copy_and_still_gets_verified`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_unchanged_destination_needs_no_copy_and_still_gets_verified`.

**Código:** [test_backup_source_manifest.py, linha 176](../../tests/test_backup_source_manifest.py#L176).

**Objetivo:** Distinguir conferência de destino e transferência efetiva.

**Condições de entrada:** Backup anterior concluído sem alterações.

**Como é feito:** Executar novo incremental com copy_file proibido.

**Condições de saída e aprovação:** Retorno 0, zero arquivos a copiar e conferência do destino chega a 100%, sem mensagem Copiando arquivo.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_unchanged_destination_needs_no_copy_and_still_gets_verified -v
```

<a id="backupsourcemanifesttests-test_source_change_during_resumed_copy_is_detected_after_manifest_reuse"></a>

## `BackupSourceManifestTests.test_source_change_during_resumed_copy_is_detected_after_manifest_reuse`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_source_change_during_resumed_copy_is_detected_after_manifest_reuse`.

**Código:** [test_backup_source_manifest.py, linha 185](../../tests/test_backup_source_manifest.py#L185).

**Objetivo:** Detectar alterações de origem durante cópia mesmo reutilizando manifesto.

**Condições de entrada:** Backup pausado com manifesto completo válido.

**Como é feito:** Retomar proibindo recálculo inicial; ao copiar b, alterar a na origem.

**Condições de saída e aprovação:** Retorno 2, mensagem Origem alterada durante o backup e estado FAILED; reutilização não remove a checagem final de metadados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_source_change_during_resumed_copy_is_detected_after_manifest_reuse -v
```

<a id="backupsourcemanifesttests-test_multiple_roots_and_empty_source_reuse_complete_manifest"></a>

## `BackupSourceManifestTests.test_multiple_roots_and_empty_source_reuse_complete_manifest`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_multiple_roots_and_empty_source_reuse_complete_manifest`.

**Código:** [test_backup_source_manifest.py, linha 198](../../tests/test_backup_source_manifest.py#L198).

**Objetivo:** Reutilizar manifesto com várias raízes, Unicode e raiz vazia.

**Condições de entrada:** Primeira origem vazia e segunda com exposição.txt; backup pausado após a cópia.

**Como é feito:** Retomar proibindo leitura de conteúdo para hashes da origem.

**Condições de saída e aprovação:** Retorno 0, um hash reutilizado e zero recalculados; nenhuma cópia adicional e conteúdo da segunda raiz preservado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_multiple_roots_and_empty_source_reuse_complete_manifest -v
```

<a id="backupsourcemanifesttests-test_rounded_percentage_never_says_complete_while_files_remain"></a>

## `BackupSourceManifestTests.test_rounded_percentage_never_says_complete_while_files_remain`

**Identificador:** `test_backup_source_manifest.BackupSourceManifestTests.test_rounded_percentage_never_says_complete_while_files_remain`.

**Código:** [test_backup_source_manifest.py, linha 215](../../tests/test_backup_source_manifest.py#L215).

**Objetivo:** Evitar arredondamento prematuro para 100% em acervos grandes.

**Condições de entrada:** Contagem lógica de 40.000 arquivos, sem criar 40.000 arquivos no disco.

**Como é feito:** Formatar o percentual com uma casa decimal para 39.999 concluídos, todos concluídos e nenhum concluído.

**Condições de saída e aprovação:** O log exibiria 99,9%, 100,0% e 0,0%, respectivamente; um arquivo restante nunca é apresentado como conclusão.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_source_manifest.py -k BackupSourceManifestTests.test_rounded_percentage_never_says_complete_while_files_remain -v
```
