# Profiles BagIt na interface

[Voltar ao catálogo](README.md)

Total: **9 testes**.

## Preparação e método comuns

Todos os casos usam uma janela Tk/ttkbootstrap real, oculta, profiles JSON temporários e eventos reais da combobox. Descoberta de profiles, diálogo de arquivo, mensagens e função de enqueue são simulados; nenhum pacote é gerado. setUp cria first com first_value=first default e second com second_value=B (opções A/B), além da origem e destino da tela.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -v
```

## Casos documentados

- [BagProfileUiTests.test_switching_selection_immediately_rebuilds_fields_and_uses_new_profile](#bagprofileuitests-test_switching_selection_immediately_rebuilds_fields_and_uses_new_profile)
- [BagProfileUiTests.test_manual_load_uses_selected_profile_instead_of_previous_path](#bagprofileuitests-test_manual_load_uses_selected_profile_instead_of_previous_path)
- [BagProfileUiTests.test_external_profile_is_registered_and_can_switch_back_to_local](#bagprofileuitests-test_external_profile_is_registered_and_can_switch_back_to_local)
- [BagProfileUiTests.test_new_profile_is_discovered_with_screen_open](#bagprofileuitests-test_new_profile_is_discovered_with_screen_open)
- [BagProfileUiTests.test_opening_dropdown_refreshes_profile_list](#bagprofileuitests-test_opening_dropdown_refreshes_profile_list)
- [BagProfileUiTests.test_invalid_external_profile_preserves_previous_selection_and_fields](#bagprofileuitests-test_invalid_external_profile_preserves_previous_selection_and_fields)
- [BagProfileUiTests.test_invalid_selected_profile_restores_previous_selection](#bagprofileuitests-test_invalid_selected_profile_restores_previous_selection)
- [BagProfileUiTests.test_profile_edited_on_disk_can_be_reloaded](#bagprofileuitests-test_profile_edited_on_disk_can_be_reloaded)
- [BagProfileUiTests.test_external_profiles_with_same_filename_remain_distinct](#bagprofileuitests-test_external_profiles_with_same_filename_remain_distinct)

<a id="bagprofileuitests-test_switching_selection_immediately_rebuilds_fields_and_uses_new_profile"></a>

## `BagProfileUiTests.test_switching_selection_immediately_rebuilds_fields_and_uses_new_profile`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_switching_selection_immediately_rebuilds_fields_and_uses_new_profile`.

