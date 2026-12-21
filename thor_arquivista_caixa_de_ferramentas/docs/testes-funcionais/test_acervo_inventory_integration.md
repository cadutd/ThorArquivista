# Inventario: Worker real e interface offline

[Voltar ao catálogo](README.md)

Total: **6 testes**.

## Preparação e método comuns

InventoryWorkerTests usa fila JSON temporaria, subprocesso real do script e wrapper que apenas instrumenta leituras/falhas. A pausa e cooperativa, sem suspender transacao SQLite. InventoryUiTests monta Tk real e executa resumo, consulta e exportacao em ThreadPoolExecutor; enfileiramento e dialogos sao simulados quando indicado. Todos os dados ficam fora de acervos de producao.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory_integration.py -v
```

## Casos documentados

- [InventoryWorkerTests.test_worker_generates_operation_before_launch_and_requeue_is_idempotent](#inventoryworkertests-test_worker_generates_operation_before_launch_and_requeue_is_idempotent)
- [InventoryWorkerTests.test_cooperative_pause_stop_and_resume_preserve_sqlite_and_job_operation](#inventoryworkertests-test_cooperative_pause_stop_and_resume_preserve_sqlite_and_job_operation)
- [InventoryWorkerTests.test_published_partial_is_explicit_worker_error_and_premis_warning](#inventoryworkertests-test_published_partial_is_explicit_worker_error_and_premis_warning)
- [InventoryWorkerTests.test_builder_rejects_invalid_selection_and_shell_is_not_used](#inventoryworkertests-test_builder_rejects_invalid_selection_and_shell_is_not_used)
- [InventoryUiTests.test_real_ui_opens_and_queries_offline_and_exports_in_background](#inventoryuitests-test_real_ui_opens_and_queries_offline_and_exports_in_background)
- [InventoryUiTests.test_ui_enqueues_new_uuid_and_resumes_recoverable_operation](#inventoryuitests-test_ui_enqueues_new_uuid_and_resumes_recoverable_operation)

<a id="inventoryworkertests-test_worker_generates_operation_before_launch_and_requeue_is_idempotent"></a>

## `InventoryWorkerTests.test_worker_generates_operation_before_launch_and_requeue_is_idempotent`

**Identificador:** `test_acervo_inventory_integration.InventoryWorkerTests.test_worker_generates_operation_before_launch_and_requeue_is_idempotent`.

**Código:** [test_acervo_inventory_integration.py, linha 87](../../tests/test_acervo_inventory_integration.py#L87).

**Objetivo:** Persistir UUID antes do processo e tornar reenfileiramento idempotente.

**Condições de entrada:** Worker/JobStore reais, wrapper do script real e dois arquivos temporarios.

**Como é feito:** Enfileirar sem UUID, aguardar done, conferir publicacao/PREMIS; reenfileirar mesmo job.

**Condições de saída e aprovação:** UUID persistido, dois arquivos publicados e apenas uma execucao apos replay.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory_integration.py -k InventoryWorkerTests.test_worker_generates_operation_before_launch_and_requeue_is_idempotent -v
```

<a id="inventoryworkertests-test_cooperative_pause_stop_and_resume_preserve_sqlite_and_job_operation"></a>

## `InventoryWorkerTests.test_cooperative_pause_stop_and_resume_preserve_sqlite_and_job_operation`

**Identificador:** `test_acervo_inventory_integration.InventoryWorkerTests.test_cooperative_pause_stop_and_resume_preserve_sqlite_and_job_operation`.

