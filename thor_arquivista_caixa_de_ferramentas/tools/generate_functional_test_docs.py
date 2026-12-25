"""Valida o catálogo contra o código e renderiza a documentação sem executar testes."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "tests/functional_test_catalog.json"
OUTPUT = ROOT / "docs/testes-funcionais"

SUITES = {
    "test_backup_unicode": ("Backup: logs Unicode sob ambiente cp1252", "Planos, arquivos, filas e logs reais em TemporaryDirectory. Nomes incluem til combinante U+0303 e CJK, sem renomeação ou normalização. Subprocessos CLI recebem PYTHONIOENCODING=cp1252/PYTHONUTF8=0; captura de bytes exige UTF-8 válido após correção. Worker e verificador filho são reais. Um caso simula deliberadamente o produtor legado para comprovar reinício após falha parcial."),
    "test_compare_manifests": ("Comparação de manifestos por conteúdo", "Manifestos TXT/JSON e relatórios reais em TemporaryDirectory; caminhos de arquivos originais são fictícios e não são abertos. CLI, trava, Worker, eventos PREMIS, menu MainApp, tela e popup Tk reais. Enqueue da tela é simulado. Falhas de publicação e mutação de entrada são injetadas; hardlink é conferido quando permitido pelo filesystem."),
    "test_backup_source_manifest": ("Backup: manifesto completo de origem e ordem das cópias", "Arquivos, manifestos e checkpoints reais em TemporaryDirectory. STOP pausa após primeira cópia; cache SQLite é removido em um caso e hash de origem é instrumentado/proibido para provar ausência de releitura. Corrompe manifesto, vínculo de execução, destino e origem em cenários isolados. Publicação JSON recebe falha injetada; nenhuma medição física de SSD ou estimativa de tempo é inferida."),
    "test_worker_selected_resume": ("Worker: pausa, retomada e reinício por estado", "Backups, fila e processos reais em pastas temporárias, com barreira na cópia de b.txt. Usa helpers do modo cooperativo sem herdar seus métodos de teste. Tela Tk real verifica seleção, estado e callback do botão Retomar apenas para pausados nos modos protegido e sem proteção; fechamento preserva pausa confirmada/pendente. O backend recusa resume em outros estados; somente a prioridade da pausa global usa Worker simulado."),
    "test_inventory_no_checkpoint": ("Inventário: progresso em memória sem recuperação abrupta", "SQLite, raízes e fila temporários, fora de dados de produção. Coleta e publicação reais, SQL instrumentado e conexão leitora independente. Falha transacional, cancelamento e subprocesso com os._exit testam preservação da base. CLI, trava e Worker reais; interface Tk com enfileiramento simulado. Staging temporário em RAM preserva WAL/FULL da base principal."),
    "test_copy_no_checkpoint": ("Copiar: execução sem checkpoint", "Origem, destinos e fila temporários. CLI, arquivos, SHA-256, locks, Worker e tela Tk reais; callback de enfileiramento da tela simulado. Transferência corrompida e subprocesso encerrado por os._exit verificam preservação do arquivo final e tratamento dos temporários sem registro."),
    "test_bag_validation_no_checkpoint": ("Validação BagIt: execução sem checkpoint", "Pacotes reais com payload e tagmanifest, relatórios externos e fila temporária. CLI, locks, Worker e tela Tk reais; enfileiramento da tela simulado. Falha de fsync e queda real com os._exit verificam preservação de resultados. Nenhum pacote de produção é utilizado."),
    "test_bagit_no_checkpoint": ("BagIt: construção sem checkpoint", "Origens, pacotes e fila temporários. CLI, validação, locks e Worker reais; falhas de transferência e remoção, processos encerrados com os._exit durante transferência e depois da publicação. Testes cobrem copy/link/move, preservação de checkpoint anterior e interface Tk real com profiles isolados."),
    "test_fixity_no_checkpoint": ("Fixidez: execução sem checkpoint", "Origem, manifesto e relatório temporários. CLI, trava e Worker reais; divergências de conteúdo/ausência/extras, falha de publicação e encerramento abrupto de subprocesso. Fixture bloqueia b.txt para verificar pausa no mesmo processo e reinício após parada. Tela Tk real com enfileiramento simulado e limpeza do estilo."),
    "test_hash_manifest_no_checkpoint": ("Manifesto: execução sem checkpoint", "Origem e saída em TemporaryDirectory. CLI, locks, cálculo e Worker reais; falhas pontuais de hash/publicação e processo com os._exit. A fixture do Worker bloqueia b.txt para verificar pausa no mesmo processo e reinício após parada; tela Tk real com callback de enqueue simulado e limpeza do estilo."),
    "test_worker_startup_recovery": ("Worker: tarefas órfãs na inicialização", "JobStore e configuração em TemporaryDirectory. Processos reais testam identidade, encerramento e preservação de tarefas ativas; identidade divergente simula reutilização de PID. O consumo da fila é isolado em parte dos casos para conferir todos os estados sem executar tarefas; o cenário de integração usa Worker e fixture reais. Nenhum job do usuário é alterado."),
    "test_backup_graceful_mode": ("Backup: checkpoint apenas em parada segura", "Planos, origens, destino e JobStore isolados em TemporaryDirectory. Worker e subprocessos reais; wrapper bloqueia cópia de b.txt para provar que os controles aguardam o ponto seguro. Um subprocesso encerra abruptamente sem cleanup. Editor e tela operacional usam Tk real com diálogos simulados e limpeza do estilo; fechamento da janela usa Worker simulado para verificar reagendamento."),
    "test_backup_checkpoint_io": ("Backup: escrita de checkpoints e recuperação", "Cada método cria plano, origens e destino em TemporaryDirectory. Usa SQLite e operações de cópia reais, instrumentação de gravações e falhas pontuais; um subprocesso encerra abruptamente com os._exit, sem cleanup, para comprovar recuperação pelo diário. Não mede desgaste físico do SSD nem depende do acervo do usuário."),
    "test_acervo_inventory": ("Inventario: coleta, publicacao e portabilidade", "Cada caso cria raiz e SQLite em pastas temporarias separadas. A API real executa coleta, staging e publicacao; falhas pontuais sao injetadas em leitura, enumeracao ou transacao. Consultas/exportacoes offline sao instrumentadas para rejeitar stat na origem. Ha subprocessos reais de CLI e um round-trip nao destrutivo com duplicate_finder. Casos POSIX/Windows explicitam SKIP quando exclusivos de plataforma."),
    "test_acervo_inventory_integration": ("Inventario: Worker real e interface offline", "InventoryWorkerTests usa fila JSON temporaria, subprocesso real do script e wrapper que apenas instrumenta leituras/falhas. A pausa e cooperativa, sem suspender transacao SQLite. InventoryUiTests monta Tk real e executa resumo, consulta e exportacao em ThreadPoolExecutor; enfileiramento e dialogos sao simulados quando indicado. Todos os dados ficam fora de acervos de producao."),
    "test_backup_gui": ("Montagem das telas de backup", "Interface simulada: FakeApp/FakeTtk/FakeVar/FakeText e registro de widgets reiniciado em setUp. Não abre Tk nem executa callbacks dos botões."),
    "test_backup_plan_editor": ("Editor de planos JSON", "BackupPlanEditorTests usa variáveis, grade e saída simuladas; cenários com TemporaryDirectory gravam arquivos reais. BackupPlanEditorUiTests monta editor Tk/ttkbootstrap real, preenche entradas e Treeview e invoca os botões; usa origem/destinos temporários e simula diálogos. Captura report_callback_exception para detectar falhas ocultas dos callbacks; limpa janela, singleton de estilo e assinantes no cleanup. SKIP se Tk não inicializar. BackupPlanEditorPopupTests também verifica geometria de Toplevels, donos dos seletores e seis diálogos nativos Windows reais em subprocesso com fechamento automático e timeout. Os testes nativos têm SKIP fora do Windows; o cálculo com coordenadas negativas usa áreas sintéticas."),
    "test_backup_worker_lifecycle": ("Backup: recuperação e ciclo de vida", "BackupRecoveryTests usa plano JSON e arquivos temporários reais; injeta falhas nas funções de cópia/transação. BackupWorkerLifecycleTests usa JobStore/Worker reais e wrappers temporários dos scripts de produção, com barreira gate/release ao copiar ou verificar b.txt. A verificação inclui subprocesso filho real. Os testes actual_screen montam Tk real e simulam diálogos."),
    "test_bag_profile_ui": ("Profiles BagIt na interface", "Todos os casos usam uma janela Tk/ttkbootstrap real, oculta, profiles JSON temporários e eventos reais da combobox. Descoberta de profiles, diálogo de arquivo, mensagens e função de enqueue são simulados; nenhum pacote é gerado. setUp cria first com first_value=first default e second com second_value=B (opções A/B), além da origem e destino da tela."),
    "test_build_bag_lifecycle": ("Geração de pacotes BagIt", "BagFunctionalTests cria source/a.txt=a, source/b.txt=b e destino packages/bag em TemporaryDirectory; executa CLI real ou build_bag diretamente para injetar falhas. valid() confere o validador e os bytes de a/b. BagLifecycleTests acrescenta fila e processo real com barreira waiting/release na leitura de b; consulta tabela bag_files do checkpoint SQLite. O cenário de interface usa Tk real, sem profiles locais."),
    "test_copy_lifecycle": ("Cópia validada", "CopyFunctionalTests cria source/a.txt=a, source/b.txt=b e dois destinos isolados. assert_copies() compara cada arquivo atual da origem com cada destino e confere o SHA-256 de todas as entradas dos manifestos de controle. CopyLifecycleTests usa Worker real e barreira waiting/release na leitura de b, confirmando uma cópia salva por destino no SQLite antes de operar controles. Interface real apenas no teste actual_copy_screen."),
    "test_fixity_lifecycle": ("Fixidez: checkpoint e controles", "FixityFunctionalTests cria a.txt=a, sub/ação com espaços.txt=b, manifesto SHA-256 e relatório dentro da raiz; CLI real com um worker. FixityLifecycleTests substitui o segundo arquivo por b.txt, prepara relatório anterior e usa fila/processo reais, log attempts e barreira waiting/release em b. Consulta tabela hashes no SQLite. finish() espera done e confere contagens de íntegros/corrompidos."),
    "test_hash_manifest": ("Geração de manifestos", "HashManifestTests cria uma raiz temporária e manifesto dentro dela; run_cli executa o script real com timeout e confere retorno. ManifestLifecycleTests usa a.txt=a, b.txt=b, manifesto anterior, JobStore/Worker reais e wrapper que registra attempts e bloqueia b em waiting/release; o cálculo e o checkpoint são os de produção. finish() espera done e compara o manifesto inteiro com os dois hashes esperados."),
    "test_jobstore": ("Persistência e limite de logs", "Cada caso cria JobStore real apontando para JSON em TemporaryDirectory. Threads reais no teste concorrente. Não usa banco de dados externo nem a fila do usuário."),
    "test_preservation_backup_layout": ("Layout e relatórios do backup", "O helper plan() cria duas origens documentos/imagens com sub/arquivo.txt e um plano acervo em TemporaryDirectory. BackupRunner roda diretamente; backup_verify e backup_report rodam em subprocessos nos cenários que os chamam. Outros cenários validam funções ou callbacks isolados com mocks. Não monta Tk real."),
    "test_preservation_backup_scripts": ("Integração entre scripts de preservação", "Pastas temporárias por teste, salvo diff em memória. Helpers criam plano backup_teste, origem src e destino Backup; BackupRunner roda diretamente. Entradas CLI são reproduzidas ajustando/restaurando sys.argv e chamando main no processo do teste; stdout/stderr são capturados. backup_verify pode executar seus scripts filhos. Não testa os painéis nem o enfileiramento desses fluxos."),
    "test_validate_bag_lifecycle": ("Validação de pacotes BagIt", "BagValidationFunctionalTests gera pacote real com a/b, SHA-256 e tagmanifest; relatório padrão fica fora do pacote. snapshot() captura caminhos e bytes dos arquivos. BagValidationLifecycleTests usa relatório previous, JobStore/Worker reais e wrapper com attempts e barreira waiting/release em b; consulta tabela hashes no SQLite. finish(valid=True) espera done/VÁLIDO; valid=False espera error/INVÁLIDO."),
    "test_verify_fixity": ("Fixidez: acesso, rede e caminhos Windows", "Casos de classificação usam funções reais com hash_file, os.stat, os.walk e sleep simulados conforme cada cenário. Testes de relatório e caminho longo usam arquivos temporários reais; main recebe sys.argv controlado e um worker. Somente o teste de caminho longo requer Windows; os cenários de rede não acessam compartilhamento real."),
    "test_worker_control": ("Controle do Worker e processos filhos", "JobStore e Worker reais em TemporaryDirectory; mapa de jobs substituído por TEST → fixture.py, sem scripts de preservação. Fixture grava PID em starts, acrescenta ticks e stdout working até existir finish; fail provoca saída 2; child cria processo filho real. wait_for tem limite padrão de 6 s. O teste panel_buttons e WorkerEnvironmentUiTests montam Tk real; estes últimos verificam o popup Ambiente, campos movidos, traduções, singleton da janela, atualização ao vivo, persistência do intervalo e limpeza ao destruir a aba."),
}


def inventory() -> dict[str, tuple[Path, int]]:
    """Lê AST para evitar importar módulos que possam abrir GUI ou iniciar processos."""
    result = {}
    for path in sorted((ROOT / "tests").glob("test*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for cls in tree.body:
            if not isinstance(cls, ast.ClassDef):
                continue
            for fn in cls.body:
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name.startswith("test_"):
                    result[f"{path.stem}.{cls.name}.{fn.name}"] = (path, fn.lineno)
    return result


def render(catalog: dict, tests: dict) -> dict[Path, str]:
    pages = {}
    index_rows = []
    for module, (title, fixture) in SUITES.items():
        selected = [test_id for test_id in tests if test_id.split(".")[0] == module]
        index_rows.append(f"| [{title}]({module}.md) | `{module}.py` | {len(selected)} |")
        text = [f"# {title}", "", "[Voltar ao catálogo](README.md)", "", f"Total: **{len(selected)} testes**.", "",
                "## Preparação e método comuns", "", fixture, "",
                "As condições específicas abaixo se somam à preparação comum. PASS exige que todas as asserções do método e dos helpers chamados sejam satisfeitas. Exceções e códigos de erro esperados fazem parte do sucesso dos testes negativos.", "",
                "```powershell", f"python -B -m unittest discover -s tests -p {module}.py -v", "```", "", "## Casos documentados", ""]
        for test_id in selected:
            _, cls, method = test_id.split(".")
            text.append(f"- [{cls}.{method}](#{cls.lower()}-{method})")
        for test_id in selected:
            _, cls, method = test_id.split(".")
            entry = catalog[test_id]
            path, line = tests[test_id]
            text.extend(["", f'<a id="{cls.lower()}-{method}"></a>', "", f"## `{cls}.{method}`", "",
                         f"**Identificador:** `{test_id}`.", "",
                         f"**Código:** [{path.name}, linha {line}](../../tests/{path.name}#L{line}).", "",
                         f"**Objetivo:** {entry['purpose']}", "",
                         f"**Condições de entrada:** {entry['preconditions']}", "",
                         f"**Como é feito:** {entry['procedure']}", "",
                         f"**Condições de saída e aprovação:** {entry['postconditions']}", "",
                         "**Executar somente este caso, a partir da raiz do projeto:**", "", "```powershell",
                         f"python -B -m unittest discover -s tests -p {module}.py -k {cls}.{method} -v", "```"])
        pages[OUTPUT / f"{module}.md"] = "\n".join(text) + "\n"
    intro = """# Catálogo dos testes funcionais

