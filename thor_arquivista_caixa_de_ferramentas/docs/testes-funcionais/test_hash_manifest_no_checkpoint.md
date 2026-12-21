# Manifesto: execução sem checkpoint

[Voltar ao catálogo](README.md)

Total: **8 testes**.

## Preparação e método comuns

Origem e saída em TemporaryDirectory. CLI, locks, cálculo e Worker reais; falhas pontuais de hash/publicação e processo com os._exit. A fixture do Worker bloqueia b.txt para verificar pausa no mesmo processo e reinício após parada; tela Tk real com callback de enqueue simulado e limpeza do estilo.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -v
```

## Casos documentados

- [ManifestWithoutCheckpointTests.test_cli_without_protection_creates_correct_manifest_without_sqlite](#manifestwithoutcheckpointtests-test_cli_without_protection_creates_correct_manifest_without_sqlite)
- [ManifestWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint](#manifestwithoutcheckpointtests-test_disabled_mode_ignores_and_preserves_existing_checkpoint)
- [ManifestWithoutCheckpointTests.test_resume_without_protection_is_rejected_and_preserves_previous_output](#manifestwithoutcheckpointtests-test_resume_without_protection_is_rejected_and_preserves_previous_output)
- [ManifestWithoutCheckpointTests.test_failures_preserve_previous_output_without_creating_checkpoint](#manifestwithoutcheckpointtests-test_failures_preserve_previous_output_without_creating_checkpoint)
- [ManifestWithoutCheckpointTests.test_output_lock_remains_effective_between_protected_and_unprotected_modes](#manifestwithoutcheckpointtests-test_output_lock_remains_effective_between_protected_and_unprotected_modes)
- [ManifestWithoutCheckpointTests.test_abrupt_exit_requires_full_restart_and_preserves_previous_manifest](#manifestwithoutcheckpointtests-test_abrupt_exit_requires_full_restart_and_preserves_previous_manifest)
- [ManifestWithoutCheckpointTests.test_worker_pauses_same_process_but_stopped_job_requires_restart](#manifestwithoutcheckpointtests-test_worker_pauses_same_process_but_stopped_job_requires_restart)
- [ManifestWithoutCheckpointTests.test_real_screen_exposes_option_and_passes_flag_to_script](#manifestwithoutcheckpointtests-test_real_screen_exposes_option_and_passes_flag_to_script)

<a id="manifestwithoutcheckpointtests-test_cli_without_protection_creates_correct_manifest_without_sqlite"></a>

## `ManifestWithoutCheckpointTests.test_cli_without_protection_creates_correct_manifest_without_sqlite`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_cli_without_protection_creates_correct_manifest_without_sqlite`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 45](../../tests/test_hash_manifest_no_checkpoint.py#L45).

**Objetivo:** Gerar manifesto correto sem persistência de hashes por arquivo.

**Condições de entrada:** Dois arquivos temporários; manifesto dentro da origem.

**Como é feito:** Executar CLI com --disable-abrupt-recovery e conferir caminhos, hashes e ausência de SQLite.

**Condições de saída e aprovação:** Duas entradas ordenadas e hashes corretos; nenhum checkpoint SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_cli_without_protection_creates_correct_manifest_without_sqlite -v
```

<a id="manifestwithoutcheckpointtests-test_disabled_mode_ignores_and_preserves_existing_checkpoint"></a>

## `ManifestWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 53](../../tests/test_hash_manifest_no_checkpoint.py#L53).

**Objetivo:** Não usar nem modificar um checkpoint anterior ao executar sem proteção.

**Condições de entrada:** Checkpoint protegido existente com dois hashes válidos.

**Como é feito:** Executar modo sem proteção instrumentando hash_file; comparar bytes/mtime do banco e depois executar resume protegido.

**Condições de saída e aprovação:** Dois hashes recalculados; banco intacto; resume protegido ainda reutiliza os dois hashes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint -v
```

<a id="manifestwithoutcheckpointtests-test_resume_without_protection_is_rejected_and_preserves_previous_output"></a>

## `ManifestWithoutCheckpointTests.test_resume_without_protection_is_rejected_and_preserves_previous_output`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_resume_without_protection_is_rejected_and_preserves_previous_output`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 67](../../tests/test_hash_manifest_no_checkpoint.py#L67).

**Objetivo:** Recusar retomada por checkpoint quando o modo está desabilitado.

**Condições de entrada:** Manifesto anterior e CLI com --resume e --disable-abrupt-recovery.

**Como é feito:** Executar CLI e verificar erro, saída anterior e arquivos auxiliares.

**Condições de saída e aprovação:** Retorno 1 com orientação --restart; saída intacta; nenhum SQLite criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_resume_without_protection_is_rejected_and_preserves_previous_output -v
```

<a id="manifestwithoutcheckpointtests-test_failures_preserve_previous_output_without_creating_checkpoint"></a>

## `ManifestWithoutCheckpointTests.test_failures_preserve_previous_output_without_creating_checkpoint`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_failures_preserve_previous_output_without_creating_checkpoint`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 74](../../tests/test_hash_manifest_no_checkpoint.py#L74).

**Objetivo:** Manter a saída anterior em falhas de cálculo e publicação no modo sem checkpoint.

**Condições de entrada:** Manifesto anterior e dois arquivos de origem; falhas injetadas em hash_file e fsync.

**Como é feito:** Executar ambos os cenários e conferir código, saída e ausência de banco.

**Condições de saída e aprovação:** Retorno 1; manifesto anterior preservado; nenhum checkpoint SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_failures_preserve_previous_output_without_creating_checkpoint -v
```

<a id="manifestwithoutcheckpointtests-test_output_lock_remains_effective_between_protected_and_unprotected_modes"></a>

## `ManifestWithoutCheckpointTests.test_output_lock_remains_effective_between_protected_and_unprotected_modes`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_output_lock_remains_effective_between_protected_and_unprotected_modes`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 86](../../tests/test_hash_manifest_no_checkpoint.py#L86).

**Objetivo:** Preservar a trava contra duas gerações na mesma saída.

**Condições de entrada:** ManifestCheckpoint desabilitado mantém lock real da saída.

**Como é feito:** Executar subprocessos com proteção padrão e desabilitada contra a mesma saída.

**Condições de saída e aprovação:** Ambos retornam 1 por execução ativa; nenhum SQLite criado pelo modo desabilitado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_output_lock_remains_effective_between_protected_and_unprotected_modes -v
```

<a id="manifestwithoutcheckpointtests-test_abrupt_exit_requires_full_restart_and_preserves_previous_manifest"></a>

## `ManifestWithoutCheckpointTests.test_abrupt_exit_requires_full_restart_and_preserves_previous_manifest`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_abrupt_exit_requires_full_restart_and_preserves_previous_manifest`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 94](../../tests/test_hash_manifest_no_checkpoint.py#L94).

**Objetivo:** Confirmar comportamento após encerramento abrupto sem checkpoint.

**Condições de entrada:** Manifesto anterior e subprocesso encerra com os._exit(89) durante cálculo do segundo arquivo.

**Como é feito:** Conferir saída anterior e ausência de banco; reiniciar com a opção desabilitada.

**Condições de saída e aprovação:** Manifesto anterior preservado até reinício; zero hashes reutilizados e duas entradas na nova saída.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_abrupt_exit_requires_full_restart_and_preserves_previous_manifest -v
```

<a id="manifestwithoutcheckpointtests-test_worker_pauses_same_process_but_stopped_job_requires_restart"></a>

## `ManifestWithoutCheckpointTests.test_worker_pauses_same_process_but_stopped_job_requires_restart`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_worker_pauses_same_process_but_stopped_job_requires_restart`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 116](../../tests/test_hash_manifest_no_checkpoint.py#L116).

**Objetivo:** Distinguir pausa em memória de retomada após parar um job sem checkpoint.

**Condições de entrada:** Worker e wrapper reais, com barreira no segundo arquivo e log de tentativas.

**Como é feito:** Pausar/retomar mesmo subprocesso; parar; tentar resume e esperar recusa; reiniciar.

**Condições de saída e aprovação:** Mesmo PID na pausa; log de parada informa ausência de checkpoint; Retomar após parada orienta Reiniciar; reinício recalcula o primeiro arquivo; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_worker_pauses_same_process_but_stopped_job_requires_restart -v
```

<a id="manifestwithoutcheckpointtests-test_real_screen_exposes_option_and_passes_flag_to_script"></a>

## `ManifestWithoutCheckpointTests.test_real_screen_exposes_option_and_passes_flag_to_script`

**Identificador:** `test_hash_manifest_no_checkpoint.ManifestWithoutCheckpointTests.test_real_screen_exposes_option_and_passes_flag_to_script`.

**Código:** [test_hash_manifest_no_checkpoint.py, linha 171](../../tests/test_hash_manifest_no_checkpoint.py#L171).

**Objetivo:** Disponibilizar a opção na tela Gerar Manifesto e propagá-la à CLI.

**Condições de entrada:** Tk real oculto e callback de enfileiramento simulado.

**Como é feito:** Preencher origem/saída, conferir padrão desmarcado, marcar opção e executar; montar argumentos pelo builder real.

**Condições de saída e aprovação:** Job contém disable_abrupt_recovery=true e resume=false; argumentos incluem --disable-abrupt-recovery.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest_no_checkpoint.py -k ManifestWithoutCheckpointTests.test_real_screen_exposes_option_and_passes_flag_to_script -v
```
