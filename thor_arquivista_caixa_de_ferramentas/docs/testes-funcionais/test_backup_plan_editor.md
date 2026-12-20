# Editor de planos JSON

[Voltar ao catálogo](README.md)

Total: **17 testes**.

## Preparação e método comuns

BackupPlanEditorTests usa variáveis, grade e saída simuladas; cenários com TemporaryDirectory gravam arquivos reais. BackupPlanEditorUiTests monta editor Tk/ttkbootstrap real, preenche entradas e Treeview e invoca os botões; usa origem/destinos temporários e simula diálogos. Captura report_callback_exception para detectar falhas ocultas dos callbacks; limpa janela, singleton de estilo e assinantes no cleanup. SKIP se Tk não inicializar. BackupPlanEditorPopupTests também verifica geometria de Toplevels, donos dos seletores e seis diálogos nativos Windows reais em subprocesso com fechamento automático e timeout. Os testes nativos têm SKIP fora do Windows; o cálculo com coordenadas negativas usa áreas sintéticas.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -v
```

## Casos documentados

- [BackupPlanEditorTests.test_collect_plan_covers_screen_options](#backupplaneditortests-test_collect_plan_covers_screen_options)
- [BackupPlanEditorTests.test_apply_plan_accepts_legacy_portuguese_keys](#backupplaneditortests-test_apply_plan_accepts_legacy_portuguese_keys)
- [BackupPlanEditorTests.test_validate_editor_rejects_missing_required_fields](#backupplaneditortests-test_validate_editor_rejects_missing_required_fields)
- [BackupPlanEditorTests.test_validate_editor_rejects_duplicate_source_names](#backupplaneditortests-test_validate_editor_rejects_duplicate_source_names)
- [BackupPlanEditorTests.test_save_plan_writes_valid_json](#backupplaneditortests-test_save_plan_writes_valid_json)
- [BackupPlanEditorUiTests.test_save_buttons_explain_invalid_plan](#backupplaneditoruitests-test_save_buttons_explain_invalid_plan)
- [BackupPlanEditorUiTests.test_save_new_plan_asks_for_path_and_writes_json](#backupplaneditoruitests-test_save_new_plan_asks_for_path_and_writes_json)
- [BackupPlanEditorUiTests.test_save_existing_plan_updates_same_file_without_dialog](#backupplaneditoruitests-test_save_existing_plan_updates_same_file_without_dialog)
- [BackupPlanEditorUiTests.test_save_as_keeps_original_and_selects_new_file](#backupplaneditoruitests-test_save_as_keeps_original_and_selects_new_file)
- [BackupPlanEditorUiTests.test_cancel_save_dialog_keeps_current_path_and_files](#backupplaneditoruitests-test_cancel_save_dialog_keeps_current_path_and_files)
- [BackupPlanEditorUiTests.test_failed_save_as_reports_error_and_keeps_original_path](#backupplaneditoruitests-test_failed_save_as_reports_error_and_keeps_original_path)
- [BackupPlanEditorPopupTests.test_monitor_center_supports_negative_coordinates_and_large_popups](#backupplaneditorpopuptests-test_monitor_center_supports_negative_coordinates_and_large_popups)
- [BackupPlanEditorPopupTests.test_add_and_edit_source_popups_are_centered_on_owner_monitor](#backupplaneditorpopuptests-test_add_and_edit_source_popups_are_centered_on_owner_monitor)
- [BackupPlanEditorPopupTests.test_folder_pickers_use_editor_and_source_popup_as_owners](#backupplaneditorpopuptests-test_folder_pickers_use_editor_and_source_popup_as_owners)
- [BackupPlanEditorPopupTests.test_open_plan_picker_has_editor_owner](#backupplaneditorpopuptests-test_open_plan_picker_has_editor_owner)
- [BackupPlanEditorPopupTests.test_real_windows_messages_and_file_pickers_are_centered](#backupplaneditorpopuptests-test_real_windows_messages_and_file_pickers_are_centered)
- [BackupPlanEditorPopupTests.test_native_hook_is_removed_when_dialog_raises](#backupplaneditorpopuptests-test_native_hook_is_removed_when_dialog_raises)

<a id="backupplaneditortests-test_collect_plan_covers_screen_options"></a>

## `BackupPlanEditorTests.test_collect_plan_covers_screen_options`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorTests.test_collect_plan_covers_screen_options`.

