# BagIt: construção sem checkpoint

[Voltar ao catálogo](README.md)

Total: **10 testes**.

## Preparação e método comuns

Origens, pacotes e fila temporários. CLI, validação, locks e Worker reais; falhas de transferência e remoção, processos encerrados com os._exit durante transferência e depois da publicação. Testes cobrem copy/link/move, preservação de checkpoint anterior e interface Tk real com profiles isolados.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -v
```

## Casos documentados

- [BagWithoutCheckpointTests.test_copy_link_and_move_create_valid_bags_without_sqlite](#bagwithoutcheckpointtests-test_copy_link_and_move_create_valid_bags_without_sqlite)
- [BagWithoutCheckpointTests.test_failed_transfer_never_publishes_bag_or_removes_originals](#bagwithoutcheckpointtests-test_failed_transfer_never_publishes_bag_or_removes_originals)
- [BagWithoutCheckpointTests.test_resume_and_occupied_destination_are_rejected_preserving_old_checkpoint](#bagwithoutcheckpointtests-test_resume_and_occupied_destination_are_rejected_preserving_old_checkpoint)
- [BagWithoutCheckpointTests.test_disabled_rebuild_ignores_existing_partial_checkpoint_without_updating_it](#bagwithoutcheckpointtests-test_disabled_rebuild_ignores_existing_partial_checkpoint_without_updating_it)
- [BagWithoutCheckpointTests.test_lock_blocks_concurrent_builds_in_both_modes](#bagwithoutcheckpointtests-test_lock_blocks_concurrent_builds_in_both_modes)
- [BagWithoutCheckpointTests.test_abrupt_transfer_restart_uses_fresh_work_area_and_preserves_partial](#bagwithoutcheckpointtests-test_abrupt_transfer_restart_uses_fresh_work_area_and_preserves_partial)
- [BagWithoutCheckpointTests.test_crash_after_publication_preserves_valid_bag_and_move_originals](#bagwithoutcheckpointtests-test_crash_after_publication_preserves_valid_bag_and_move_originals)
- [BagWithoutCheckpointTests.test_move_cleanup_failure_keeps_complete_valid_published_bag](#bagwithoutcheckpointtests-test_move_cleanup_failure_keeps_complete_valid_published_bag)
- [BagWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop_without_checkpoint](#bagwithoutcheckpointtests-test_worker_pause_same_process_and_restart_after_stop_without_checkpoint)
- [BagWithoutCheckpointTests.test_real_screen_option_is_off_by_default_and_reaches_cli](#bagwithoutcheckpointtests-test_real_screen_option_is_off_by_default_and_reaches_cli)

<a id="bagwithoutcheckpointtests-test_copy_link_and_move_create_valid_bags_without_sqlite"></a>

## `BagWithoutCheckpointTests.test_copy_link_and_move_create_valid_bags_without_sqlite`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_copy_link_and_move_create_valid_bags_without_sqlite`.

