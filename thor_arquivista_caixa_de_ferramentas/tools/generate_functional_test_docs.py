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

Documentação dos **194 testes em 14 arquivos**, revisada em 20/12/2026. Inclui testes funcionais com arquivos e processos reais e os testes unitários e de componentes que sustentam esses fluxos. A contagem é de métodos `test_*`; subtestes e combinações de parâmetros não são contados como métodos adicionais.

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

Na validação da tela do Worker em 20/12/2026, a suíte executou 210 testes em 94,979 s: 209 passaram, zero falhas, zero erros e um SKIP (symlink indisponível). Testes Tk e caminho longo Windows passaram naquela execução. Uma edição desta documentação não constitui nova execução; consulte a data e o resultado do HTML para evidência atual.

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
