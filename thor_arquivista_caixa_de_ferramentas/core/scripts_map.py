# Thor Arquivista – Caixa de Ferramentas de Preservação Digital
# Copyright (C) 2025  Carlos Eduardo Carvalho Amand
#
# Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo
# sob os termos da Licença Pública Geral Affero GNU (GNU AGPL), conforme publicada
# pela Free Software Foundation, na versão 3 da Licença, ou (a seu critério)
# qualquer versão posterior.
#
# Este programa é distribuído na esperança de que seja útil,
# mas SEM QUALQUER GARANTIA; sem mesmo a garantia implícita de
# COMERCIALIZAÇÃO ou ADEQUAÇÃO A UM PROPÓSITO PARTICULAR.
# Veja a Licença Pública Geral Affero GNU para mais detalhes.
#
# Você deve ter recebido uma cópia da GNU AGPL junto com este programa.
# Caso contrário, veja <https://www.gnu.org/licenses/>.

# core/scripts_map.py
from __future__ import annotations
from pathlib import Path
from typing import Callable, Dict, Any, Tuple
from core.config import AppConfig

# O builder recebe (params, cfg) e retorna a lista de argumentos CLI
ArgsBuilder = Callable[[Dict[str, Any], AppConfig], list[str]]

# Tipo do mapa: job_type -> (script_name, args_builder)
ScriptsMap = Dict[str, Tuple[str, ArgsBuilder]]

def build_bag_destination(p: Dict[str, Any]) -> Path:
    destination = p.get("dst") or p.get("destino")
    if not destination:
        raise ValueError("Informe o destino do pacote BagIt.")
    name = p.get("bag_name")
    if name:
        if name in (".", "..") or any(char in str(name) for char in '<>:"/\\|?*'):
            raise ValueError("Nome do pacote BagIt inválido.")
        destination = Path(destination) / name
    return Path(destination).resolve()


