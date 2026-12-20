# Fixidez: acesso, rede e caminhos Windows

[Voltar ao catálogo](README.md)

Total: **8 testes**.

## Preparação e método comuns

Casos de classificação usam funções reais com hash_file, os.stat, os.walk e sleep simulados conforme cada cenário. Testes de relatório e caminho longo usam arquivos temporários reais; main recebe sys.argv controlado e um worker. Somente o teste de caminho longo requer Windows; os cenários de rede não acessam compartilhamento real.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -v
```

## Casos documentados

- [VerifyFixityTests.test_extended_windows_paths](#verifyfixitytests-test_extended_windows_paths)
- [VerifyFixityTests.test_transient_read_failure_retries_entire_hash](#verifyfixitytests-test_transient_read_failure_retries_entire_hash)
- [VerifyFixityTests.test_missing_is_retried_and_access_errors_are_not_missing](#verifyfixitytests-test_missing_is_retried_and_access_errors_are_not_missing)
- [VerifyFixityTests.test_windows_network_not_found_is_error](#verifyfixitytests-test_windows_network_not_found_is_error)
- [VerifyFixityTests.test_missing_with_unavailable_root_is_error](#verifyfixitytests-test_missing_with_unavailable_root_is_error)
- [VerifyFixityTests.test_report_separates_corruption_missing_and_access_error](#verifyfixitytests-test_report_separates_corruption_missing_and_access_error)
- [VerifyFixityTests.test_directory_scan_failure_is_reported_and_fails_verification](#verifyfixitytests-test_directory_scan_failure_is_reported_and_fails_verification)
- [VerifyFixityTests.test_actual_long_path_with_accents](#verifyfixitytests-test_actual_long_path_with_accents)

<a id="verifyfixitytests-test_extended_windows_paths"></a>

## `VerifyFixityTests.test_extended_windows_paths`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_extended_windows_paths`.