**Código:** [test_bagit_no_checkpoint.py, linha 57](../../tests/test_bagit_no_checkpoint.py#L57).

**Objetivo:** Criar pacotes válidos nos três modos sem SQLite de checkpoint.

**Condições de entrada:** Arquivos temporários e destinos separados para copy/link/move.

**Como é feito:** Executar CLI com tagmanifest e proteção desabilitada; validar pacote, conteúdo e presença dos originais.

**Condições de saída e aprovação:** BagIt válido nos três modos; copy/link preservam originais, move os remove após validação; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_copy_link_and_move_create_valid_bags_without_sqlite -v
```

<a id="bagwithoutcheckpointtests-test_failed_transfer_never_publishes_bag_or_removes_originals"></a>

## `BagWithoutCheckpointTests.test_failed_transfer_never_publishes_bag_or_removes_originals`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_failed_transfer_never_publishes_bag_or_removes_originals`.

**Código:** [test_bagit_no_checkpoint.py, linha 70](../../tests/test_bagit_no_checkpoint.py#L70).

**Objetivo:** Preservar originais e impedir publicação se a transferência falhar.

**Condições de entrada:** Modo move sem proteção; cópia simulada escreve conteúdo incompleto.

**Como é feito:** Executar API e esperar erro de integridade; conferir destino e bytes de origem.

**Condições de saída e aprovação:** Pacote não publicado; ambos os originais intactos; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_failed_transfer_never_publishes_bag_or_removes_originals -v
```

<a id="bagwithoutcheckpointtests-test_resume_and_occupied_destination_are_rejected_preserving_old_checkpoint"></a>

## `BagWithoutCheckpointTests.test_resume_and_occupied_destination_are_rejected_preserving_old_checkpoint`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_resume_and_occupied_destination_are_rejected_preserving_old_checkpoint`.

**Código:** [test_bagit_no_checkpoint.py, linha 80](../../tests/test_bagit_no_checkpoint.py#L80).

**Objetivo:** Recusar retomada sem proteção e sobrescrita de pacote ocupado.

**Condições de entrada:** Pacote protegido concluído com SQLite anterior e snapshot dos arquivos.

**Como é feito:** Tentar --resume sem proteção e --restart sem proteção no destino ocupado.

**Condições de saída e aprovação:** Retorno 2 em ambos; checkpoint anterior e pacote byte a byte preservados.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_resume_and_occupied_destination_are_rejected_preserving_old_checkpoint -v
```

<a id="bagwithoutcheckpointtests-test_disabled_rebuild_ignores_existing_partial_checkpoint_without_updating_it"></a>

## `BagWithoutCheckpointTests.test_disabled_rebuild_ignores_existing_partial_checkpoint_without_updating_it`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_disabled_rebuild_ignores_existing_partial_checkpoint_without_updating_it`.

**Código:** [test_bagit_no_checkpoint.py, linha 91](../../tests/test_bagit_no_checkpoint.py#L91).

**Objetivo:** Reconstruir sem usar nem alterar um checkpoint parcial anterior.

**Condições de entrada:** Construção protegida interrompida depois de transferir um arquivo.

**Como é feito:** Executar reinício sem proteção e comparar banco anterior.

**Condições de saída e aprovação:** Novo pacote válido; zero transferências reutilizadas; bytes e mtime do SQLite antigo intactos.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_disabled_rebuild_ignores_existing_partial_checkpoint_without_updating_it -v
```

<a id="bagwithoutcheckpointtests-test_lock_blocks_concurrent_builds_in_both_modes"></a>

## `BagWithoutCheckpointTests.test_lock_blocks_concurrent_builds_in_both_modes`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_lock_blocks_concurrent_builds_in_both_modes`.

**Código:** [test_bagit_no_checkpoint.py, linha 106](../../tests/test_bagit_no_checkpoint.py#L106).

**Objetivo:** Manter trava de destino nos dois modos.

**Condições de entrada:** Lock real da sessão BagIt mantido sem SQLite.

**Como é feito:** Executar CLI protegida e desabilitada contra o mesmo destino.

**Condições de saída e aprovação:** Ambas retornam 2 por execução ativa; nenhum checkpoint SQLite criado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_lock_blocks_concurrent_builds_in_both_modes -v
```

<a id="bagwithoutcheckpointtests-test_abrupt_transfer_restart_uses_fresh_work_area_and_preserves_partial"></a>

## `BagWithoutCheckpointTests.test_abrupt_transfer_restart_uses_fresh_work_area_and_preserves_partial`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_abrupt_transfer_restart_uses_fresh_work_area_and_preserves_partial`.

**Código:** [test_bagit_no_checkpoint.py, linha 113](../../tests/test_bagit_no_checkpoint.py#L113).

**Objetivo:** Reconstruir em área nova após encerramento abrupto sem checkpoint.

**Condições de entrada:** Subprocesso real encerra com os._exit(89) após primeira transferência.

**Como é feito:** Conferir destino não publicado; reiniciar sem proteção e verificar área parcial anterior.

**Condições de saída e aprovação:** Novo pacote válido, zero transferências reutilizadas e parcial anterior preservado; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_abrupt_transfer_restart_uses_fresh_work_area_and_preserves_partial -v
```

<a id="bagwithoutcheckpointtests-test_crash_after_publication_preserves_valid_bag_and_move_originals"></a>

## `BagWithoutCheckpointTests.test_crash_after_publication_preserves_valid_bag_and_move_originals`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_crash_after_publication_preserves_valid_bag_and_move_originals`.

**Código:** [test_bagit_no_checkpoint.py, linha 139](../../tests/test_bagit_no_checkpoint.py#L139).

**Objetivo:** Preservar pacote publicado e originais quando há queda antes da limpeza move.

**Condições de entrada:** Subprocesso encerra com os._exit(89) ao entrar em finish no modo move.

**Como é feito:** Validar pacote, conferir originais e tentar reinício no mesmo destino.

**Condições de saída e aprovação:** Pacote válido e originais presentes; reinício recusa destino ocupado; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_crash_after_publication_preserves_valid_bag_and_move_originals -v
```

<a id="bagwithoutcheckpointtests-test_move_cleanup_failure_keeps_complete_valid_published_bag"></a>

## `BagWithoutCheckpointTests.test_move_cleanup_failure_keeps_complete_valid_published_bag`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_move_cleanup_failure_keeps_complete_valid_published_bag`.

**Código:** [test_bagit_no_checkpoint.py, linha 158](../../tests/test_bagit_no_checkpoint.py#L158).

**Objetivo:** Manter todos os conteúdos no pacote se a remoção dos originais falhar.

**Condições de entrada:** Modo move sem proteção; unlink do segundo original falha.

**Como é feito:** Executar API e inspecionar pacote e originais restantes.

**Condições de saída e aprovação:** Pacote completo e válido; primeiro original já removido está no pacote; segundo original preservado; nenhum SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_move_cleanup_failure_keeps_complete_valid_published_bag -v
```

<a id="bagwithoutcheckpointtests-test_worker_pause_same_process_and_restart_after_stop_without_checkpoint"></a>

## `BagWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop_without_checkpoint`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop_without_checkpoint`.

**Código:** [test_bagit_no_checkpoint.py, linha 172](../../tests/test_bagit_no_checkpoint.py#L172).

**Objetivo:** Pausar o processo em memória e exigir reconstrução após parar.

**Condições de entrada:** Worker real; wrapper bloqueia hash de b.txt na transferência.

**Como é feito:** Pausar/retomar mesmo PID, parar, tentar resume e reiniciar.

**Condições de saída e aprovação:** Resume após parada é recusado; reinício transfere novamente a.txt e publica pacote válido sem SQLite.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_worker_pause_same_process_and_restart_after_stop_without_checkpoint -v
```

<a id="bagwithoutcheckpointtests-test_real_screen_option_is_off_by_default_and_reaches_cli"></a>

## `BagWithoutCheckpointTests.test_real_screen_option_is_off_by_default_and_reaches_cli`

**Identificador:** `test_bagit_no_checkpoint.BagWithoutCheckpointTests.test_real_screen_option_is_off_by_default_and_reaches_cli`.

**Código:** [test_bagit_no_checkpoint.py, linha 228](../../tests/test_bagit_no_checkpoint.py#L228).

**Objetivo:** Expor e encaminhar a opção da tela BagIt.

**Condições de entrada:** Tk real sem profiles externos e callback de enqueue simulado.

**Como é feito:** Preencher origem/nome/destino, conferir padrão desmarcado, marcar e executar; construir argv real.

**Condições de saída e aprovação:** Job contém disable_abrupt_recovery=true e CLI recebe --disable-abrupt-recovery.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bagit_no_checkpoint.py -k BagWithoutCheckpointTests.test_real_screen_option_is_off_by_default_and_reaches_cli -v
```