**Código:** [test_backup_plan_editor.py, linha 67](../../tests/test_backup_plan_editor.py#L67).

**Objetivo:** Converter campos e opções da tela para o plano JSON.

**Condições de entrada:** Vars simuladas com nome plano, destino D:/Backup, duas origens docs/imgs; SHA-512, ignore_hidden e follow_symlinks ativos.

**Como é feito:** Chamar _collect_plan e comparar os campos do dicionário retornado.

**Condições de saída e aprovação:** name e destination corretos; sources preserva nomes/caminhos e options contém sha512 e as duas flags True. Não acessa os caminhos D:.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorTests.test_collect_plan_covers_screen_options -v
```

<a id="backupplaneditortests-test_apply_plan_accepts_legacy_portuguese_keys"></a>

## `BackupPlanEditorTests.test_apply_plan_accepts_legacy_portuguese_keys`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorTests.test_apply_plan_accepts_legacy_portuguese_keys`.

**Código:** [test_backup_plan_editor.py, linha 81](../../tests/test_backup_plan_editor.py#L81).

**Objetivo:** Carregar chaves legadas e em português.

**Condições de entrada:** Dicionário com nome/destino/pastas/opcoes, raiz, algorithm e flags em português; variáveis e grade simuladas.

**Como é feito:** Chamar _apply_plan com arquivo legado.json.

**Condições de saída e aprovação:** Vars recebem legado, E:/Bag e sha512; flags=1; grade contém origem e D:/Origem. Não lê um arquivo JSON real neste cenário.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorTests.test_apply_plan_accepts_legacy_portuguese_keys -v
```

<a id="backupplaneditortests-test_validate_editor_rejects_missing_required_fields"></a>

## `BackupPlanEditorTests.test_validate_editor_rejects_missing_required_fields`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorTests.test_validate_editor_rejects_missing_required_fields`.

**Código:** [test_backup_plan_editor.py, linha 99](../../tests/test_backup_plan_editor.py#L99).

**Objetivo:** Informar todos os campos obrigatórios ausentes.

**Condições de entrada:** Nome e destino vazios e grade de origens vazia.

**Como é feito:** Chamar _validate_editor com saída simulada capturando mensagens.

**Condições de saída e aprovação:** ValueError e mensagens para nome do backup, destino e inclusão de pelo menos uma pasta.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorTests.test_validate_editor_rejects_missing_required_fields -v
```

<a id="backupplaneditortests-test_validate_editor_rejects_duplicate_source_names"></a>

## `BackupPlanEditorTests.test_validate_editor_rejects_duplicate_source_names`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorTests.test_validate_editor_rejects_duplicate_source_names`.

**Código:** [test_backup_plan_editor.py, linha 111](../../tests/test_backup_plan_editor.py#L111).

**Objetivo:** Bloquear origens com nomes duplicados.

**Condições de entrada:** Duas linhas com nome origem apontando para diretório temporário existente.

**Como é feito:** Chamar _validate_editor.

**Condições de saída e aprovação:** ValueError e mensagem Nome de origem duplicado na saída.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorTests.test_validate_editor_rejects_duplicate_source_names -v
```

<a id="backupplaneditortests-test_save_plan_writes_valid_json"></a>

## `BackupPlanEditorTests.test_save_plan_writes_valid_json`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorTests.test_save_plan_writes_valid_json`.

**Código:** [test_backup_plan_editor.py, linha 122](../../tests/test_backup_plan_editor.py#L122).

**Objetivo:** Gravar JSON válido do plano.

**Condições de entrada:** Pasta temporária source existente, destino backup e saída plan.json; campos/grade simulados.

**Como é feito:** Chamar _save_plan com save_as=False e diálogos simulados; ler plan.json com json.loads.

**Condições de saída e aprovação:** Retorno True; JSON contém nome plano e exatamente a origem temporária cadastrada.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorTests.test_save_plan_writes_valid_json -v
```

<a id="backupplaneditoruitests-test_save_buttons_explain_invalid_plan"></a>

## `BackupPlanEditorUiTests.test_save_buttons_explain_invalid_plan`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorUiTests.test_save_buttons_explain_invalid_plan`.

**Código:** [test_backup_plan_editor.py, linha 198](../../tests/test_backup_plan_editor.py#L198).

**Objetivo:** Explicar por que Salvar e Salvar como recusam um plano inválido.

**Condições de entrada:** Tela Tk real com nome, destino e origens vazios; diálogos de erro e salvamento simulados.

**Como é feito:** Invocar os dois botões reais em subtestes e conferir diálogo, pré-visualização e ausência de escolha de arquivo.

**Condições de saída e aprovação:** Cada botão mostra um erro com Informe o nome do backup; saída mantém Pendências; nenhum diálogo de arquivo ou confirmação de sucesso e nenhuma exceção de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorUiTests.test_save_buttons_explain_invalid_plan -v
```

<a id="backupplaneditoruitests-test_save_new_plan_asks_for_path_and_writes_json"></a>

## `BackupPlanEditorUiTests.test_save_new_plan_asks_for_path_and_writes_json`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorUiTests.test_save_new_plan_asks_for_path_and_writes_json`.

**Código:** [test_backup_plan_editor.py, linha 209](../../tests/test_backup_plan_editor.py#L209).

**Objetivo:** Salvar plano novo pelo botão real e selecionar o JSON gravado.

**Condições de entrada:** Tela Tk preenchida com nome Unicode, destino e origem temporária válidos; caminho JSON ainda vazio.

**Como é feito:** Simular diálogo retornando novo plano.json; invocar Salvar e ler arquivo real com json.loads.

**Condições de saída e aprovação:** JSON contém nome esperado, campo de caminho aponta para arquivo gravado, diálogo pertence à página e há confirmação sem erro ou exceção de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorUiTests.test_save_new_plan_asks_for_path_and_writes_json -v
```

<a id="backupplaneditoruitests-test_save_existing_plan_updates_same_file_without_dialog"></a>

## `BackupPlanEditorUiTests.test_save_existing_plan_updates_same_file_without_dialog`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorUiTests.test_save_existing_plan_updates_same_file_without_dialog`.

**Código:** [test_backup_plan_editor.py, linha 220](../../tests/test_backup_plan_editor.py#L220).

**Objetivo:** Salvar alterações no caminho já preenchido sem pedir novo arquivo.

**Condições de entrada:** Tela Tk válida com caminho de existente.json e bytes anteriores no arquivo.

**Como é feito:** Invocar botão Salvar e ler JSON gravado.

**Condições de saída e aprovação:** JSON contém a origem documentos; diálogo de escolha de arquivo não é chamado; uma confirmação e nenhum erro ou exceção de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorUiTests.test_save_existing_plan_updates_same_file_without_dialog -v
```

<a id="backupplaneditoruitests-test_save_as_keeps_original_and_selects_new_file"></a>

## `BackupPlanEditorUiTests.test_save_as_keeps_original_and_selects_new_file`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorUiTests.test_save_as_keeps_original_and_selects_new_file`.

**Código:** [test_backup_plan_editor.py, linha 231](../../tests/test_backup_plan_editor.py#L231).

**Objetivo:** Gravar cópia do plano por Salvar como preservando o original.

**Condições de entrada:** Tela Tk válida com caminho de original.json contendo anterior; diálogo retorna copia.json.

**Como é feito:** Invocar Salvar como e comparar arquivo original, nova cópia JSON e caminho exibido.

**Condições de saída e aprovação:** Original inalterado; novo JSON com nome esperado; campo aponta para cópia; diálogo com parent=page e confirmação sem erro ou exceção de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorUiTests.test_save_as_keeps_original_and_selects_new_file -v
```

<a id="backupplaneditoruitests-test_cancel_save_dialog_keeps_current_path_and_files"></a>

## `BackupPlanEditorUiTests.test_cancel_save_dialog_keeps_current_path_and_files`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorUiTests.test_cancel_save_dialog_keeps_current_path_and_files`.

**Código:** [test_backup_plan_editor.py, linha 246](../../tests/test_backup_plan_editor.py#L246).

**Objetivo:** Cancelar a escolha de arquivo sem alterar o plano atual.

**Condições de entrada:** Tela Tk válida; diálogo retorna vazio; primeiro plano sem caminho e depois original.json existente.

**Como é feito:** Invocar Salvar no plano novo e Salvar como no existente.

**Condições de saída e aprovação:** Caminho vazio permanece vazio; caminho original e conteúdo anterior preservados; nenhum aviso de sucesso/erro ou exceção de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorUiTests.test_cancel_save_dialog_keeps_current_path_and_files -v
```

<a id="backupplaneditoruitests-test_failed_save_as_reports_error_and_keeps_original_path"></a>

## `BackupPlanEditorUiTests.test_failed_save_as_reports_error_and_keeps_original_path`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorUiTests.test_failed_save_as_reports_error_and_keeps_original_path`.

**Código:** [test_backup_plan_editor.py, linha 260](../../tests/test_backup_plan_editor.py#L260).

**Objetivo:** Preservar seleção original se a gravação de Salvar como falhar.

**Condições de entrada:** Tela Tk válida, original.json existente e diálogo indicando sem-permissao.json.

**Como é feito:** Invocar botão com Path.write_text simulando PermissionError; inspecionar caminho, arquivos e diálogo.

**Condições de saída e aprovação:** Campo e bytes do original intactos, destino novo inexistente, um erro com sem permissão, nenhuma confirmação de sucesso e nenhuma exceção de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorUiTests.test_failed_save_as_reports_error_and_keeps_original_path -v
```

<a id="backupplaneditorpopuptests-test_monitor_center_supports_negative_coordinates_and_large_popups"></a>

## `BackupPlanEditorPopupTests.test_monitor_center_supports_negative_coordinates_and_large_popups`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorPopupTests.test_monitor_center_supports_negative_coordinates_and_large_popups`.

**Código:** [test_backup_plan_editor.py, linha 284](../../tests/test_backup_plan_editor.py#L284).

**Objetivo:** Calcular centro da área útil incluindo monitores em coordenadas negativas.

**Condições de entrada:** Áreas sintéticas à esquerda e acima do monitor principal, e área menor que o popup.

**Como é feito:** Chamar centered_position com dimensões 720x150 e 720x600.

**Condições de saída e aprovação:** Posições (-1320,485) e (2520,-615) corretas; popup maior que área fica alinhado ao início da área. Não exige segundo monitor físico.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorPopupTests.test_monitor_center_supports_negative_coordinates_and_large_popups -v
```

<a id="backupplaneditorpopuptests-test_add_and_edit_source_popups_are_centered_on_owner_monitor"></a>

## `BackupPlanEditorPopupTests.test_add_and_edit_source_popups_are_centered_on_owner_monitor`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorPopupTests.test_add_and_edit_source_popups_are_centered_on_owner_monitor`.

**Código:** [test_backup_plan_editor.py, linha 291](../../tests/test_backup_plan_editor.py#L291).

**Objetivo:** Centralizar janelas reais de inclusão e edição de origem no monitor do editor.

**Condições de entrada:** Windows, Tk real, janela principal deslocada e origem cadastrada na Treeview.

**Como é feito:** Abrir popup de inclusão e edição; consultar GetWindowRect e área útil por MonitorFromWindow/GetMonitorInfoW; comparar centro e conferir grab modal.

**Condições de saída e aprovação:** Coordenadas observadas diferem no máximo dois pixels do centro; grab pertence ao popup; cada janela destruída no finally. SKIP fora do Windows.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorPopupTests.test_add_and_edit_source_popups_are_centered_on_owner_monitor -v
```

<a id="backupplaneditorpopuptests-test_folder_pickers_use_editor_and_source_popup_as_owners"></a>

## `BackupPlanEditorPopupTests.test_folder_pickers_use_editor_and_source_popup_as_owners`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorPopupTests.test_folder_pickers_use_editor_and_source_popup_as_owners`.

**Código:** [test_backup_plan_editor.py, linha 312](../../tests/test_backup_plan_editor.py#L312).

**Objetivo:** Associar seleção de destino e origem às janelas corretas.

**Condições de entrada:** Editor Tk real; askdirectory simulado para retornar cancelamento.

**Como é feito:** Invocar Selecionar no editor e no popup real de origem; inspecionar argumento parent dos seletores.

**Condições de saída e aprovação:** Seletor de destino recebe a página; seletor de origem recebe o próprio popup; sem exceção de callback e popup destruído no finally.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorPopupTests.test_folder_pickers_use_editor_and_source_popup_as_owners -v
```

<a id="backupplaneditorpopuptests-test_open_plan_picker_has_editor_owner"></a>

## `BackupPlanEditorPopupTests.test_open_plan_picker_has_editor_owner`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorPopupTests.test_open_plan_picker_has_editor_owner`.

**Código:** [test_backup_plan_editor.py, linha 328](../../tests/test_backup_plan_editor.py#L328).

**Objetivo:** Associar abertura do JSON ao editor e preservar cancelamento.

**Condições de entrada:** Editor Tk real e askopenfilename simulado retornando vazio.

**Como é feito:** Invocar Abrir e inspecionar parent e campo do caminho.

**Condições de saída e aprovação:** Parent é a Treeview do editor e caminho continua vazio, sem exceção de callback.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorPopupTests.test_open_plan_picker_has_editor_owner -v
```

<a id="backupplaneditorpopuptests-test_real_windows_messages_and_file_pickers_are_centered"></a>

## `BackupPlanEditorPopupTests.test_real_windows_messages_and_file_pickers_are_centered`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorPopupTests.test_real_windows_messages_and_file_pickers_are_centered`.

**Código:** [test_backup_plan_editor.py, linha 336](../../tests/test_backup_plan_editor.py#L336).

**Objetivo:** Validar centralização de seis tipos reais de diálogo nativo Windows.

**Condições de entrada:** Windows e subprocesso Python isolado com Tk real; janela principal deslocada da posição central.

**Como é feito:** Abrir showinfo/showwarning/showerror, abrir arquivo, salvar arquivo e selecionar pasta; hook centraliza e teste consulta GetWindowRect, agenda WM_CLOSE e compara posição com área útil. Subprocesso limitado a 20 segundos.

**Condições de saída e aprovação:** Seis tipos abertos e fechados automaticamente; todos os retângulos observados têm coordenadas exatas do centro e subprocesso retorna zero. Não grava arquivos. SKIP fora do Windows.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorPopupTests.test_real_windows_messages_and_file_pickers_are_centered -v
```

<a id="backupplaneditorpopuptests-test_native_hook_is_removed_when_dialog_raises"></a>

## `BackupPlanEditorPopupTests.test_native_hook_is_removed_when_dialog_raises`

**Identificador:** `test_backup_plan_editor.BackupPlanEditorPopupTests.test_native_hook_is_removed_when_dialog_raises`.

**Código:** [test_backup_plan_editor.py, linha 383](../../tests/test_backup_plan_editor.py#L383).

**Objetivo:** Liberar hook temporário mesmo se o diálogo falhar.

**Condições de entrada:** Windows, janela Tk válida e função de diálogo que simula RuntimeError.

**Como é feito:** Executar centered_dialog e observar chamada real de UnhookWindowsHookEx com wraps.

**Condições de saída e aprovação:** RuntimeError propagado e hook removido exatamente uma vez; sem janela nativa aberta. SKIP fora do Windows.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_plan_editor.py -k BackupPlanEditorPopupTests.test_native_hook_is_removed_when_dialog_raises -v
```