**Código:** [test_verify_fixity.py, linha 16](../../tests/test_verify_fixity.py#L16).

**Objetivo:** Normalizar caminhos Windows locais e UNC sem duplicar prefixos.

**Condições de entrada:** Strings de caminho UNC, local C: e UNC já com prefixo estendido; windows=True.

**Como é feito:** Chamar io_path para os três casos sem acessar compartilhamento real.

**Condições de saída e aprovação:** UNC recebe prefixo estendido UNC, local recebe prefixo estendido local e caminho já estendido permanece igual.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_extended_windows_paths -v
```

<a id="verifyfixitytests-test_transient_read_failure_retries_entire_hash"></a>

## `VerifyFixityTests.test_transient_read_failure_retries_entire_hash`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_transient_read_failure_retries_entire_hash`.

**Código:** [test_verify_fixity.py, linha 24](../../tests/test_verify_fixity.py#L24).

**Objetivo:** Repetir cálculo completo após falha transitória de leitura.

**Condições de entrada:** hash_file simula OSError de I/O na primeira chamada e digest abc na segunda.

**Como é feito:** Chamar check_entry com hash esperado abc e sleep simulado.

**Condições de saída e aprovação:** Status OK e hash_file chamado exatamente duas vezes.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_transient_read_failure_retries_entire_hash -v
```

<a id="verifyfixitytests-test_missing_is_retried_and_access_errors_are_not_missing"></a>

## `VerifyFixityTests.test_missing_is_retried_and_access_errors_are_not_missing`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_missing_is_retried_and_access_errors_are_not_missing`.

**Código:** [test_verify_fixity.py, linha 31](../../tests/test_verify_fixity.py#L31).

**Objetivo:** Distinguir ausência de arquivo de falhas operacionais.

**Condições de entrada:** Raiz temporária acessível; hash_file simula ausência persistente, permissão negada, nome longo inválido ou I/O de rede.

**Como é feito:** Chamar check_entry para cada erro com sleep simulado.

**Condições de saída e aprovação:** Ausência vira MISSING após três chamadas; demais erros viram ERROR e detalhe contém caracteres=.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_missing_is_retried_and_access_errors_are_not_missing -v
```

<a id="verifyfixitytests-test_windows_network_not_found_is_error"></a>

## `VerifyFixityTests.test_windows_network_not_found_is_error`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_windows_network_not_found_is_error`.

**Código:** [test_verify_fixity.py, linha 43](../../tests/test_verify_fixity.py#L43).

**Objetivo:** Classificar indisponibilidade de rede Windows como erro.

**Condições de entrada:** FileNotFoundError com winerror=53 retornado por hash_file.

**Como é feito:** Chamar check_entry com sleep simulado.

**Condições de saída e aprovação:** Status ERROR, não MISSING. Não acessa uma rede real.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_windows_network_not_found_is_error -v
```

<a id="verifyfixitytests-test_missing_with_unavailable_root_is_error"></a>

## `VerifyFixityTests.test_missing_with_unavailable_root_is_error`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_missing_with_unavailable_root_is_error`.

**Código:** [test_verify_fixity.py, linha 49](../../tests/test_verify_fixity.py#L49).

**Objetivo:** Não classificar arquivo como ausente quando a raiz está inacessível.

**Condições de entrada:** hash_file lança FileNotFoundError e os.stat da raiz lança OSError de rede.

**Como é feito:** Chamar check_entry com simulações e sleep sem espera.

**Condições de saída e aprovação:** Status ERROR.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_missing_with_unavailable_root_is_error -v
```

<a id="verifyfixitytests-test_report_separates_corruption_missing_and_access_error"></a>

## `VerifyFixityTests.test_report_separates_corruption_missing_and_access_error`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_report_separates_corruption_missing_and_access_error`.

**Código:** [test_verify_fixity.py, linha 61](../../tests/test_verify_fixity.py#L61).

**Objetivo:** Separar íntegros, corrompidos, ausentes e erros no relatório.

**Condições de entrada:** good correto; bad diferente do hash esperado; denied com PermissionError; missing inexistente; manifesto com quatro entradas.

**Como é feito:** Chamar main com um worker, sys.argv controlado e captura de saída; ler TXT gerado.

**Condições de saída e aprovação:** Retorno 1; uma ocorrência em cada categoria; TSV inclui ERROR para denied e MISSING para missing.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_report_separates_corruption_missing_and_access_error -v
```

<a id="verifyfixitytests-test_directory_scan_failure_is_reported_and_fails_verification"></a>

## `VerifyFixityTests.test_directory_scan_failure_is_reported_and_fails_verification`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_directory_scan_failure_is_reported_and_fails_verification`.

**Código:** [test_verify_fixity.py, linha 89](../../tests/test_verify_fixity.py#L89).

**Objetivo:** Registrar enumeração incompleta como SCAN_ERROR.

**Condições de entrada:** Um arquivo good íntegro; os.walk simula onerror com PermissionError.

**Como é feito:** Executar main com captura de saída e ler relatório.

**Condições de saída e aprovação:** Retorno 1; relatório diz Busca de extras incompleta e Busca de extras: incompleta; TSV contém SCAN_ERROR para ponto e não ERROR para ponto.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_directory_scan_failure_is_reported_and_fails_verification -v
```

<a id="verifyfixitytests-test_actual_long_path_with_accents"></a>

## `VerifyFixityTests.test_actual_long_path_with_accents`

**Identificador:** `test_verify_fixity.VerifyFixityTests.test_actual_long_path_with_accents`.

**Código:** [test_verify_fixity.py, linha 111](../../tests/test_verify_fixity.py#L111).

**Objetivo:** Verificar arquivo real com caminho longo e acentos no Windows.

**Condições de entrada:** Windows; árvore ação/exposição/difusão formando caminho com mais de 260 caracteres e documento com bytes preserved.

**Como é feito:** Criar diretórios/arquivo usando io_path, construir manifesto e chamar main de verificação.

**Condições de saída e aprovação:** Comprimento maior que 260 confirmado e verificação retorna 0. SKIP fora do Windows; não usa compartilhamento UNC real.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_verify_fixity.py -k VerifyFixityTests.test_actual_long_path_with_accents -v
```