**Código:** [test_bag_profile_ui.py, linha 90](../../tests/test_bag_profile_ui.py#L90).

**Objetivo:** Atualizar campos e payload ao trocar o profile selecionado.

**Condições de entrada:** Tk real; profiles first e second, com defaults first default e B; enfileiramento simulado.

**Como é feito:** Guardar widget do primeiro profile; selecionar second por evento da combobox, executar; selecionar first e executar novamente.

**Condições de saída e aprovação:** Widget antigo destruído, novo campo vale B; payload aponta para second e second_value=B; ao voltar usa first_value=first default.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_switching_selection_immediately_rebuilds_fields_and_uses_new_profile -v
```

<a id="bagprofileuitests-test_manual_load_uses_selected_profile_instead_of_previous_path"></a>

## `BagProfileUiTests.test_manual_load_uses_selected_profile_instead_of_previous_path`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_manual_load_uses_selected_profile_instead_of_previous_path`.

**Código:** [test_bag_profile_ui.py, linha 102](../../tests/test_bag_profile_ui.py#L102).

**Objetivo:** Carregar campos a partir da seleção atual.

**Condições de entrada:** Selector ajustado para second sem emitir evento de seleção.

**Como é feito:** Invocar Carregar campos e Executar.

**Condições de saída e aprovação:** Campo vale B e payload profile aponta para second.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_manual_load_uses_selected_profile_instead_of_previous_path -v
```

<a id="bagprofileuitests-test_external_profile_is_registered_and_can_switch_back_to_local"></a>

## `BagProfileUiTests.test_external_profile_is_registered_and_can_switch_back_to_local`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_external_profile_is_registered_and_can_switch_back_to_local`.

**Código:** [test_bag_profile_ui.py, linha 108](../../tests/test_bag_profile_ui.py#L108).

**Objetivo:** Registrar profile externo e permitir alternância com locais.

**Condições de entrada:** Profile external válido e dois locais disponíveis.

**Como é feito:** Simular diálogo de abrir arquivo externo; executar; trocar para second; atualizar lista; voltar ao rótulo externo e executar.

**Condições de saída e aprovação:** Rótulo externo integra a lista, parâmetros external_value=external default, seleção local funciona e externo continua selecionável após atualização.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_external_profile_is_registered_and_can_switch_back_to_local -v
```

<a id="bagprofileuitests-test_new_profile_is_discovered_with_screen_open"></a>

## `BagProfileUiTests.test_new_profile_is_discovered_with_screen_open`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_new_profile_is_discovered_with_screen_open`.

**Código:** [test_bag_profile_ui.py, linha 121](../../tests/test_bag_profile_ui.py#L121).

**Objetivo:** Descobrir profile novo sem reabrir a tela.

**Condições de entrada:** Tela aberta; third.json criado e adicionado à lista simulada de descoberta.

**Como é feito:** Invocar Atualizar profiles, selecionar third e Executar.

**Condições de saída e aprovação:** third aparece na combobox e payload contém o caminho do terceiro profile.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_new_profile_is_discovered_with_screen_open -v
```

<a id="bagprofileuitests-test_opening_dropdown_refreshes_profile_list"></a>

## `BagProfileUiTests.test_opening_dropdown_refreshes_profile_list`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_opening_dropdown_refreshes_profile_list`.

**Código:** [test_bag_profile_ui.py, linha 129](../../tests/test_bag_profile_ui.py#L129).

**Objetivo:** Atualizar lista ao abrir o seletor.

**Condições de entrada:** Tela aberta e terceiro profile disponibilizado após a montagem.

**Como é feito:** Invocar via Tcl o postcommand da combobox.

**Condições de saída e aprovação:** third aparece nos valores da lista. Não há envio de job neste cenário.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_opening_dropdown_refreshes_profile_list -v
```

<a id="bagprofileuitests-test_invalid_external_profile_preserves_previous_selection_and_fields"></a>

## `BagProfileUiTests.test_invalid_external_profile_preserves_previous_selection_and_fields`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_invalid_external_profile_preserves_previous_selection_and_fields`.

**Código:** [test_bag_profile_ui.py, linha 135](../../tests/test_bag_profile_ui.py#L135).

**Objetivo:** Preservar seleção e campos ao abrir profile externo inválido.

**Condições de entrada:** first selecionado; JSON externo com ui_options como lista.

**Como é feito:** Simular diálogo retornando o inválido e invocar Abrir JSON….

**Condições de saída e aprovação:** Um diálogo de erro, seleção continua first e campo mantém first default.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_invalid_external_profile_preserves_previous_selection_and_fields -v
```

<a id="bagprofileuitests-test_invalid_selected_profile_restores_previous_selection"></a>

## `BagProfileUiTests.test_invalid_selected_profile_restores_previous_selection`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_invalid_selected_profile_restores_previous_selection`.

**Código:** [test_bag_profile_ui.py, linha 144](../../tests/test_bag_profile_ui.py#L144).

**Objetivo:** Restaurar seleção anterior se o profile selecionado estiver inválido.

**Condições de entrada:** first carregado; arquivo second sobrescrito com invalid json.

**Como é feito:** Selecionar second emitindo evento real da combobox.

**Condições de saída e aprovação:** Um diálogo de erro; seleção retorna a first e campo mantém first default.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_invalid_selected_profile_restores_previous_selection -v
```

<a id="bagprofileuitests-test_profile_edited_on_disk_can_be_reloaded"></a>

## `BagProfileUiTests.test_profile_edited_on_disk_can_be_reloaded`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_profile_edited_on_disk_can_be_reloaded`.

**Código:** [test_bag_profile_ui.py, linha 151](../../tests/test_bag_profile_ui.py#L151).

**Objetivo:** Recarregar profile editado no disco.

**Condições de entrada:** first já carregado; arquivo regravado com updated_value e new default.

**Como é feito:** Invocar Carregar campos e Executar.

**Condições de saída e aprovação:** Payload contém profile_param=[updated_value=new default].

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_profile_edited_on_disk_can_be_reloaded -v
```

<a id="bagprofileuitests-test_external_profiles_with_same_filename_remain_distinct"></a>

## `BagProfileUiTests.test_external_profiles_with_same_filename_remain_distinct`

**Identificador:** `test_bag_profile_ui.BagProfileUiTests.test_external_profiles_with_same_filename_remain_distinct`.

**Código:** [test_bag_profile_ui.py, linha 156](../../tests/test_bag_profile_ui.py#L156).

**Objetivo:** Distinguir profiles externos com mesmo nome de arquivo.

**Condições de entrada:** Dois external.json em pastas one e two, com defaults distintos.

**Como é feito:** Abrir ambos com diálogo simulado; guardar rótulos; selecionar e executar cada um.

**Condições de saída e aprovação:** Rótulos diferentes e payloads value=one e value=two correspondentes à seleção.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -k BagProfileUiTests.test_external_profiles_with_same_filename_remain_distinct -v
```
