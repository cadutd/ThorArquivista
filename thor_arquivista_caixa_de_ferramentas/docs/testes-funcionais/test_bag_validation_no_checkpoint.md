# Validação BagIt: execução sem checkpoint

[Voltar ao catálogo](README.md)

Total: **9 testes**.

## Preparação e método comuns

Pacotes reais com payload e tagmanifest, relatórios externos e fila temporária. CLI, locks, Worker e tela Tk reais; enfileiramento da tela simulado. Falha de fsync e queda real com os._exit verificam preservação de resultados. Nenhum pacote de produção é utilizado.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -v
```

## Casos documentados

- [BagValidationWithoutCheckpointTests.test_valid_and_invalid_bag_reports_without_sqlite_or_package_changes](#bagvalidationwithoutcheckpointtests-test_valid_and_invalid_bag_reports_without_sqlite_or_package_changes)
- [BagValidationWithoutCheckpointTests.test_disabled_mode_rechecks_and_preserves_existing_checkpoint](#bagvalidationwithoutcheckpointtests-test_disabled_mode_rechecks_and_preserves_existing_checkpoint)
- [BagValidationWithoutCheckpointTests.test_resume_without_protection_returns_operational_error](#bagvalidationwithoutcheckpointtests-test_resume_without_protection_returns_operational_error)
- [BagValidationWithoutCheckpointTests.test_report_failure_preserves_previous_report_and_package](#bagvalidationwithoutcheckpointtests-test_report_failure_preserves_previous_report_and_package)
- [BagValidationWithoutCheckpointTests.test_report_lock_remains_active_in_both_modes](#bagvalidationwithoutcheckpointtests-test_report_lock_remains_active_in_both_modes)
- [BagValidationWithoutCheckpointTests.test_report_inside_package_is_rejected_even_without_protection](#bagvalidationwithoutcheckpointtests-test_report_inside_package_is_rejected_even_without_protection)
- [BagValidationWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_restart_revalidates_all](#bagvalidationwithoutcheckpointtests-test_abrupt_exit_preserves_report_and_restart_revalidates_all)
- [BagValidationWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop](#bagvalidationwithoutcheckpointtests-test_worker_pause_same_process_and_restart_after_stop)
- [BagValidationWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected](#bagvalidationwithoutcheckpointtests-test_real_screen_option_reaches_cli_and_defaults_to_protected)

<a id="bagvalidationwithoutcheckpointtests-test_valid_and_invalid_bag_reports_without_sqlite_or_package_changes"></a>

## `BagValidationWithoutCheckpointTests.test_valid_and_invalid_bag_reports_without_sqlite_or_package_changes`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_valid_and_invalid_bag_reports_without_sqlite_or_package_changes`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 55](../../tests/test_bag_validation_no_checkpoint.py#L55).

**Objetivo:** Validar conteúdo e tags sem checkpoint.

**Condições de entrada:** Pacote válido com dois arquivos e tagmanifest.

**Como é feito:** Validar pela CLI; corromper payload e tag, remover arquivo e adicionar extra; validar novamente e comparar snapshots.

**Condições de saída e aprovação:** Retornos 0 e 2; relatório lista divergências; pacote não é alterado pela validação e não existe SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_valid_and_invalid_bag_reports_without_sqlite_or_package_changes -v
```

<a id="bagvalidationwithoutcheckpointtests-test_disabled_mode_rechecks_and_preserves_existing_checkpoint"></a>

## `BagValidationWithoutCheckpointTests.test_disabled_mode_rechecks_and_preserves_existing_checkpoint`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_disabled_mode_rechecks_and_preserves_existing_checkpoint`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 72](../../tests/test_bag_validation_no_checkpoint.py#L72).

**Objetivo:** Recalcular sem reutilizar nem alterar banco anterior.

**Condições de entrada:** Validação protegida concluída com cinco hashes em cache.

**Como é feito:** Guardar bytes e mtime do banco; executar sem proteção instrumentando digest_file; retomar no modo protegido.

**Condições de saída e aprovação:** Cinco cálculos novos; banco e mtime intactos; retomada protegida reutiliza cinco verificações.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_disabled_mode_rechecks_and_preserves_existing_checkpoint -v
```

<a id="bagvalidationwithoutcheckpointtests-test_resume_without_protection_returns_operational_error"></a>

## `BagValidationWithoutCheckpointTests.test_resume_without_protection_returns_operational_error`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_resume_without_protection_returns_operational_error`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 83](../../tests/test_bag_validation_no_checkpoint.py#L83).

**Objetivo:** Recusar retomada incompatível com a opção.

**Condições de entrada:** Relatório anterior existente.

**Como é feito:** Executar CLI com --resume e --disable-abrupt-recovery.

**Condições de saída e aprovação:** Retorno 3, orientação --restart, relatório anterior intacto e nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_resume_without_protection_returns_operational_error -v
```

<a id="bagvalidationwithoutcheckpointtests-test_report_failure_preserves_previous_report_and_package"></a>

## `BagValidationWithoutCheckpointTests.test_report_failure_preserves_previous_report_and_package`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_report_failure_preserves_previous_report_and_package`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 90](../../tests/test_bag_validation_no_checkpoint.py#L90).

**Objetivo:** Preservar resultado anterior em falha de publicação.

**Condições de entrada:** Pacote válido e relatório previous.

**Como é feito:** Injetar OSError em fsync e executar main sem proteção; comparar pacote e relatório.

**Condições de saída e aprovação:** Retorno 3; relatório anterior e pacote intactos; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_report_failure_preserves_previous_report_and_package -v
```

<a id="bagvalidationwithoutcheckpointtests-test_report_lock_remains_active_in_both_modes"></a>

## `BagValidationWithoutCheckpointTests.test_report_lock_remains_active_in_both_modes`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_report_lock_remains_active_in_both_modes`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 100](../../tests/test_bag_validation_no_checkpoint.py#L100).

**Objetivo:** Manter exclusão de execuções concorrentes.

**Condições de entrada:** Trava do relatório adquirida por ManifestCheckpoint desabilitado.

**Como é feito:** Executar CLI protegida e sem proteção enquanto a trava está ocupada.

**Condições de saída e aprovação:** Ambas retornam 3 com indicação de execução ativa; nenhum SQLite é criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_report_lock_remains_active_in_both_modes -v
```

<a id="bagvalidationwithoutcheckpointtests-test_report_inside_package_is_rejected_even_without_protection"></a>

## `BagValidationWithoutCheckpointTests.test_report_inside_package_is_rejected_even_without_protection`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_report_inside_package_is_rejected_even_without_protection`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 107](../../tests/test_bag_validation_no_checkpoint.py#L107).

**Objetivo:** Impedir escrita de relatório dentro do pacote.

**Condições de entrada:** Snapshot de pacote válido.

**Como é feito:** Solicitar relatório interno pela CLI sem proteção.

**Condições de saída e aprovação:** Retorno 3 com orientação fora do pacote; snapshot intacto e nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_report_inside_package_is_rejected_even_without_protection -v
```

<a id="bagvalidationwithoutcheckpointtests-test_abrupt_exit_preserves_report_and_restart_revalidates_all"></a>

## `BagValidationWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_restart_revalidates_all`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_restart_revalidates_all`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 114](../../tests/test_bag_validation_no_checkpoint.py#L114).

**Objetivo:** Reiniciar integralmente após queda real.

**Condições de entrada:** Pacote válido e relatório previous.

**Como é feito:** Subprocesso encerra com os._exit(89) ao calcular b.txt; executar novamente com --restart sem proteção.

**Condições de saída e aprovação:** Queda preserva relatório e não cria SQLite; reinício retorna 0, reutiliza zero hashes e preserva pacote.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_restart_revalidates_all -v
```

<a id="bagvalidationwithoutcheckpointtests-test_worker_pause_same_process_and_restart_after_stop"></a>

## `BagValidationWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 138](../../tests/test_bag_validation_no_checkpoint.py#L138).

**Objetivo:** Verificar controles do Worker sem recuperação persistente.

**Condições de entrada:** Fila temporária, relatório previous e wrapper bloqueado em b.txt.

**Como é feito:** Pausar/retomar processo real; parar; tentar retomada inativa; liberar e reiniciar.

**Condições de saída e aprovação:** Pausa mantém processo; parada preserva relatório; retomada inativa exige Reiniciar; novo job conclui, recalcula a.txt e não cria SQLite nem altera pacote.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop -v
```

<a id="bagvalidationwithoutcheckpointtests-test_real_screen_option_reaches_cli_and_defaults_to_protected"></a>

## `BagValidationWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected`

**Identificador:** `test_bag_validation_no_checkpoint.BagValidationWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected`.

**Código:** [test_bag_validation_no_checkpoint.py, linha 196](../../tests/test_bag_validation_no_checkpoint.py#L196).

**Objetivo:** Propagar opção da interface até argumentos do script.

**Condições de entrada:** Janela Tk oculta e enfileiramento simulado.

**Como é feito:** Montar painel real, verificar opção inicial, marcar checkbox, executar e consultar builder VALIDATE_BAG.

**Condições de saída e aprovação:** Opção inicialmente desmarcada; payload contém booleano verdadeiro e resume falso; CLI inclui --disable-abrupt-recovery.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_validation_no_checkpoint.py -k BagValidationWithoutCheckpointTests.test_real_screen_option_reaches_cli_and_defaults_to_protected -v
```
