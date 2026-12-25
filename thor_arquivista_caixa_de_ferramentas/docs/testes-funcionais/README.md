# Catálogo dos testes funcionais

Documentação dos **373 testes em 29 arquivos**, revisada em 21/12/2026. Inclui testes funcionais com arquivos e processos reais e os testes unitários e de componentes que sustentam esses fluxos. A contagem é de métodos `test_*`; subtestes e combinações de parâmetros não são contados como métodos adicionais.

Cada caso informa identificador, objetivo, preparação específica, procedimento, condições de saída, referência ao código e comando individual. A preparação comum de cada módulo complementa as condições individuais. A documentação descreve o que as asserções existentes verificam, sem transformar o nome do método em garantia adicional.

## Organização

| Módulo funcional | Arquivo de testes | Casos |
|---|---|---:|
| [Backup: logs Unicode sob ambiente cp1252](test_backup_unicode.md) | `test_backup_unicode.py` | 7 |
| [Comparação de manifestos por conteúdo](test_compare_manifests.md) | `test_compare_manifests.py` | 14 |
| [Backup: manifesto completo de origem e ordem das cópias](test_backup_source_manifest.md) | `test_backup_source_manifest.py` | 13 |
| [Worker: pausa, retomada e reinício por estado](test_worker_selected_resume.md) | `test_worker_selected_resume.py` | 6 |
| [Inventário: progresso em memória sem recuperação abrupta](test_inventory_no_checkpoint.md) | `test_inventory_no_checkpoint.py` | 10 |
| [Copiar: execução sem checkpoint](test_copy_no_checkpoint.md) | `test_copy_no_checkpoint.py` | 8 |
| [Validação BagIt: execução sem checkpoint](test_bag_validation_no_checkpoint.md) | `test_bag_validation_no_checkpoint.py` | 9 |
| [BagIt: construção sem checkpoint](test_bagit_no_checkpoint.md) | `test_bagit_no_checkpoint.py` | 10 |
| [Fixidez: execução sem checkpoint](test_fixity_no_checkpoint.md) | `test_fixity_no_checkpoint.py` | 8 |
| [Manifesto: execução sem checkpoint](test_hash_manifest_no_checkpoint.md) | `test_hash_manifest_no_checkpoint.py` | 8 |
| [Worker: tarefas órfãs na inicialização](test_worker_startup_recovery.md) | `test_worker_startup_recovery.py` | 8 |
| [Backup: checkpoint apenas em parada segura](test_backup_graceful_mode.md) | `test_backup_graceful_mode.py` | 14 |
| [Backup: escrita de checkpoints e recuperação](test_backup_checkpoint_io.md) | `test_backup_checkpoint_io.py` | 7 |
| [Inventario: coleta, publicacao e portabilidade](test_acervo_inventory.md) | `test_acervo_inventory.py` | 31 |
| [Inventario: Worker real e interface offline](test_acervo_inventory_integration.md) | `test_acervo_inventory_integration.py` | 6 |
| [Montagem das telas de backup](test_backup_gui.md) | `test_backup_gui.py` | 3 |
| [Editor de planos JSON](test_backup_plan_editor.md) | `test_backup_plan_editor.py` | 17 |
| [Backup: recuperação e ciclo de vida](test_backup_worker_lifecycle.md) | `test_backup_worker_lifecycle.py` | 20 |
| [Profiles BagIt na interface](test_bag_profile_ui.md) | `test_bag_profile_ui.py` | 9 |
| [Geração de pacotes BagIt](test_build_bag_lifecycle.md) | `test_build_bag_lifecycle.py` | 22 |
| [Cópia validada](test_copy_lifecycle.md) | `test_copy_lifecycle.py` | 22 |
| [Fixidez: checkpoint e controles](test_fixity_lifecycle.md) | `test_fixity_lifecycle.py` | 18 |
| [Geração de manifestos](test_hash_manifest.md) | `test_hash_manifest.py` | 20 |
| [Persistência e limite de logs](test_jobstore.md) | `test_jobstore.py` | 2 |
| [Layout e relatórios do backup](test_preservation_backup_layout.md) | `test_preservation_backup_layout.py` | 11 |
| [Integração entre scripts de preservação](test_preservation_backup_scripts.md) | `test_preservation_backup_scripts.py` | 16 |
| [Validação de pacotes BagIt](test_validate_bag_lifecycle.md) | `test_validate_bag_lifecycle.py` | 23 |
| [Fixidez: acesso, rede e caminhos Windows](test_verify_fixity.md) | `test_verify_fixity.py` | 8 |
| [Controle do Worker e processos filhos](test_worker_control.md) | `test_worker_control.py` | 23 |