Documentação dos **194 testes em 14 arquivos**, revisada em 21/12/2026. Inclui testes funcionais com arquivos e processos reais e os testes unitários e de componentes que sustentam esses fluxos. A contagem é de métodos `test_*`; subtestes e combinações de parâmetros não são contados como métodos adicionais.

Cada caso informa identificador, objetivo, preparação específica, procedimento, condições de saída, referência ao código e comando individual. A preparação comum de cada módulo complementa as condições individuais. A documentação descreve o que as asserções existentes verificam, sem transformar o nome do método em garantia adicional.

## Organização

| Módulo funcional | Arquivo de testes | Casos |
|---|---|---:|
"""
    ending = """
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
"""
    intro = intro.replace("**194 testes em 14 arquivos**", f"**{len(tests)} testes em {len(SUITES)} arquivos**")
    pages[OUTPUT / "README.md"] = intro + "\n".join(index_rows) + "\n" + ending
    return pages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Valida sem gravar arquivos.")
    args = parser.parse_args()
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    tests = inventory()
    missing = sorted(tests.keys() - catalog.keys())
    extra = sorted(catalog.keys() - tests.keys())
    if missing or extra:
        raise SystemExit(f"IDs sem documentação: {missing}\nIDs sem teste: {extra}")
    for test_id, entry in catalog.items():
        for field in ("purpose", "preconditions", "procedure", "postconditions"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise SystemExit(f"Campo {field} ausente/vazio: {test_id}")
    modules = {test_id.split(".")[0] for test_id in tests}
    if modules != SUITES.keys():
        raise SystemExit(f"Módulos do catálogo e do gerador diferem: {modules ^ SUITES.keys()}")
    pages = render(catalog, tests)
    stale = []
    for path, content in pages.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        raise SystemExit("Documentação desatualizada: " + ", ".join(stale))
    print(f"{len(tests)} testes documentados; {len(pages)} arquivos {'validados' if args.check else 'gerados'}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
