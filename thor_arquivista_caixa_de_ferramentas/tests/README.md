# Testes - Thor Arquivista

Esta pasta contém a suíte automatizada dos fluxos de geração e comparação de manifestos, fixidez, BagIt, cópia, backup, editor de planos e controle do Worker.

## Inventario de Acervos Digitais

Os testes `test_acervo_inventory.py` e `test_acervo_inventory_integration.py` cobrem coleta, publicacao, recuperacao, exportacao offline, Worker e Tk reais. Veja [criterios, ambientes e benchmark](../docs/inventario/validacao.md).

```powershell
python -B -m unittest discover -s tests -p test_acervo_inventory*.py -v
```

## Documentação de cada teste

O [catálogo completo dos 373 testes](../docs/testes-funcionais/README.md) descreve objetivo, condições de entrada, procedimento, condições de saída, comando individual e referência ao código. Cada módulo informa preparação comum, uso de arquivos/processos reais ou simulações e condições de SKIP.

A fonte das descrições é `functional_test_catalog.json`, compartilhada com o relatório HTML. Para regenerar ou conferir a documentação sem executar os testes:

```powershell
python -B tools/generate_functional_test_docs.py
python -B tools/generate_functional_test_docs.py --check
```

## Comparar manifestos: regressão funcional

```powershell
python -B -m unittest discover -s tests -p test_compare_manifests.py -v
```

Os 14 testes usam manifestos TXT/JSON e relatórios reais em diretórios temporários. Cobrem comparação por hash, as seis contagens solicitadas, renomeações, listagens opcionais independentes e desmarcadas na tela, duplicatas adicionais por grupo, saída padrão, entradas inválidas, preservação dos manifestos e do relatório anterior, trava, Worker/PREMIS e menu/tela/popup Tk.

Validação completa em 22/12/2026, Windows/Python 3.13.5: **363 testes em 183,516 s; 361 aprovados, dois ignorados, nenhuma falha ou erro**. A [documentação funcional](../docs/testes-funcionais/test_compare_manifests.md) descreve os casos individualmente. O relatório HTML de execução é gerado localmente e não é incluído no repositório.

## Backup Preservacional: ciclo de vida no worker

```powershell
python -B -m unittest discover -s tests -p test_backup_worker_lifecycle.py -v
```

Os testes funcionais usam arquivos e processos reais em pastas temporárias.
Cobrem interrupção em cada fase da publicação, cópia incorreta, reparo de destino,
preservação de versões, pausa, parada, cancelamento, retomada, reinício, erro e
repetição, plano imutável e trava contra operações concorrentes. A verificação
mantém relatórios e checkpoints dos processos filhos ao retomar. Testes com Tk
real acionam os botões das telas e confirmam a gestão exclusiva pelo Controle
do Worker, para backup e verificação.

## Copiar: regressão funcional

```powershell
python -B -m unittest discover -s tests -p test_copy_lifecycle.py -v
```

Os testes usam arquivos e processos reais para verificar múltiplos destinos,
SHA-256, caminhos com acentos e espaços, ocultos, pastas vazias, arquivos somente
leitura, manifestos da origem e preservação de arquivos extras. Cobrem cópia
interrompida, bytes incorretos, preservação do arquivo anterior, limpeza dos
temporários, checkpoints independentes, pausa, parada, retomada, reinício, jobs
com erro/cancelados e exclusão de execuções concorrentes. O teste de interface
confirma que Copiar apenas enfileira e que os botões de gestão funcionam no
Controle do Worker. Todos os dados e filas de teste são temporários.

## Profiles na tela Gerar Pacote BagIt

```powershell
python -B -m unittest discover -s tests -p test_bag_profile_ui.py -v
```

Os testes acionam a seleção real da combobox e verificam a atualização dos campos,
valores padrão e parâmetros do job. Cobrem troca entre profiles locais e externos,
JSONs externos com nomes iguais, descoberta com a tela aberta, recarga de arquivo
editado e preservação da seleção anterior quando um profile é inválido.

## Validar Pacote BagIt: regressão funcional

```powershell
python -B -m unittest discover -s tests -p test_validate_bag_lifecycle.py -v
```