def _args_build_bag(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    """
    Constrói argv para scripts/build_bag.py a partir do payload do painel.

    Payload esperado (novo padrão):
      - src (obrigatório), dst (obrigatório)
      - algo, mode, pattern
      - include_hidden, follow_symlinks, tagmanifest, disable_abrupt_recovery (bool)
      - organization, source_organization, contact_name, contact_email, external_description
      - profile (nome lógico OU caminho)
      - profile_param (lista de 'K=V')

    Compatibilidade retro:
      - fonte -> src
      - destino -> dst
      - org -> organization
    """
    # Back-compat com chaves antigas
    src = p.get("src") or p.get("fonte")
    dst = p.get("dst") or p.get("destino")
    if not src or not dst:
        raise ValueError("BUILD_BAG: campos obrigatórios 'src'/'dst' ausentes (ou 'fonte'/'destino').")

    args: list[str] = [
        str(src),
        str(build_bag_destination(p)),
        "--algo", str(p.get("algo", "sha256")),
        "--mode", str(p.get("mode", "copy")),
        "--pattern", str(p.get("pattern", "*")),
    ]

    if p.get("include_hidden"):
        args.append("--include-hidden")
    if p.get("follow_symlinks"):
        args.append("--follow-symlinks")
    if p.get("tagmanifest"):
        args.append("--tagmanifest")

    # Metadados padrão
    organization = p.get("organization") or p.get("org")  # retrocompatibilidade
    if organization:
        args += ["--organization", str(organization)]
    if p.get("source_organization"):
        args += ["--source-organization", str(p["source_organization"])]
    if p.get("contact_name"):
        args += ["--contact-name", str(p["contact_name"])]
    if p.get("contact_email"):
        args += ["--contact-email", str(p["contact_email"])]
    if p.get("external_description"):
        args += ["--description", str(p["external_description"])]

    # Profile + múltiplos --profile-param
    if p.get("profile"):
        args += ["--profile", str(p["profile"])]
    for kv in (p.get("profile_param") or []):
        if isinstance(kv, str) and kv:
            args += ["--profile-param", kv]

    if p.get("disable_abrupt_recovery"):
        args.append("--disable-abrupt-recovery")
    args.append("--resume" if p.get("resume") else "--restart")

    return args

def _args_duplicate_finder(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    modo = p.get("modo")
    if modo not in {
        "inventario", "duplicatas", "modelo_decisoes",
        "script_tratamento", "dashboard_duplicatas", "dashboard_decisoes"
    }:
        raise ValueError(f"DUPLICATE_FINDER: 'modo' inválido: {modo!r}")

    if modo == "inventario":
        # requer: raiz, inventario
        if not p.get("raiz") or not p.get("inventario"):
            raise ValueError("DUPLICATE_FINDER[inventario]: campos obrigatórios 'raiz' e 'inventario'.")
        args = [
            "--raiz", p["raiz"],
            "--inventario", p["inventario"],
        ]
        if p.get("mostrar_progresso"):
            args.append("--mostrar-progresso")
        return args

    if modo == "duplicatas":
        # requer: inventario, duplicatas
        if not p.get("inventario") or not p.get("duplicatas"):
            raise ValueError("DUPLICATE_FINDER[duplicatas]: campos obrigatórios 'inventario' e 'duplicatas'.")
        return [
            "--inventario", p["inventario"],
            "--duplicatas", p["duplicatas"],
        ]

    if modo == "modelo_decisoes":
        # requer: duplicatas, decisoes
        if not p.get("duplicatas") or not p.get("decisoes"):
            raise ValueError("DUPLICATE_FINDER[modelo_decisoes]: campos obrigatórios 'duplicatas' e 'decisoes'.")
        return [
            "--from-duplicatas", p["duplicatas"],
            "--decisoes", p["decisoes"],
        ]

    if modo == "script_tratamento":
        # requer: decisoes, gerar_script_remocao; opcionais: sistema, acao, prefixo_quarentena, script_log_nome
        if not p.get("decisoes") or not p.get("gerar_script_remocao"):
            raise ValueError("DUPLICATE_FINDER[script_tratamento]: 'decisoes' e 'gerar_script_remocao' são obrigatórios.")
        args = [
            "--decisoes", p["decisoes"],
            "--gerar-script-remocao", p["gerar_script_remocao"],
            "--sistema", p.get("sistema", "linux"),
            "--acao", p.get("acao", "quarentena"),
            "--prefixo-quarentena", p.get("prefixo_quarentena", "quarentena"),
        ]
        if p.get("script_log_nome"):
            args += ["--script-log-nome", p["script_log_nome"]]
        return args

    if modo == "dashboard_duplicatas":
        # requer: inventario, duplicatas, dashboard_duplicatas_csv; opcional: dashboard_duplicatas_xlsx
        if not p.get("inventario") or not p.get("duplicatas") or not p.get("dashboard_duplicatas_csv"):
            raise ValueError("DUPLICATE_FINDER[dashboard_duplicatas]: 'inventario', 'duplicatas' e 'dashboard_duplicatas_csv' são obrigatórios.")
        args = [
            "--inventario", p["inventario"],
            "--duplicatas", p["duplicatas"],
            "--dashboard-duplicatas-csv", p["dashboard_duplicatas_csv"],
        ]
        if p.get("dashboard_duplicatas_xlsx"):
            args += ["--dashboard-duplicatas-xlsx", p["dashboard_duplicatas_xlsx"]]
        return args

    if modo == "dashboard_decisoes":
        # requer: inventario, decisoes, dashboard_decisoes_csv; opcional: dashboard_decisoes_xlsx
        if not p.get("inventario") or not p.get("decisoes") or not p.get("dashboard_decisoes_csv"):
            raise ValueError("DUPLICATE_FINDER[dashboard_decisoes]: 'inventario', 'decisoes' e 'dashboard_decisoes_csv' são obrigatórios.")
        args = [
            "--inventario", p["inventario"],
            "--decisoes", p["decisoes"],
            "--dashboard-decisoes-csv", p["dashboard_decisoes_csv"],
        ]
        if p.get("dashboard_decisoes_xlsx"):
            args += ["--dashboard-decisoes-xlsx", p["dashboard_decisoes_xlsx"]]
        return args

    # fallback defensivo
    raise ValueError(f"DUPLICATE_FINDER: modo não tratado: {modo!r}")


def _args_premis_converter(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    """
    Constrói argv para scripts/premis_converter.py.

    Payload aceito (chaves PT/EN):
      - entrada | in      -> caminho de entrada (.xml | .csv | .json)
      - saida   | out     -> caminho de saída (.xml | .csv | .json) (opcional)
      - validar | validate (bool) -> adiciona --validate
      - schema            -> caminho do XSD (opcional)
      - exemplo | example (bool) -> se True, gera exemplos (--example) e ignora os demais

    Regras:
      - Se exemplo/example=True: retorna apenas ["--example"] (e opcionalmente --schema, se houver).
      - Caso contrário, 'entrada'/'in' é obrigatório.
    """
    # Normaliza chaves
    entrada = p.get("entrada") or p.get("in") or p.get("--in")
    saida   = p.get("saida")   or p.get("out") or p.get("--out")
    validar = p.get("validar") if "validar" in p else p.get("validate") or p.get("--validate")
    schema  = p.get("schema")  or p.get("--schema")
    exemplo = p.get("exemplo") if "exemplo" in p else p.get("example") or p.get("--example")

    args: list[str] = []

    if exemplo:
        args.append("--example")
        if schema:
            args += ["--schema", str(schema)]
        return args

    if not entrada:
        raise ValueError("PREMIS_CONVERTER: campo obrigatório 'entrada'/'in' ausente.")

    args += ["--in", str(entrada)]
    if saida:
        args += ["--out", str(saida)]
    if validar:
        args.append("--validate")
    if schema:
        args += ["--schema", str(schema)]

    return args


def _args_validate_bag(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    bag = p.get("bag") or p.get("bagit") or p.get("raiz")
    if not bag:
        raise ValueError("VALIDATE_BAG: campo obrigatório 'bag' ausente.")
    args = [str(bag)]
    if p.get("algo"):
        args += ["--algo", str(p["algo"])]
    if p.get("progress", True):
        args.append("--progress")
    args.append("--resume" if p.get("resume") else "--restart")
    if p.get("report_file"):
        args += ["--report-file", str(p["report_file"])]
    if p.get("disable_abrupt_recovery"):
        args.append("--disable-abrupt-recovery")
    return args


def _args_replicate(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    if not p.get("fonte") or not p.get("destinos"):
        raise ValueError("REPLICATE: informe fonte e ao menos um destino.")
    args = ["--fonte", str(p["fonte"])]
    for destination in p["destinos"]:
        args += ["--destino", str(destination)]
    args.append("--resume" if p.get("resume") else "--restart")
    if p.get("quiet"):
        args.append("--quiet")
    if p.get("verificar_hash"):
        args.append("--verificar-hash")
    if p.get("disable_abrupt_recovery"):
        args.append("--disable-abrupt-recovery")
    return args


def _args_verify_fixity(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    args = [
        "--raiz", p["raiz"],
        "--manifesto", p["manifesto"],
    ]
    if p.get("report_extras"):
        args.append("--report-extras")
    if p.get("progress"):
        args.append("--progress")
    if p.get("max_list_items") is not None:
        args += ["--max-list-items", str(p["max_list_items"])]
    if p.get("report_file"):
        args += ["--report-file", str(p["report_file"])]
    args.append("--resume" if p.get("resume") else "--restart")
    if p.get("workers") is not None:
        args += ["--workers", str(p["workers"])]
    if p.get("disable_abrupt_recovery"):
        args.append("--disable-abrupt-recovery")
    return args


def _args_incremental_backup_fixity(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    relatorio = p.get("relatorio_fixidez") or p.get("report") or p.get("relatorio")
    origem = p.get("origem") or p.get("source")
    destino = p.get("destino") or p.get("destination")
    if not relatorio or not origem or not destino:
        raise ValueError("INCREMENTAL_BACKUP_FIXITY: relatorio_fixidez, origem e destino são obrigatórios.")
    args = [
        "--relatorio-fixidez", str(relatorio),
        "--origem", str(origem),
        "--destino", str(destino),
    ]
    if p.get("saida_relatorio"):
        args += ["--saida-relatorio", str(p["saida_relatorio"])]
    if p.get("dry_run"):
        args.append("--dry-run")
    if p.get("progress", True):
        args.append("--progress")
    return args

def _args_backup_plan(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    config = p.get("config") or p.get("plano")
    if not config:
        raise ValueError("BACKUP_PLAN: campo obrigatório 'config' ausente.")
    args = [
        "--config", str(config),
        "--premis-log", str(p.get("premis_log") or cfg.premis_log),
        "--agent", str(p.get("agent") or cfg.premis_agent or "Thor Arquivista"),
    ]
    args.append("--resume" if p.get("resume") else "--restart")
    if p.get("progress", True):
        args.append("--progress")
    return args


def _args_backup_verify(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    destino = p.get("destino") or p.get("destination")
    if not destino:
        raise ValueError("BACKUP_VERIFY: campo obrigatório 'destino' ausente.")
    args = [
        "--destino", str(destino),
        "--premis-log", str(p.get("premis_log") or cfg.premis_log),
        "--agent", str(p.get("agent") or cfg.premis_agent or "Thor Arquivista"),
    ]
    if p.get("algo"):
        args += ["--algo", str(p["algo"])]
    if p.get("progress", True):
        args.append("--progress")
    args.append("--resume" if p.get("resume") else "--restart")
    return args


def _args_backup_report(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    destino = p.get("destino") or p.get("destination")
    if not destino:
        raise ValueError("BACKUP_REPORT: campo obrigatório 'destino' ausente.")
    args = ["--destino", str(destino)]
    if p.get("backup"):
        args += ["--backup", str(p["backup"])]
    if p.get("saida"):
        args += ["--saida", str(p["saida"])]
    return args

def _args_acervo_inventory(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    from scripts.inventory.storage import identifier
    action = p.get("acao", "executar")
    if action not in ("executar", "retomar") or not p.get("banco"):
        raise ValueError("ACERVO_INVENTORY: acao e banco invalidos.")
    operation = identifier(p["id_operacao"]) if p.get("id_operacao") else None
    if not operation:
        raise ValueError("ACERVO_INVENTORY: id_operacao deve ser persistido antes da execucao.")
    args = [action, "--banco", str(p["banco"]), "--id-operacao", operation]
    if action == "executar":
        selected = p.get("ids_raizes") or []
        if bool(selected) == bool(p.get("todas_raizes")):
            raise ValueError("Selecione ids_raizes ou todas_raizes.")
        if not isinstance(selected, list):
            raise ValueError("ids_raizes deve ser lista.")
        for root_id in selected:
            args += ["--id-raiz", identifier(root_id)]
        if p.get("todas_raizes"):
            args.append("--todas-raizes")
        mode = p.get("modo", "incremental")
        if mode not in ("completo", "incremental", "verificacao"):
            raise ValueError("Modo de inventario invalido.")
        block = int(p.get("bloco_mib", cfg.inventory_block_mib))
        batch = int(p.get("lote", cfg.inventory_batch))
        retries = int(p.get("tentativas", cfg.inventory_retries))
        limit = float(p.get("limite_mib_s", cfg.inventory_read_limit_mib_s))
        if not 1 <= block <= 64 or not 1 <= batch <= 10000 or not 0 <= retries <= 10 or not 0 <= limit < float("inf"):
            raise ValueError("Parametros de leitura invalidos.")
        args += ["--modo", mode, "--bloco-mib", str(block), "--lote", str(batch),
                 "--tentativas", str(retries), "--limite-mib-s", str(limit)]
    if p.get("disable_abrupt_recovery"):
        args.append("--disable-abrupt-recovery")
    if p.get("mostrar_progresso", True):
        args.append("--mostrar-progresso")
    return args


def _args_compare_manifests(p: Dict[str, Any], cfg: AppConfig) -> list[str]:
    if any(type(p.get(flag, False)) is not bool for flag in ("list_duplicates_a", "list_duplicates_b")):
        raise ValueError("As opções de listagem devem ser booleanas.")
    if not p.get("manifesto_a") or not p.get("manifesto_b"):
        raise ValueError("Informe os manifestos A e B.")
    args = ["--manifesto-a", str(p["manifesto_a"]), "--manifesto-b", str(p["manifesto_b"])]
    if p.get("report_file"):
        args += ["--relatorio", str(p["report_file"])]
    if p.get("list_duplicates_a", False):
        args.append("--listar-duplicatas-a")
    if p.get("list_duplicates_b", False):
        args.append("--listar-duplicatas-b")
    return args


def get_scripts_map() -> ScriptsMap:
    """
    Retorna o mapeamento de jobs para scripts e seus builders de argumentos.
    Ajuste/estenda aqui conforme novas funcionalidades forem sendo adicionadas.
    """
    return {
        "ACERVO_INVENTORY": ("inventory_acervos.py", _args_acervo_inventory),
        "HASH_MANIFEST": (
            "hash_files.py",
            lambda p, cfg: [
                "--raiz", p["raiz"],
                "--saida", p["saida"],
                "--algo", p.get("algo", "sha256"),
                *(["--progress"] if p.get("progress") else []),
                *(["--ignore-hidden"] if p.get("ignore_hidden") else []),
                *(["--resume"] if p.get("resume") else ["--restart"]),
                *(["--workers", str(p["workers"])] if p.get("workers") is not None else []),
                *(["--disable-abrupt-recovery"] if p.get("disable_abrupt_recovery") else []),
            ]
        ),
        "COMPARE_MANIFESTS": ("compare_manifests.py", _args_compare_manifests),
        "VERIFY_FIXITY": (
            "verify_fixity.py",
            _args_verify_fixity,
        ),                
        "BUILD_BAG": (
            "build_bag.py",
            _args_build_bag,
        ),
        "VALIDATE_BAG": (
            "validate_bag.py",
            _args_validate_bag,
        ),
        "BUILD_SIP": (
            "build_sip.py",
            lambda p, cfg: [
                "--fonte", p["fonte"],
                "--saida", p["saida"],
                "--sip-id", p["sip_id"],
            ] + (["--zip"] if p.get("zip_out") else []),
        ),
        "FORMAT_IDENTIFY": (
            "format_identify.py",
            lambda p, cfg: ["--raiz", p["raiz"], "--saida", p["saida"]],
        ),
        "REPLICATE": (
            "replicate_storage.py",
            _args_replicate,
        ),
        "DELETE_DUPLICATES": (
            "delete_duplicates_by_manifest.py",
            lambda p, cfg: [
                "--origem", p["origem"],
                "--duplicatas", p["duplicatas"],
                *(["--manifesto", p["manifesto"]] if p.get("manifesto") else []),
                *(["--relatorio", p["relatorio"]] if p.get("relatorio") else []),
                *(["--progress"] if p.get("progress") else []),
            ],
        ),
        "PREMIS_EVENT": (
            "premis_log.py",
            # usa cfg para default de agente
            lambda p, cfg: [
                "--arquivo-log", p["arquivo_log"],
                "--tipo", p["tipo"],
                "--obj-id", p["obj_id"],
                "--detalhe", p.get("detalhe", ""),
                "--resultado", p.get("resultado", "success"),
                "--agente", p.get("agente", cfg.premis_agent or "Gerenciador"),
            ],
        ),
        "DUPLICATE_FINDER": (
            "duplicate_finder.py",
            _args_duplicate_finder,
        ),
        "PREMIS_CONVERTER": (
            "premis_converter.py",
            _args_premis_converter,
        ),
        "BACKUP_PLAN": (
            "backup_plan.py",
            _args_backup_plan,
        ),
        "INCREMENTAL_BACKUP_FIXITY": (
            "incremental_backup_from_fixity.py",
            _args_incremental_backup_fixity,
        ),
        "BACKUP_VERIFY": (
            "backup_verify.py",
            _args_backup_verify,
        ),
        "BACKUP_REPORT": (
            "backup_report.py",
            _args_backup_report,
        ),
    }
