# Análise de cobertura funcional

Data: 19/12/2026. Escopo: funcionalidades expostas pelos menus de `ui/main_window.py`, implementação dos testes e execução da suíte `unittest` no Windows com Python 3.14.4.

## Critério

Cobertura funcional significa presença de cenários que verificam comportamentos observáveis. Não equivale à cobertura de linhas, ramos ou requisitos completos. Os 194 métodos encontrados incluem testes unitários, de integração, de processos reais e de interface; não são 194 jornadas completas pela aplicação.

Classificação qualitativa: **ampla** indica múltiplos cenários normais, de falha e recuperação; **parcial** indica subconjunto dos comportamentos; **não identificada** indica ausência de testes diretos na suíte inspecionada. Nenhuma classificação implica cobertura completa.

## Matriz por funcionalidade

**Atualização de escopo em 20/12/2026:** Backup Incremental por Fixidez foi retirado do menu da aplicação. A matriz e a contagem abaixo registram o diagnóstico original, quando essa opção ainda estava visível. O script e seus testes permanecem como compatibilidade legada; Backup Preservacional é a opção recomendada na interface.

| Funcionalidade | Cobertura identificada | Evidência e limites |
|---|---|---|
| Gerar Manifesto | Ampla | `test_hash_manifest.py`: 20 testes; algoritmos, ordenação, filtros, saída anterior, falhas, checkpoint, pausa, parada, retomada, reinício e botões reais. |
| Verificar Fixidez | Ampla | `test_fixity_lifecycle.py`: 18; `test_verify_fixity.py`: 8; complementos em `test_preservation_backup_scripts.py`. Corrupção, ausências, extras, acesso, caminhos longos e ciclo de vida. Rede é simulada. |
| Gerar Pacote BagIt | Ampla | `test_build_bag_lifecycle.py`: 22; `test_bag_profile_ui.py`: 9. Copy/link/move, profiles, publicação recuperável, preservação de origem e versões, concorrência e interface. |
| Validar Pacote BagIt | Ampla | `test_validate_bag_lifecycle.py`: 23 e integração adicional. Payload, tags, estrutura, extras, manifestos repetidos, cache, recuperação e interface. |
| Copiar | Ampla | `test_copy_lifecycle.py`: 22. Múltiplos destinos, integridade, temporários, origem/destino alterados, arquivos somente leitura, recuperação e interface. |
| Backup Preservacional e verificação | Ampla | `test_backup_worker_lifecycle.py`: 19; `test_preservation_backup_layout.py`: 11; complementos no arquivo de scripts e GUI. Incremental, versões, removidos, múltiplas origens, plano imutável e interrupções nas fases da transação. |
| Backup Incremental por Fixidez | Parcial | Dois testes em `test_preservation_backup_scripts.py`: aplicação de CORRUPT/MISSING/ERROR, preservação de EXTRA, descarte de OK e dry-run. Invocam `main()` no processo do teste com relatório sintético. Sem teste direto do painel e do Worker para esse job. |
| Editar Plano de Backup | Parcial | `test_backup_plan_editor.py`: 5; montagem da tela em `test_backup_gui.py`. Valida campos, nomes repetidos, compatibilidade e JSON salvo; usa objetos/widgets simulados. Falta jornada real de abrir, editar e salvar pela interface. |
| Análise de Duplicatas | Não identificada | Sem testes diretos de `duplicate_finder.py` ou do painel. |
| Tratamento de Duplicatas | Não identificada | Sem testes diretos de decisões, geração/execução dos scripts de remoção ou quarentena e dashboards. |
| Excluir Duplicatas por Manifesto | Não identificada | Sem testes diretos de `delete_duplicates_by_manifest.py` ou do painel. Prioridade elevada pelo efeito destrutivo. |
| Conversor PREMIS | Não identificada | Sem testes diretos de `premis_converter.py` ou do painel para XML/CSV/JSON e validação XSD. |
| Eventos PREMIS: visualização | Não identificada | Existem asserções de eventos emitidos pelo backup, mas não testes diretos do painel de consulta. |
| Controle do Worker | Ampla no ciclo de vida | `test_worker_control.py`: 16 e testes por operação. Processos filhos, estados, cancelamento, reinício e botões reais. Exportação/cópia de logs e encerramento da janela principal não têm testes diretos identificados. |

São 14 funcionalidades agrupadas pelos menus: 7 com cobertura ampla, 2 parcial e 5 sem testes diretos identificados. Essa contagem dá o mesmo peso a funcionalidades de tamanhos diferentes e não representa percentual de requisitos ou código coberto.

