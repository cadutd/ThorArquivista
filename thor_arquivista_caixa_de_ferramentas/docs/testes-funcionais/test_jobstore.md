# Persistência e limite de logs

[Voltar ao catálogo](README.md)

Total: **2 testes**.

## Preparação e método comuns

Cada caso cria JobStore real apontando para JSON em TemporaryDirectory. Threads reais no teste concorrente. Não usa banco de dados externo nem a fila do usuário.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_jobstore.py -v
```

## Casos documentados

- [JobStoreTests.test_multiple_instances_can_append_logs_to_same_file_concurrently](#jobstoretests-test_multiple_instances_can_append_logs_to_same_file_concurrently)
- [JobStoreTests.test_bulk_logs_are_limited_per_job](#jobstoretests-test_bulk_logs_are_limited_per_job)

<a id="jobstoretests-test_multiple_instances_can_append_logs_to_same_file_concurrently"></a>

## `JobStoreTests.test_multiple_instances_can_append_logs_to_same_file_concurrently`

**Identificador:** `test_jobstore.JobStoreTests.test_multiple_instances_can_append_logs_to_same_file_concurrently`.

**Código:** [test_jobstore.py, linha 12](../../tests/test_jobstore.py#L12).

**Objetivo:** Persistir logs escritos por instâncias concorrentes.

**Condições de entrada:** JSON temporário com job VERIFY_FIXITY; seis threads, cada qual com sua instância JobStore.

**Como é feito:** Cada thread adiciona 25 mensagens; iniciar todas, aguardar join e ler logs com nova instância.

**Condições de saída e aprovação:** 150 logs recuperados; mensagens worker=0 line=0 e worker=5 line=24 presentes. Não testa concorrência entre processos independentes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_jobstore.py -k JobStoreTests.test_multiple_instances_can_append_logs_to_same_file_concurrently -v
```

<a id="jobstoretests-test_bulk_logs_are_limited_per_job"></a>

## `JobStoreTests.test_bulk_logs_are_limited_per_job`

**Identificador:** `test_jobstore.JobStoreTests.test_bulk_logs_are_limited_per_job`.

**Código:** [test_jobstore.py, linha 36](../../tests/test_jobstore.py#L36).

**Objetivo:** Limitar histórico preservando mensagens mais recentes.

**Condições de entrada:** JobStore temporário com max_logs_per_job=100 e job vazio.

**Como é feito:** Inserir lote de 150 mensagens INFO line=0 até line=149 e reler o arquivo.

**Condições de saída e aprovação:** Exatamente 100 logs, primeiro line=50 e último line=149.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_jobstore.py -k JobStoreTests.test_bulk_logs_are_limited_per_job -v
```
