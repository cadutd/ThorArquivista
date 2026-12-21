# Fixidez: execução sem checkpoint

[Voltar ao catálogo](README.md)

Total: **8 testes**.

## Preparação e método comuns

Origem, manifesto e relatório temporários. CLI, trava e Worker reais; divergências de conteúdo/ausência/extras, falha de publicação e encerramento abrupto de subprocesso. Fixture bloqueia b.txt para verificar pausa no mesmo processo e reinício após parada. Tela Tk real com enfileiramento simulado e limpeza do estilo.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -v
```

## Casos documentados

- [FixityWithoutCheckpointTests.test_complete_verification_and_divergence_report_without_sqlite](#fixitywithoutcheckpointtests-test_complete_verification_and_divergence_report_without_sqlite)
- [FixityWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint](#fixitywithoutcheckpointtests-test_disabled_mode_ignores_and_preserves_existing_checkpoint)
- [FixityWithoutCheckpointTests.test_resume_without_protection_is_operational_error](#fixitywithoutcheckpointtests-test_resume_without_protection_is_operational_error)
- [FixityWithoutCheckpointTests.test_publication_failure_preserves_previous_report_and_input_files](#fixitywithoutcheckpointtests-test_publication_failure_preserves_previous_report_and_input_files)
- [FixityWithoutCheckpointTests.test_output_lock_remains_active_for_both_modes](#fixitywithoutcheckpointtests-test_output_lock_remains_active_for_both_modes)
- [FixityWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_requires_full_restart](#fixitywithoutcheckpointtests-test_abrupt_exit_preserves_report_and_requires_full_restart)
- [FixityWithoutCheckpointTests.test_worker_pause_keeps_process_and_stop_requires_restart](#fixitywithoutcheckpointtests-test_worker_pause_keeps_process_and_stop_requires_restart)
- [FixityWithoutCheckpointTests.test_real_screen_sends_disabled_option_to_worker_and_cli](#fixitywithoutcheckpointtests-test_real_screen_sends_disabled_option_to_worker_and_cli)

<a id="fixitywithoutcheckpointtests-test_complete_verification_and_divergence_report_without_sqlite"></a>

## `FixityWithoutCheckpointTests.test_complete_verification_and_divergence_report_without_sqlite`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_complete_verification_and_divergence_report_without_sqlite`.