## Preparação do ambiente

Executar os comandos na pasta `thor_arquivista_caixa_de_ferramentas`, com o Python e as dependências de `requirements.txt` disponíveis. A suíte usa `unittest`, sem exigir pytest. SQLite e Tkinter dependem da distribuição Python utilizada. Não há exigência de Docker nem serviços externos para estes casos.

```powershell
python -B -m unittest discover -s tests -v
python -B tests/run_backup_tests_html.py
```

O segundo comando executa a suíte e grava [o relatório HTML](../../tests/reports/backup_tests_report.html). Ele inclui os campos do catálogo, status, duração e detalhes de falhas. O relatório é um artefato de execução, não a especificação estática dos testes.

## Como interpretar resultados e códigos

- **PASS / ok:** todas as asserções passaram. Em testes negativos, uma exceção esperada ou um script com retorno diferente de zero é justamente a saída correta.
- **FAIL:** uma asserção não foi satisfeita; **ERROR:** ocorreu exceção não esperada; **SKIP:** o cenário não foi executado por uma condição expressa no teste.
- Na suíte documentada, a geração de manifesto espera `0` para sucesso e `1` para os cenários negativos exercitados. Fixidez distingue `1` para divergência/erro de leitura e `2` nos erros de entrada/publicação testados. Validação BagIt usa `2` para pacote inválido e `3` para erro operacional exercitado. Backup usa `75` para pausa cooperativa e `2` para falha nos casos que os verificam. Consulte cada caso: estes números não são um contrato universal de todos os scripts.
- Fila (`pending/running/paused/stopped/canceled/done/error`) e checkpoint (`RUNNING/PAUSED/STOPPED/CANCELED/COMPLETED/FAILED/...`) são estados diferentes, verificados separadamente quando o teste contém asserções para ambos.
- A fixidez com divergência pode concluir o job como `done` com aviso; a validação BagIt inválida é verificada como job `error` nos seus testes de ciclo de vida.

## Isolamento e limpeza

Os testes que gravam dados usam `TemporaryDirectory`, com arquivos, planos, fila e logs isolados. Fakes não acessam os exemplos de caminhos D:/E: do editor. Os testes de Worker encerram o Worker no teardown, aguardam até 8 segundos e verificam que a thread terminou. Wrappers temporários executam lógica real de produção, acrescentando barreiras e contadores para controlar o momento da pausa/falha; isso não equivale a simular toda a operação.

As janelas Tk são ocultas, destruídas no cleanup/finally; os testes também limpam o singleton de estilo e assinantes do ttkbootstrap. Os dados temporários são removidos ao final; para diagnóstico posterior, preserve stdout/stderr e o HTML. Não é necessário fornecer acervos de produção, editar jobs_db.json ou executar o app.py para rodar a suíte.

## Restrições e condições de SKIP

- Testes de Tk real são ignorados se não conseguirem inicializar a janela; importar uma dependência ausente pode gerar ERROR antes dessa condição.
- O teste real de caminho longo só roda no Windows. Ele usa disco local; os testes UNC e de rede restantes usam strings e falhas simuladas.
- O cenário de symlink é ignorado se `os.symlink` não for permitido. Hardlinks de BagIt usam `os.link` real no teste específico, sem uma condição própria de SKIP.
- As barreiras são liberadas por arquivos como release/finish; tempos de espera são limites para detectar travamentos. Uma máquina lenta pode exigir investigação do timeout; não se deve tratar timeout como PASS.
- Não execute várias instâncias da suíte simultaneamente no mesmo interpretador: alguns casos substituem sys.argv, funções globais e componentes Tk. A suíte usa isolamento por teste e execução sequencial do unittest.