Os testes usam pacotes reais e verificam payload, tags, ausências, corrupção,
extras, linhas repetidas, filtros de algoritmo e preservação do conteúdo do BagIt.
Também cobrem checkpoints e retomada explícita pela CLI, pausa do processo, reinício após parada,
arquivos e estrutura alterados durante a pausa, repetição de falhas de acesso,
reparo de pacote inválido, jobs cancelados, exclusão de execuções concorrentes
e preservação do relatório anterior diante de erro. O teste de interface aciona
os botões reais do Controle do Worker e confirma que Validar Pacote BagIt apenas
enfileira. Todos os dados de teste ficam em pastas temporárias.

## Gerar Pacote BagIt: regressão funcional

```powershell
python -B -m unittest discover -s tests -p test_build_bag_lifecycle.py -v
```

Os testes constroem e validam pacotes reais nos modos `copy`, `link` e `move`, com
SHA-256, SHA-512 e MD5, incluindo profiles, tagmanifest, filtros, caminhos e nome
do pacote. Também cobrem pausa, parada, retomada por checkpoint, reinício, jobs
com erro/cancelados, cópia danificada, fallback de hardlink e execução concorrente.
São simuladas interrupções durante a publicação e a remoção da origem, verificando
a preservação dos dados e das versões anteriores. O teste de interface confirma
que Gerar Pacote BagIt apenas enfileira e que a gestão funciona pelos botões reais
do Controle do Worker. Filas e arquivos de teste são temporários.

## Gerar Manifesto: regressão funcional

```powershell
python -B -m unittest discover -s tests -p test_hash_manifest.py -v
```

Os testes cobrem os algoritmos da tela, caminhos relativos com espaços e acentos,
ordenação, filtros, pasta vazia, exclusão dos arquivos auxiliares, checkpoints,
retomada com arquivos novos/alterados/removidos, reinício, exclusão de execuções
simultâneas e preservação do manifesto anterior diante de erros. Os testes de
ciclo de vida usam o script real com uma barreira de tempo controlada, processos
reais, fila temporária e controles do worker. Há também um teste dos botões reais
da tela Controle do Worker, que verifica que Gerar Manifesto apenas enfileira e
não oferece botões de gestão. Esse teste é ignorado somente quando o ambiente
não permite inicializar Tk.

Para executar a suíte completa:

```powershell
python -B -m unittest discover -s tests -v
```

## Controle do worker

Os cinco controles globais ficam no topo. O botão **Ambiente**, à direita, abre estado, intervalo, caminhos e contagens traduzidas. Não há controles de gestão no rodapé.

```powershell
python -B -m unittest discover -s tests -p test_worker_control.py -v
```

Os testes usam processos reais e uma fila JSON temporária, sem executar scripts de
produção nem alterar a fila do usuário. Cobrem início dos pendentes, parada,
pausa e retomada do mesmo processo, reinício de jobs em execução, pausados,
parados, com erro ou cancelados, cancelamento, proteção contra execução duplicada
e controle dos processos filhos.

Nos testes de suspensão nativa, Pausar suspende a execução e Retomar continua o mesmo processo. O botão superior Retomar também pode reenfileirar um job pausado recuperável selecionado quando o Worker não está pausado; jobs parados, com erro ou cancelados exigem Reiniciar. Parar encerra o
processo e mantém o job como `stopped`. Reiniciar encerra a execução anterior e
reenfileira os jobs pausados, parados, com erro e cancelados, preservando os
concluídos. Cada job reiniciado executa seu comando novamente; eventual retomada
por checkpoint depende do comportamento já existente no script.

## Índice