**Código:** [test_fixity_no_checkpoint.py, linha 53](../../tests/test_fixity_no_checkpoint.py#L53).

**Objetivo:** Verificar arquivos e gerar relatório completo sem SQLite.

**Condições de entrada:** Dois arquivos corretos, manifesto e relatório temporários.

**Como é feito:** Verificar com proteção desabilitada; depois remover um arquivo, corromper outro e adicionar extra; executar novamente.

**Condições de saída e aprovação:** Sucesso inicial e retorno 1 nas divergências; MISSING/CORRUPT/EXTRA corretos; manifesto intacto; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_complete_verification_and_divergence_report_without_sqlite -v
```

<a id="fixitywithoutcheckpointtests-test_disabled_mode_ignores_and_preserves_existing_checkpoint"></a>

## `FixityWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint`.

**Código:** [test_fixity_no_checkpoint.py, linha 69](../../tests/test_fixity_no_checkpoint.py#L69).

**Objetivo:** Ignorar checkpoint anterior sem modificá-lo no modo desabilitado.

**Condições de entrada:** Checkpoint protegido com dois resultados válidos.

**Como é feito:** Instrumentar hash_file durante execução sem checkpoint; comparar bytes/mtime do banco e executar resume protegido.

**Condições de saída e aprovação:** Ambos os arquivos relidos; banco intacto; resume protegido ainda reutiliza dois resultados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_disabled_mode_ignores_and_preserves_existing_checkpoint -v
```

<a id="fixitywithoutcheckpointtests-test_resume_without_protection_is_operational_error"></a>

## `FixityWithoutCheckpointTests.test_resume_without_protection_is_operational_error`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_resume_without_protection_is_operational_error`.

**Código:** [test_fixity_no_checkpoint.py, linha 82](../../tests/test_fixity_no_checkpoint.py#L82).

**Objetivo:** Recusar resume sem proteção como erro operacional.

**Condições de entrada:** Relatório anterior e flags --resume e --disable-abrupt-recovery.

**Como é feito:** Executar CLI e inspecionar código, mensagem e saída.

**Condições de saída e aprovação:** Retorno 2 orienta --restart; relatório anterior preservado; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_resume_without_protection_is_operational_error -v
```

<a id="fixitywithoutcheckpointtests-test_publication_failure_preserves_previous_report_and_input_files"></a>

## `FixityWithoutCheckpointTests.test_publication_failure_preserves_previous_report_and_input_files`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_publication_failure_preserves_previous_report_and_input_files`.

**Código:** [test_fixity_no_checkpoint.py, linha 89](../../tests/test_fixity_no_checkpoint.py#L89).

**Objetivo:** Preservar relatório anterior e originais se a publicação falhar.

**Condições de entrada:** Relatório anterior; erro simulado em fsync da nova saída.

**Como é feito:** Executar modo sem proteção e comparar relatório, manifesto e arquivos de origem.

**Condições de saída e aprovação:** Retorno 2; relatório anterior e entradas intactos; nenhum checkpoint criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_publication_failure_preserves_previous_report_and_input_files -v
```

<a id="fixitywithoutcheckpointtests-test_output_lock_remains_active_for_both_modes"></a>

## `FixityWithoutCheckpointTests.test_output_lock_remains_active_for_both_modes`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_output_lock_remains_active_for_both_modes`.

**Código:** [test_fixity_no_checkpoint.py, linha 101](../../tests/test_fixity_no_checkpoint.py#L101).

**Objetivo:** Impedir verificações concorrentes para o mesmo relatório em ambos os modos.

**Condições de entrada:** Trava real mantida por ManifestCheckpoint desabilitado.

**Como é feito:** Iniciar CLI protegida e desabilitada contra a saída bloqueada.

**Condições de saída e aprovação:** Ambas retornam 2 por execução ativa; nenhum SQLite criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_output_lock_remains_active_for_both_modes -v
```

<a id="fixitywithoutcheckpointtests-test_abrupt_exit_preserves_report_and_requires_full_restart"></a>

## `FixityWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_requires_full_restart`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_requires_full_restart`.

**Código:** [test_fixity_no_checkpoint.py, linha 108](../../tests/test_fixity_no_checkpoint.py#L108).

**Objetivo:** Verificar comportamento após encerramento abrupto sem checkpoint.

**Condições de entrada:** Relatório anterior; subprocesso encerra com os._exit(89) no segundo arquivo.

**Como é feito:** Conferir saída anterior e ausência de SQLite; reiniciar com proteção desabilitada.

**Condições de saída e aprovação:** Relatório preservado após queda; reinício reutiliza zero resultados e verifica os dois arquivos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_abrupt_exit_preserves_report_and_requires_full_restart -v
```

<a id="fixitywithoutcheckpointtests-test_worker_pause_keeps_process_and_stop_requires_restart"></a>

## `FixityWithoutCheckpointTests.test_worker_pause_keeps_process_and_stop_requires_restart`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_worker_pause_keeps_process_and_stop_requires_restart`.

**Código:** [test_fixity_no_checkpoint.py, linha 130](../../tests/test_fixity_no_checkpoint.py#L130).

**Objetivo:** Manter pausa em memória e exigir reinício após parada sem checkpoint.

**Condições de entrada:** Worker real e wrapper bloqueado no segundo arquivo.

**Como é feito:** Pausar/retomar mesmo subprocesso, parar e tentar resume; conferir log e reiniciar.

**Condições de saída e aprovação:** Mesmo PID na pausa; resume após parada recusado; log sem promessa de checkpoint; reinício relê o primeiro arquivo; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_worker_pause_keeps_process_and_stop_requires_restart -v
```

<a id="fixitywithoutcheckpointtests-test_real_screen_sends_disabled_option_to_worker_and_cli"></a>

## `FixityWithoutCheckpointTests.test_real_screen_sends_disabled_option_to_worker_and_cli`

**Identificador:** `test_fixity_no_checkpoint.FixityWithoutCheckpointTests.test_real_screen_sends_disabled_option_to_worker_and_cli`.

**Código:** [test_fixity_no_checkpoint.py, linha 185](../../tests/test_fixity_no_checkpoint.py#L185).

**Objetivo:** Propagar a opção da tela de Fixidez até os argumentos da CLI.

**Condições de entrada:** Janela Tk real, origens temporárias e callback de enqueue simulado.

**Como é feito:** Conferir padrão desmarcado; preencher origem/manifesto, marcar opção e executar; montar argv pelo builder real.

**Condições de saída e aprovação:** Job contém disable_abrupt_recovery=true e resume=false; argv inclui --disable-abrupt-recovery.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_fixity_no_checkpoint.py -k FixityWithoutCheckpointTests.test_real_screen_sends_disabled_option_to_worker_and_cli -v
```