## Evidência de execução

Na validação do inventário em 20/12/2026, Windows 11 e Python 3.13.5, a suíte executou 247 testes em 100,952 s: 245 passaram, zero falhas, zero erros e dois SKIPs (symlink indisponível e cenário exclusivo do Linux). Testes Tk e caminho longo Windows passaram. Os 37 testes novos do inventário tiveram 36 aprovações e um SKIP. No Linux/WSL com Python 3.8.10, os 31 testes do núcleo tiveram 30 aprovações e um SKIP exclusivo do Windows. Veja [evidências e limitações do inventário](../inventario/validacao.md). Na correção do progresso de cópia do backup em 21/12/2026, a regressão completa com Python 3.13.5 executou 248 testes em 101,535 s: 246 aprovados, zero falhas/erros e dois SKIPs. O teste novo confirmou logs de 50% antes do fim do subprocesso e 100% após conclusão. Na otimização dos checkpoints do backup em 21/12/2026, a suíte executou 255 testes em 104,291 s: 253 aprovados, zero falhas/erros e dois SKIPs. Os sete testes novos de escrita em lotes e recuperação passaram, incluindo encerramento abrupto real. No modo opcional sem recuperação abrupta, em 21/12/2026, a regressão completa executou 266 testes em 109,069 s: 264 aprovados, zero falhas/erros e dois SKIPs. Os onze testes do novo modo passaram; a revisão final do controle foi seguida por nova execução dos onze testes e dos vinte testes de ciclo de vida do backup. Na opção de execução independente do plano, em 21/12/2026, a suíte executou 269 testes em 121,926 s: 267 aprovados, zero falhas/erros e dois SKIPs. Os três testes novos comprovaram a precedência da escolha da tela nos dois sentidos, a retomada e a preservação do JSON original. Na reconciliação inicial de tarefas órfãs, em 21/12/2026, a suíte executou 277 testes em 123,171 s: 275 aprovados, zero falhas/erros e dois SKIPs. Os oito casos novos passaram, incluindo subprocessos reais ativos/encerrados e identidade divergente. No modo de geração de manifesto sem checkpoint, em 21/12/2026, a suíte executou 285 testes em 120,972 s: 283 aprovados, zero falhas/erros e dois SKIPs. Os oito testes novos passaram; após a revisão final das mensagens e do log de parada, esses oito testes foram executados novamente com sucesso. Na opção de fixidez sem checkpoint, em 21/12/2026, a regressão completa executou 293 testes em 157,743 s: 291 aprovados, zero falhas/erros e dois SKIPs. Os oito testes novos confirmaram relatório e divergências, ausência de SQLite, banco anterior intacto, trava, interrupção abrupta, controles do Worker e tela real. Na construção BagIt sem checkpoint, em 21/12/2026, a suíte executou 303 testes em 131,132 s: 301 aprovados, zero falhas/erros e dois SKIPs. Os dez testes novos passaram, cobrindo copy/link/move, interrupções, validação, preservação de destino/SQLite anteriores, Worker e tela real. Na validação BagIt sem checkpoint, em 21/12/2026, a suíte executou 312 testes em 131,573 s: 310 aprovados, zero falhas/erros e dois SKIPs. Os nove testes novos passaram, incluindo divergências, preservação de banco e relatório anteriores, trava, queda real, Worker e tela Tk. Na opção Copiar sem checkpoint, em 21/12/2026, a suíte executou 320 testes em 147,325 s: 318 aprovados, zero falhas/erros e dois SKIPs. Os oito casos novos passaram, cobrindo múltiplos destinos, SQLite anterior intacto, trava, transferência corrompida, queda real, Worker e tela Tk. Os 22 casos existentes de Copiar também passaram em execução isolada. No inventário com progresso em memória, em 21/12/2026, a suíte executou 330 testes em 148,542 s: 328 aprovados, zero falhas/erros e dois SKIPs. Os dez testes novos passaram, cobrindo staging volátil, WAL/FULL, rollback e queda real na publicação, política de retomada, múltiplas raízes, cache incremental, CLI, trava, Worker e tela Tk. Os 37 casos anteriores do inventário também foram executados isoladamente: 36 passaram e um foi ignorado por condição de plataforma. Na correção do botão superior Retomar para job selecionado, em 21/12/2026, a suíte executou 334 testes em 143,761 s: 332 aprovados, zero falhas/erros e dois SKIPs. Os quatro testes novos passaram isoladamente e na suíte completa: backups parados protegidos/cooperativos, seleção e prioridade da pausa global. Na política Retomar somente para Pausado e preservação da pausa no fechamento, em 21/12/2026, a suíte final executou 336 testes em 150,389 s: 334 aprovados, zero falhas/erros e dois SKIPs. Os seis cenários de seleção/pausa passaram, incluindo botões Tk reais, fechamento com pausa pendente/confirmada e reinício de parado. Os testes legados de controle foram atualizados para recusar Retomar em outros estados; recuperação explícita de checkpoint pela CLI continua coberta. No manifesto completo de origem e ordem das cópias, em 22/12/2026, a suíte final executou 349 testes em 157,318 s: 347 aprovados, zero falhas/erros e dois SKIPs. Os 13 casos novos passaram, incluindo reutilização sem leitura de conteúdo da origem, alterações de metadados, corrupção, compatibilidade, várias raízes, reinício, publicação e arredondamento para 40.000 arquivos. O Worker real confirmou ordem e percentual antes de o subprocesso terminar. Na comparação de manifestos por hash, em 22/12/2026, a suíte executou 363 testes em 183,516 s: 361 aprovados, zero falhas/erros e dois SKIPs. Os 14 testes novos passaram, incluindo contagens e listas, TXT/JSON, publicação e trava reais, Worker/PREMIS e menu/tela/popup Tk. As listagens opcionais iniciaram desmarcadas nos testes da tela. Na correção Unicode dos logs do backup, em 23/12/2026, a suíte executou 370 testes em 172,027 s: 368 aprovados, zero falhas/erros e dois SKIPs. Os sete testes novos passaram sob ambiente cp1252, com til combinante U+0303/CJK, CLI/Worker, verificador filho, manifesto e relatório avulsos e reinício após simulação da falha legada. A reprodução antes da correção confirmou charmap nos dois modos de proteção. Na tradução da tabela e limpeza de todos os status do Worker, em 23/12/2026, a suíte executou 373 testes em 176,158 s: 371 aprovados, zero falhas/erros e dois SKIPs. Os 23 testes do controle também passaram isoladamente. Os três cenários novos cobrem as sete ações de limpeza, recusa da confirmação, preservação dos arquivos e do processo pausado ativo e liberação da referência a pausa segura removida. Uma edição da documentação não constitui nova execução.

## Limites de cobertura

Este catálogo cobre todos os métodos automatizados encontrados, não todas as funcionalidades desejáveis. Não foram identificados testes diretos para análise/tratamento/exclusão de duplicatas, conversor PREMIS e painel de eventos PREMIS. Não atribua cobertura a esses fluxos a partir de testes de hashes ou eventos emitidos pelo backup. Veja a [análise de cobertura](../analise-cobertura-funcional.md).

## Manutenção

A fonte das descrições é [tests/functional_test_catalog.json](../../tests/functional_test_catalog.json), indexada pelo ID completo do unittest. O gerador lê a AST dos testes, sem importá-los, confere campos obrigatórios e correspondência exata dos IDs e produz este índice e um arquivo por módulo.

```powershell
python -B tools/generate_functional_test_docs.py
python -B tools/generate_functional_test_docs.py --check
```

Ao adicionar, remover ou renomear um teste, atualize o catálogo e a configuração de módulo no gerador se necessário. Ao mudar dados, etapas ou asserções, revise a descrição; a checagem automática detecta IDs e arquivos desatualizados, mas não substitui revisão semântica. O mesmo catálogo alimenta os metadados do relatório HTML.
