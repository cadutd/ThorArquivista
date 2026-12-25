# Backup: logs Unicode sob ambiente cp1252

[Voltar ao catálogo](README.md)

Total: **7 testes**.

## Preparação e método comuns

Planos, arquivos, filas e logs reais em TemporaryDirectory. Nomes incluem til combinante U+0303 e CJK, sem renomeação ou normalização. Subprocessos CLI recebem PYTHONIOENCODING=cp1252/PYTHONUTF8=0; captura de bytes exige UTF-8 válido após correção. Worker e verificador filho são reais. Um caso simula deliberadamente o produtor legado para comprovar reinício após falha parcial.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -v
```

## Casos documentados

- [BackupUnicodeTests.test_cli_backup_preserves_decomposed_unicode_under_cp1252_in_both_modes](#backupunicodetests-test_cli_backup_preserves_decomposed_unicode_under_cp1252_in_both_modes)
- [BackupUnicodeTests.test_real_worker_keeps_unicode_in_logs_under_cp1252_in_both_modes](#backupunicodetests-test_real_worker_keeps_unicode_in_logs_under_cp1252_in_both_modes)
- [BackupUnicodeTests.test_cli_verification_child_reports_unicode_corruption_under_cp1252](#backupunicodetests-test_cli_verification_child_reports_unicode_corruption_under_cp1252)
- [BackupUnicodeTests.test_worker_verification_decodes_unicode_from_child](#backupunicodetests-test_worker_verification_decodes_unicode_from_child)
- [BackupUnicodeTests.test_standalone_manifest_and_report_accept_cp1252_environment](#backupunicodetests-test_standalone_manifest_and_report_accept_cp1252_environment)
- [BackupUnicodeTests.test_failure_message_preserves_unicode_and_reports_real_error](#backupunicodetests-test_failure_message_preserves_unicode_and_reports_real_error)
- [BackupUnicodeTests.test_restart_recovers_partial_backup_after_legacy_charmap_failure](#backupunicodetests-test_restart_recovers_partial_backup_after_legacy_charmap_failure)

<a id="backupunicodetests-test_cli_backup_preserves_decomposed_unicode_under_cp1252_in_both_modes"></a>

## `BackupUnicodeTests.test_cli_backup_preserves_decomposed_unicode_under_cp1252_in_both_modes`

**Identificador:** `test_backup_unicode.BackupUnicodeTests.test_cli_backup_preserves_decomposed_unicode_under_cp1252_in_both_modes`.

**Código:** [test_backup_unicode.py, linha 53](../../tests/test_backup_unicode.py#L53).

**Objetivo:** Impedir falha charmap ao registrar acento combinado e Unicode no backup CLI.

**Condições de entrada:** Origem/destino temporários com nomes Unicode e arquivo contendo U+0303; ambiente PYTHONIOENCODING=cp1252 e PYTHONUTF8=0.

**Como é feito:** Executar backup por subprocesso com progresso nos modos protegido e sem proteção; decodificar stdout/stderr estritamente como UTF-8.

**Condições de saída e aprovação:** Retorno 0 nos dois modos, nome original íntegro nos logs e manifestos, dados copiados corretamente e estado COMPLETED.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -k BackupUnicodeTests.test_cli_backup_preserves_decomposed_unicode_under_cp1252_in_both_modes -v
```

<a id="backupunicodetests-test_real_worker_keeps_unicode_in_logs_under_cp1252_in_both_modes"></a>

## `BackupUnicodeTests.test_real_worker_keeps_unicode_in_logs_under_cp1252_in_both_modes`

**Identificador:** `test_backup_unicode.BackupUnicodeTests.test_real_worker_keeps_unicode_in_logs_under_cp1252_in_both_modes`.

