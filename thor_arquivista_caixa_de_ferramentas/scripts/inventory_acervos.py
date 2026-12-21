# Thor Arquivista - Copyright (C) 2025-2026 Carlos Eduardo Carvalho Amand
# SPDX-License-Identifier: AGPL-3.0-or-later
"""CLI do Inventario de Acervos Digitais. Consulta e exportacao sao offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.inventory.engine import discard_operation, run_inventory
from scripts.inventory.exports import export_csv, portable_copy
from scripts.inventory.query import errors, executions, files_page, summary
from scripts.inventory.storage import add_root, connect, create_inventory, remap_root, roots


class InventoryParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"[ERROR] {message}\n")


def parser():
    cli = InventoryParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for action in ("criar", "adicionar-raiz", "remapear-raiz", "listar-raizes", "executar", "retomar", "descartar",
                   "resumo", "consultar", "historico", "erros", "exportar", "copiar"):
        item = sub.add_parser(action)
        item.add_argument("--banco", required=True, type=Path)
        if action == "criar":
            item.add_argument("--nome", required=True)
            item.add_argument("--descricao", default="")
        if action == "adicionar-raiz":
            item.add_argument("--storage", required=True)
            item.add_argument("--raiz", required=True, type=Path)
            item.add_argument("--rotulo", default="")
            item.add_argument("--excluir", action="append", default=[])
            item.add_argument("--excluir-extensao", action="append", default=[])
            item.add_argument("--ignorar-ocultos", action="store_true")
            case = item.add_mutually_exclusive_group()
            case.add_argument("--sensivel-caixa", action="store_const", dest="case", const=True, default=None)
            case.add_argument("--insensivel-caixa", action="store_const", dest="case", const=False)
        if action == "remapear-raiz":
            item.add_argument("--id-raiz", required=True)
            item.add_argument("--raiz", type=Path, required=True)
            item.add_argument("--confirmar-identidade", action="store_true")
        if action == "executar":
            selection = item.add_mutually_exclusive_group(required=True)
            selection.add_argument("--id-raiz", action="append", dest="ids_raizes")
            selection.add_argument("--todas-raizes", action="store_true")
            item.add_argument("--modo", choices=("completo", "incremental", "verificacao"), default="incremental")
            item.add_argument("--bloco-mib", type=int, default=1)
            item.add_argument("--lote", type=int, default=500)
            item.add_argument("--tentativas", type=int, default=1)
            item.add_argument("--limite-mib-s", type=float, default=0)
        if action in ("executar", "retomar", "descartar"):
            item.add_argument("--id-operacao", required=action != "executar")
        if action in ("executar", "retomar"):
            item.add_argument("--id-job", "--job-id", dest="id_job")
            item.add_argument("--mostrar-progresso", action="store_true")
            item.add_argument("--disable-abrupt-recovery", action="store_true", help="Progresso apenas em memoria; apos interrupcao, crie nova operacao.")
        if action == "descartar":
            item.add_argument("--confirmar", action="store_true")
        if action in ("consultar", "exportar"):
            for flag in ("id-raiz", "prefixo", "nome", "extensao", "status", "sha256"):
                item.add_argument("--" + flag)
            item.add_argument("--tamanho-min", type=int)
            item.add_argument("--tamanho-max", type=int)
        if action == "consultar":
            item.add_argument("--limite", type=int, default=200)
            item.add_argument("--cursor", type=json.loads)
            item.add_argument("--ordem", choices=("id", "nome", "tamanho", "caminho"), default="id")
        if action in ("exportar", "copiar"):
            item.add_argument("--saida", required=True, type=Path)
            item.add_argument("--sobrescrever", action="store_true")
        if action == "exportar":
            item.add_argument("--formato", choices=("csv", "csv-legado", "erros"), default="csv")
            item.add_argument("--aceitar-parcial", action="store_true")
            item.add_argument("--id-execucao")
            item.add_argument("--categoria")
        if action == "erros":
            item.add_argument("--id-execucao")
            item.add_argument("--categoria")
            item.add_argument("--prefixo")
            item.add_argument("--cursor-id", type=int, default=0)
            item.add_argument("--limite", type=int, default=200)
    return cli


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args(argv)
    try:
        if args.action == "criar":
            result = create_inventory(args.banco, args.nome, args.descricao)
        elif args.action == "adicionar-raiz":
            policy = {"ignore_hidden": args.ignorar_ocultos, "exclude": args.excluir, "exclude_extensions": args.excluir_extensao}
            if args.case is not None:
                policy["case_sensitive"] = args.case
            result = add_root(args.banco, args.storage, args.raiz, args.rotulo, policy)
        elif args.action == "remapear-raiz":
            remap_root(args.banco, args.id_raiz, args.raiz, confirmed=args.confirmar_identidade)
            result = {"status": "remapeada; proxima coleta sera completa"}
        elif args.action == "listar-raizes":
            with connect(args.banco) as db:
                result = roots(db)
        elif args.action in ("executar", "retomar"):
            options = {} if args.action == "retomar" else dict(root_ids=args.ids_raizes, all_roots=args.todas_raizes, mode=args.modo,
                block_mib=args.bloco_mib, batch=args.lote, retries=args.tentativas, limit_mib_s=args.limite_mib_s)
            def progress(data):
                print("[INFO] " + json.dumps(data, ensure_ascii=False), flush=True)
            result = run_inventory(args.banco, operation_id=args.id_operacao, resume=args.action == "retomar", job_id=args.id_job,
                                   progress=progress if args.mostrar_progresso else None, disable_abrupt_recovery=args.disable_abrupt_recovery, **options)
        elif args.action == "descartar":
            discard_operation(args.banco, args.id_operacao, confirmed=args.confirmar)
            result = {"status": "staging descartado; publicacao preservada"}
        elif args.action == "resumo":
            result = summary(args.banco, integrity=True)
        elif args.action == "consultar":
            filters = {key: getattr(args, key) for key in ("id_raiz", "prefixo", "nome", "extensao", "status", "sha256", "tamanho_min", "tamanho_max") if getattr(args, key) is not None}
            result = files_page(args.banco, filters, after=args.cursor, order=args.ordem, limit=args.limite)
        elif args.action == "historico":
            result = executions(args.banco)
        elif args.action == "erros":
            result = errors(args.banco, execution_id=args.id_execucao, category=args.categoria, prefix=args.prefixo, after=args.cursor_id, limit=args.limite)
        elif args.action == "copiar":
            result = portable_copy(args.banco, args.saida, overwrite=args.sobrescrever)
        else:
            filters = {key: getattr(args, key) for key in ("id_raiz", "prefixo", "nome", "extensao", "status", "sha256", "tamanho_min", "tamanho_max") if getattr(args, key) is not None}
            if args.formato == "erros":
                filters = {key: getattr(args, key) for key in ("id_execucao", "categoria", "prefixo") if getattr(args, key) is not None}
            result = export_csv(args.banco, args.saida, format=args.formato, filters=filters, overwrite=args.sobrescrever, allow_partial=args.aceitar_parcial)
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
        return result.get("exit_code", 0) if isinstance(result, dict) else 0
    except KeyboardInterrupt:
        print("[WARN] Operacao interrompida; publicacao anterior mantida.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