## Inventário da suíte

| Arquivo | Métodos de teste |
|---|---:|
| `test_backup_gui.py` | 3 |
| `test_backup_plan_editor.py` | 5 |
| `test_backup_worker_lifecycle.py` | 19 |
| `test_bag_profile_ui.py` | 9 |
| `test_build_bag_lifecycle.py` | 22 |
| `test_copy_lifecycle.py` | 22 |
| `test_fixity_lifecycle.py` | 18 |
| `test_hash_manifest.py` | 20 |
| `test_jobstore.py` | 2 |
| `test_preservation_backup_layout.py` | 11 |
| `test_preservation_backup_scripts.py` | 16 |
| `test_validate_bag_lifecycle.py` | 23 |
| `test_verify_fixity.py` | 8 |
| `test_worker_control.py` | 16 |
| **Total** | **194** |

As linhas da matriz funcional compartilham arquivos; suas contagens não devem ser somadas. Subtestes podem exercitar várias combinações dentro de um mesmo método.

## Lacunas prioritárias

1. **Alta — exclusão e tratamento de duplicatas:** verificar preservação da origem e de arquivos únicos, duplicatas com nomes diferentes, sobreposição de pastas, links simbólicos, falhas de exclusão/quarentena, relatório de resultados e propagação do resultado ao Worker. Usar exclusivamente acervos temporários.
2. **Alta — incremental por relatório de fixidez:** adicionar relatório malformado/vazio, caminhos absolutos e `..`, links que apontem para fora da raiz, origem ausente, falhas/interrupções de cópia e preservação do arquivo anterior. A implementação usa `shutil.copy2` diretamente no destino; os dois testes atuais não demonstram preservação diante de cópia parcial. Incluir painel → fila → script → relatório e relatório realmente produzido pelo verificador.
3. **Média — conversão PREMIS:** testar conversões XML/CSV/JSON, ida e volta dos identificadores e vínculos, Unicode, campos repetidos, formatos inválidos, XSD válido/inválido e falhas de gravação.
4. **Média — jornadas da aplicação:** abrir funções pelo menu real, editar/salvar plano com Tk real, visualizar eventos, exportar/copiar logs, confirmar/cancelar fechamento com job ativo e verificar comportamento após reabrir a aplicação.
5. **Média — ambiente e persistência:** complementar falhas simuladas com cenários controlados de rede UNC real, indisponibilidade durante operação, falta de espaço e recuperação de arquivos de estado/checkpoint corrompidos. Já existem falhas de acesso e gravação simuladas; elas não substituem essas condições reais.

## Rastreabilidade e limites

- Na análise inicial, apenas 26 dos 194 testes tinham metadados descritivos. Essa lacuna de documentação foi posteriormente resolvida: `tests/functional_test_catalog.json` descreve os 194 casos com objetivo, entradas, procedimento e saídas, compartilhados pelo [catálogo completo](testes-funcionais/README.md) e pelo relatório HTML. Isso melhora a rastreabilidade, sem ampliar os cenários testados.
- O relatório HTML agrega todas as categorias sob o nome de backup e não informa cobertura percentual de código.
- Testes Tk podem ser ignorados se a interface não inicializar; symlinks também dependem das permissões locais. O resultado deve registrar explicitamente os testes ignorados.
- Testes com botões reais montam painéis e objetos de aplicação controlados; isso não comprova toda a inicialização e navegação da janela principal.
- `BUILD_SIP`, `FORMAT_IDENTIFY` e `PREMIS_EVENT` aparecem no mapa interno de jobs, mas não nos menus ativos inspecionados. Não entram no denominador das 14 funcionalidades; exigem avaliação adicional se fizerem parte do produto suportado.
- Alterações já presentes em configurações, fila, logs e profiles do usuário foram identificadas antes da execução. A análise não modifica implementação nem acrescenta testes.

## Execução

Comando: `python -B tests/run_backup_tests_html.py`.

Resultado: **194 testes processados em 104,172 segundos; 193 aprovados, zero falhas, zero erros e 1 ignorado**. O único ignorado foi `test_manifest_build_follow_symlinks_when_available`, por indisponibilidade de criação de symlinks no ambiente. Os testes com interface Tk real e o teste real de caminho longo com acentos no Windows passaram.

Artefatos: `tests/reports/backup_tests_report.html` e `tests/reports/coverage_analysis_run.log`.

A suíte passou nos cenários existentes, mas permanecem as lacunas funcionais descritas acima. Não foi instrumentada cobertura de linhas ou ramos; não há percentual de cobertura de código apurado nesta análise.