**Código:** [test_backup_unicode.py, linha 100](../../tests/test_backup_unicode.py#L100).

**Objetivo:** Manter codificação consistente entre produtor e leitor dos logs do Worker.

**Condições de entrada:** Fila temporária, scripts reais e ambiente herdado cp1252.

**Como é feito:** Enfileirar backup nos dois modos de proteção; aguardar done e conferir logs e arquivos.

**Condições de saída e aprovação:** Jobs concluídos; nomes decompostos/CJK preservados nos logs sem caracteres de substituição; bytes de origem/destino correspondem.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -k BackupUnicodeTests.test_real_worker_keeps_unicode_in_logs_under_cp1252_in_both_modes -v
```

<a id="backupunicodetests-test_cli_verification_child_reports_unicode_corruption_under_cp1252"></a>

## `BackupUnicodeTests.test_cli_verification_child_reports_unicode_corruption_under_cp1252`

**Identificador:** `test_backup_unicode.BackupUnicodeTests.test_cli_verification_child_reports_unicode_corruption_under_cp1252`.

**Código:** [test_backup_unicode.py, linha 105](../../tests/test_backup_unicode.py#L105).

**Objetivo:** Propagar UTF-8 para o verificador de fixidez filho na CLI.

**Condições de entrada:** Backup válido com arquivo Unicode corrompido no destino.

**Como é feito:** Executar backup_verify com ambiente cp1252 e progresso, capturando bytes como UTF-8.

**Condições de saída e aprovação:** Retorno 1 por divergência real, com nome Unicode legível no stdout e sem erro charmap.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -k BackupUnicodeTests.test_cli_verification_child_reports_unicode_corruption_under_cp1252 -v
```

<a id="backupunicodetests-test_worker_verification_decodes_unicode_from_child"></a>

## `BackupUnicodeTests.test_worker_verification_decodes_unicode_from_child`

**Identificador:** `test_backup_unicode.BackupUnicodeTests.test_worker_verification_decodes_unicode_from_child`.

**Código:** [test_backup_unicode.py, linha 112](../../tests/test_backup_unicode.py#L112).

**Objetivo:** Decodificar corretamente logs da verificação pelo Worker.

**Condições de entrada:** Worker real com backup concluído, arquivo Unicode corrompido e ambiente cp1252.

**Como é feito:** Enfileirar BACKUP_VERIFY e aguardar conclusão.

**Condições de saída e aprovação:** Job done com aviso de divergências; nome original aparece no log sem substituição ou charmap; processos encerrados no cleanup.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -k BackupUnicodeTests.test_worker_verification_decodes_unicode_from_child -v
```

<a id="backupunicodetests-test_standalone_manifest_and_report_accept_cp1252_environment"></a>

## `BackupUnicodeTests.test_standalone_manifest_and_report_accept_cp1252_environment`

**Identificador:** `test_backup_unicode.BackupUnicodeTests.test_standalone_manifest_and_report_accept_cp1252_environment`.

**Código:** [test_backup_unicode.py, linha 115](../../tests/test_backup_unicode.py#L115).

**Objetivo:** Proteger entradas CLI auxiliares do backup contra codificação legada.

**Condições de entrada:** Origem e nomes de saída com U+0303 e CJK; ambiente cp1252.

**Como é feito:** Gerar manifesto avulso; executar backup; emitir relatório consolidado e interpretar JSON do stdout.

**Condições de saída e aprovação:** Todos retornam 0; stdout UTF-8 válido; manifesto preserva nome decomposto; JSON aponta para destino Unicode exato.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -k BackupUnicodeTests.test_standalone_manifest_and_report_accept_cp1252_environment -v
```

<a id="backupunicodetests-test_failure_message_preserves_unicode_and_reports_real_error"></a>

## `BackupUnicodeTests.test_failure_message_preserves_unicode_and_reports_real_error`

**Identificador:** `test_backup_unicode.BackupUnicodeTests.test_failure_message_preserves_unicode_and_reports_real_error`.

**Código:** [test_backup_unicode.py, linha 125](../../tests/test_backup_unicode.py#L125).

**Objetivo:** Evitar que erro de codificação oculte uma falha real de origem.

**Condições de entrada:** Plano temporário com caminho Unicode cuja raiz foi movida.

**Como é feito:** Executar backup CLI com ambiente cp1252.

**Condições de saída e aprovação:** Retorno 2 por Origem inválida; stderr contém caminho Unicode original e não menciona charmap.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -k BackupUnicodeTests.test_failure_message_preserves_unicode_and_reports_real_error -v
```

<a id="backupunicodetests-test_restart_recovers_partial_backup_after_legacy_charmap_failure"></a>

## `BackupUnicodeTests.test_restart_recovers_partial_backup_after_legacy_charmap_failure`

**Identificador:** `test_backup_unicode.BackupUnicodeTests.test_restart_recovers_partial_backup_after_legacy_charmap_failure`.

**Código:** [test_backup_unicode.py, linha 132](../../tests/test_backup_unicode.py#L132).

**Objetivo:** Reiniciar backup parcial afetado pela falha antiga sem apagar o destino.

**Condições de entrada:** Dois modos de proteção; primeira cópia ASCII e segunda com acento combinado.

**Como é feito:** Simular comportamento legado usando BackupRunner sob stream cp1252 estrito; confirmar falha charmap após primeira cópia; executar CLI corrigida com --restart no mesmo destino.

**Condições de saída e aprovação:** A simulação retorna 2 com charmap e primeiro arquivo preservado; reinício corrigido retorna 0 e mantém nomes e conteúdos exatos das duas origens.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_unicode.py -k BackupUnicodeTests.test_restart_recovers_partial_backup_after_legacy_charmap_failure -v
```
