# Montagem das telas de backup

[Voltar ao catálogo](README.md)

Total: **3 testes**.

## Preparação e método comuns

Interface simulada: FakeApp/FakeTtk/FakeVar/FakeText e registro de widgets reiniciado em setUp. Não abre Tk nem executa callbacks dos botões.

As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.

```powershell
python -B -m unittest discover -s tests -p test_backup_gui.py -v
```

## Casos documentados

- [BackupGuiTests.test_preservation_backup_operational_screen_exposes_all_actions](#backupguitests-test_preservation_backup_operational_screen_exposes_all_actions)
- [BackupGuiTests.test_backup_plan_editor_screen_exposes_json_editing_controls](#backupguitests-test_backup_plan_editor_screen_exposes_json_editing_controls)
- [BackupGuiTests.test_backup_plan_editor_builds_treeview_for_sources](#backupguitests-test_backup_plan_editor_builds_treeview_for_sources)

<a id="backupguitests-test_preservation_backup_operational_screen_exposes_all_actions"></a>

## `BackupGuiTests.test_preservation_backup_operational_screen_exposes_all_actions`

**Identificador:** `test_backup_gui.BackupGuiTests.test_preservation_backup_operational_screen_exposes_all_actions`.

**Código:** [test_backup_gui.py, linha 179](../../tests/test_backup_gui.py#L179).

**Objetivo:** Conferir controles da tela operacional de backup.

**Condições de entrada:** FakeApp, FakeTtk, FakeVar e FakeText; registro de widgets reiniciado por setUp; enqueue sem efeito.

**Como é feito:** Substituir componentes do painel por fakes, montar create_panel e inspecionar textos de botões e rótulos registrados.

**Condições de saída e aprovação:** Página FakeWidget; Abrir, Validar plano, Executar, Verificar integridade, Histórico e Fechar aba presentes; Retomar/Pausar com STOP/Parar/Reiniciar ausentes; rótulos Plano JSON/Destino do backup/Backup presentes. Não clica nem executa backup.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_gui.py -k BackupGuiTests.test_preservation_backup_operational_screen_exposes_all_actions -v
```

<a id="backupguitests-test_backup_plan_editor_screen_exposes_json_editing_controls"></a>

## `BackupGuiTests.test_backup_plan_editor_screen_exposes_json_editing_controls`

**Identificador:** `test_backup_gui.BackupGuiTests.test_backup_plan_editor_screen_exposes_json_editing_controls`.

**Código:** [test_backup_gui.py, linha 203](../../tests/test_backup_gui.py#L203).

**Objetivo:** Conferir controles da tela de edição do plano.

**Condições de entrada:** Widgets, variáveis e Text simulados sem display.

**Como é feito:** Montar editor com FakeApp e inspecionar registro de botões e rótulos.

**Condições de saída e aprovação:** Página FakeWidget; botões Novo/Abrir/Salvar/Salvar como/Selecionar/Adicionar pasta/Editar/Remover/Pré-visualizar JSON/Validar plano/Fechar aba e rótulos Nome do backup/Destino/Algoritmo/Origens presentes. Não valida callbacks.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_gui.py -k BackupGuiTests.test_backup_plan_editor_screen_exposes_json_editing_controls -v
```

<a id="backupguitests-test_backup_plan_editor_builds_treeview_for_sources"></a>

## `BackupGuiTests.test_backup_plan_editor_builds_treeview_for_sources`

**Identificador:** `test_backup_gui.BackupGuiTests.test_backup_plan_editor_builds_treeview_for_sources`.

**Código:** [test_backup_gui.py, linha 231](../../tests/test_backup_gui.py#L231).

**Objetivo:** Conferir a grade de origens criada pelo editor.

**Condições de entrada:** Mesmos fakes da montagem do editor.

**Como é feito:** Montar painel e filtrar o registro por widgets do tipo Treeview.

**Condições de saída e aprovação:** Exatamente uma Treeview com colunas name e path.

**Executar somente este caso, a partir da raiz do projeto:**

```powershell
python -B -m unittest discover -s tests -p test_backup_gui.py -k BackupGuiTests.test_backup_plan_editor_builds_treeview_for_sources -v
```