**Código:** [test_acervo_inventory_integration.py, linha 98](../../tests/test_acervo_inventory_integration.py#L98).

**Objetivo:** Pausar cooperativamente e retomar staging apos parada.

**Condições de entrada:** Worker real, arquivo pequeno e outro de 8 MiB limitado a 4 MiB/s; leituras instrumentadas em arquivo local.

**Como é feito:** Aguardar leitura grande, pausar e conferir contador parado; consultar SQLite; retomar mesmo processo; parar, reenfileirar como retomar e concluir.

**Condições de saída e aprovação:** Contador nao avanca na pausa, banco consultavel, mesmo processo no resume; stopped intermediario; mesmo UUID e pequeno lido uma vez apos retomada final.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory_integration.py -k InventoryWorkerTests.test_cooperative_pause_stop_and_resume_preserve_sqlite_and_job_operation -v
```

<a id="inventoryworkertests-test_published_partial_is_explicit_worker_error_and_premis_warning"></a>

## `InventoryWorkerTests.test_published_partial_is_explicit_worker_error_and_premis_warning`

**Identificador:** `test_acervo_inventory_integration.InventoryWorkerTests.test_published_partial_is_explicit_worker_error_and_premis_warning`.

**Código:** [test_acervo_inventory_integration.py, linha 123](../../tests/test_acervo_inventory_integration.py#L123).

**Objetivo:** Distinguir publicacao parcial no JobStore e PREMIS.

**Condições de entrada:** Wrapper real injeta PermissionError em b.bin.

**Como é feito:** Executar novo job e aguardar status error; ler execucao SQLite e evento PREMIS.

**Condições de saída e aprovação:** Mensagem Inventario publicado com erros, SQLite concluida_com_erros e PREMIS warning.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory_integration.py -k InventoryWorkerTests.test_published_partial_is_explicit_worker_error_and_premis_warning -v
```

<a id="inventoryworkertests-test_builder_rejects_invalid_selection_and_shell_is_not_used"></a>

## `InventoryWorkerTests.test_builder_rejects_invalid_selection_and_shell_is_not_used`

**Identificador:** `test_acervo_inventory_integration.InventoryWorkerTests.test_builder_rejects_invalid_selection_and_shell_is_not_used`.

**Código:** [test_acervo_inventory_integration.py, linha 133](../../tests/test_acervo_inventory_integration.py#L133).

**Objetivo:** Validar builder e construir argv sem shell.

**Condições de entrada:** Configuracao temporaria e UUIDs validos.

**Como é feito:** Tentar selecao ausente/NaN e montar argumentos validos.

**Condições de saída e aprovação:** Casos invalidos geram ValueError; caso valido retorna lista com banco preservado como argumento separado.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory_integration.py -k InventoryWorkerTests.test_builder_rejects_invalid_selection_and_shell_is_not_used -v
```

<a id="inventoryuitests-test_real_ui_opens_and_queries_offline_and_exports_in_background"></a>

## `InventoryUiTests.test_real_ui_opens_and_queries_offline_and_exports_in_background`

**Identificador:** `test_acervo_inventory_integration.InventoryUiTests.test_real_ui_opens_and_queries_offline_and_exports_in_background`.

**Código:** [test_acervo_inventory_integration.py, linha 194](../../tests/test_acervo_inventory_integration.py#L194).

**Objetivo:** Consultar e exportar pela interface com storage desconectado.

**Condições de entrada:** Tk real, inventario publicado, raiz renomeada e enqueue simulado.

**Como é feito:** Atualizar resumo e consultar bombeando event loop; simular destino CSV e exportar em thread.

**Condições de saída e aprovação:** Lista raiz/ocorrencia exibidas, CSV gerado e nenhum job de coleta enfileirado; sem erros de callback. SKIP se Tk indisponivel.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory_integration.py -k InventoryUiTests.test_real_ui_opens_and_queries_offline_and_exports_in_background -v
```

<a id="inventoryuitests-test_ui_enqueues_new_uuid_and_resumes_recoverable_operation"></a>

## `InventoryUiTests.test_ui_enqueues_new_uuid_and_resumes_recoverable_operation`

**Identificador:** `test_acervo_inventory_integration.InventoryUiTests.test_ui_enqueues_new_uuid_and_resumes_recoverable_operation`.

**Código:** [test_acervo_inventory_integration.py, linha 209](../../tests/test_acervo_inventory_integration.py#L209).

**Objetivo:** Enfileirar novo UUID e habilitar retomada recuperavel na interface.

**Condições de entrada:** Tk real, raiz cadastrada e fila simulada.

**Como é feito:** Selecionar raiz e executar; cancelar operacao correspondente pela API; carregar historico, selecionar execucao e invocar Retomar.

**Condições de saída e aprovação:** Payload novo com UUID; retomada habilitada e envia acao retomar para mesmo UUID; sem erro de callback. SKIP se Tk indisponivel.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory_integration.py -k InventoryUiTests.test_ui_enqueues_new_uuid_and_resumes_recoverable_operation -v
```