- [Executar](#executar)
- [Cobertura](#cobertura)
- [Testes da estrutura de destino e do relatório TXT](#testes-da-estrutura-de-destino-e-do-relatório-txt)
- [Verificação de fixidez: caminhos longos e rede](#verificação-de-fixidez-caminhos-longos-e-rede)
- [Validação de utilitários](#validação-de-utilitários)
- [Relatório HTML](#relatório-html)

## Executar

A partir da raiz do projeto:

```powershell
py tests\run_backup_tests_html.py
```

O comando executa todos os testes `unittest` e gera:

```text
tests/reports/backup_tests_report.html
```

## Cobertura

Os testes cobrem:

- tela **Backup Preservacional** com widgets simulados;
- tela **Editar Plano de Backup** com widgets simulados;
- criação, validação e salvamento de plano JSON;
- compatibilidade com chaves em português e chaves legadas;
- geração de manifesto de origem;
- comparação de manifestos;
- execução inicial do backup;
- manifestos relativos independentes e histórico por origem;
- verificação de múltiplas origens, origens vazias e algoritmo identificado automaticamente;
- proteção dos destinos antigos, nomes reservados e sobreposição de caminhos;
- execução incremental;
- relatório final TXT legível, com contagens, hashes, detalhes e seções vazias;
- versionamento de alterados;
- preservação de removidos;
- opções `algo`, `ignore_hidden` e `follow_symlinks`;
- parada segura por `STOP`;
- retomada por checkpoint;
- falha por origem inválida;
- verificação de fixidez e evento PREMIS `FIXITY_CHECK`.
- validação de pacote BagIt gerado pelo `build_bag.py`;
- detecção de payload corrompido e arquivo extra em `data/`.
- emissão de relatório TXT estruturado da verificação de fixidez para backup incremental;
- aplicação de backup incremental usando o relatório estruturado da verificação de fixidez.

## Testes da estrutura de destino e do relatório TXT

Para executar somente os testes de integração da estrutura por origem e do relatório final:

```powershell
python -B -m unittest discover -s tests -p test_preservation_backup_layout.py -v
```

Os testes usam pastas temporárias e verificam o incremental, os manifestos relativos por origem, o histórico, o versionamento, a pausa e a retomada. Também verificam a detecção de corrupção e de manifestos ausentes, origens vazias e a identificação automática do algoritmo.

O teste do relatório executa um backup inicial e um incremental com arquivos novos, alterados, iguais e removidos da origem. Confere as contagens, hashes completos, detalhes de versões preservadas e o caminho TXT registrado no checkpoint e no evento PREMIS. A origem vazia também é testada para garantir contagens zero e seções com `Nenhum`.

O TXT em `thor-backup/relatorios/` é o relatório operacional do backup. O HTML em `tests/reports/` é o resultado da suíte de testes.

## Verificação de fixidez: caminhos longos e rede

Os testes funcionais de checkpoint e gestão do job estão em `test_fixity_lifecycle.py`:

```powershell
python -B -m unittest discover -s tests -p test_fixity_lifecycle.py -v
```

Cobrem CLI real, pausa/retomada do processo, parada com preservação do relatório,
retomada por checkpoint, reinício completo, arquivos alterados, ausências e erros
que devem ser tentados novamente, busca atualizada de extras, bloqueio de saídas
concorrentes, preservação da saída em falhas e acionamento dos botões reais.
A gestão é testada exclusivamente no Controle do Worker; a tela Verificar
Fixidez deve apenas enfileirar. As filas, dados e checkpoints são temporários.

Execute apenas os testes de regressão de `verify_fixity.py`:

```powershell
python -m unittest discover -s tests -p test_verify_fixity.py -v
```

O arquivo `test_verify_fixity.py` cobre:

- conversão de caminhos locais e UNC para o formato estendido do Windows, sem duplicar prefixos existentes;
- leitura real e enumeração de um caminho com acentos e mais de 260 caracteres no Windows;
- nova tentativa após falha transitória de leitura;
- repetição da consulta a um arquivo ausente antes de classificá-lo como `MISSING`;
- distinção entre ausência, permissão negada, caminho longo inválido e falha de rede;
- raiz indisponível classificada como erro de acesso;
- contagens separadas de íntegros, corrompidos, ausentes e erros no relatório;
- falha de enumeração registrada como `SCAN_ERROR`, com busca de extras incompleta e código de saída `1`.

Para conferir também a integração com preservação e backup incremental:

```powershell
python -m unittest discover -s tests -p test_preservation_backup_scripts.py -v
```

O teste real de caminho longo é exclusivo do Windows e aparece como `SKIP` em outros sistemas. Os testes de falhas de rede usam simulações; a validação de um compartilhamento real exige nova execução da verificação no ambiente de origem.

## Validação de utilitários

O gerador de execução para Windows fica na raiz do projeto e pode ser validado com:

```powershell
python -m py_compile gerador_bat.py
python gerador_bat.py
```

A execução deve criar `executar_thor_arquivista.bat` e `Thor Arquivista.lnk`. O atalho usa `icons/favicon.ico`.

## Relatório HTML

O relatório HTML lista:

- total de testes;
- quantidade de sucessos, falhas, erros e ignorados;
- duração total;
- lista numerada dos testes executados;
- finalidade, pré-condições, procedimento e pós-condições de cada teste;
- status, duração e detalhes.

Um teste de symlink pode aparecer como `SKIP` quando o sistema operacional ou a política local não permite criar links simbólicos.

## Escrita dos checkpoints do backup

`test_backup_checkpoint_io.py` mede publicações de metadados, commits em lotes, retomada de JSON antigo, falha entre manifestos de duas origens e recuperação após encerramento abrupto real. Consulte [decisões e medição antes/depois](../docs/backup-checkpoint-io.md).

O modo opcional `options.disable_abrupt_recovery=true` é coberto por `test_backup_graceful_mode.py`: ausência de diário por arquivo, pausa/parada/cancelamento cooperativos, retomada, reinício, recusa de checkpoint após queda, editor real e fechamento seguro.

Os testes de execução também verificam a opção de recuperação na tela de Backup Preservacional, com precedência sobre o plano, nos dois sentidos e sem modificar o JSON original.

## Tarefas órfãs na inicialização

`test_worker_startup_recovery.py` verifica a conversão running → error quando não há processo associado, a preservação de processos ativos e demais estados, PID reutilizado, acesso negado, início idempotente e registro real da identidade do subprocesso. Veja [contrato de inicialização](../docs/worker-startup-recovery.md).

## Manifesto sem checkpoint

`test_hash_manifest_no_checkpoint.py` verifica a opção `--disable-abrupt-recovery`, saída e hashes corretos sem SQLite, preservação de checkpoint anterior, trava, falhas, encerramento abrupto real, pausa no mesmo processo e reinício completo após parada, além da opção na tela Tk.

## Fixidez sem checkpoint

`test_fixity_no_checkpoint.py` verifica a opção sem SQLite, classificações e relatório completos, preservação do banco anterior, trava, falha de publicação, encerramento abrupto real, controles do Worker e checkbox Tk.

## Construção BagIt sem checkpoint

`test_bagit_no_checkpoint.py` cobre copy/link/move sem SQLite, validação e publicação, preservação dos originais, destino ocupado, checkpoint anterior intacto, trava, quedas reais de subprocesso, falha de remoção no move, Worker e opção na tela Tk.

`test_bag_validation_no_checkpoint.py` cobre validação sem SQLite, divergências de payload e tags, cache anterior intacto, relatório externo e publicação segura, trava, queda real, Worker e checkbox na tela Tk.

`test_copy_no_checkpoint.py` cobre múltiplos destinos sem SQLite, preservação de checkpoint anterior, trava, corrupção de transferência, queda real com temporário não registrado, controles do Worker e checkbox na tela Tk.

`test_inventory_no_checkpoint.py` cobre staging em RAM, ausência de contadores periódicos persistidos, publicação transacional, queda real, política de retomada, modos incremental/verificação, staging anterior intacto, múltiplas raízes, CLI, trava, Worker e interface.

`test_worker_selected_resume.py` verifica retomada exclusiva de pausados, backup protegido/cooperativo reais, pausa preservada no fechamento inclusive durante preparação, recusa de outros estados, mudanças de seleção e reinício de parado.

`test_backup_source_manifest.py` cobre manifesto completo de origem, reutilização sem recálculo, metadados alterados, compatibilidade com checkpoints antigos, corrupção, vínculo de execução, falha de publicação, múltiplas raízes e ordem/percentual das cópias efetivas. O teste de progresso no Worker também verifica a contagem antes de o subprocesso terminar.

`test_compare_manifests.py` cobre comparação por hash, seis contagens, listagens opcionais, grupos duplicados, TXT/JSON, erros de entrada, relatório atômico, proteção dos manifestos, trava, saída padrão, Worker/PREMIS, menu e tela Tk com opções desmarcadas por padrão.

`test_backup_unicode.py` reproduz o erro charmap com til combinante U+0303 sob cp1252 e verifica UTF-8 nos logs CLI/Worker, verificação em processo filho, manifesto/relatório auxiliares e reinício após falha parcial, nos dois modos de proteção.

Os testes de `WorkerEnvironmentUiTests` também verificam tradução dos status na tabela, limpeza dos sete estados pelo combo real, confirmação recusada e preservação de processos pausados ativos.
