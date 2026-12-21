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

from __future__ import annotations

from pathlib import Path
from tkinter import StringVar, IntVar, filedialog, messagebox
from tkinter import X

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from scripts.validate_bag import default_report_path, _is_inside


ALGOS = ["todos", "sha256", "sha512", "md5", "sha1", "blake2b", "blake2s"]


def create_panel(app, enqueue_cb):
    page = ttk.Frame(app._main_nb, padding=10)

    topbar = ttk.Frame(page)
    topbar.pack(fill=X)
    ttk.Button(
        topbar,
        text="Fechar aba",
        bootstyle=DANGER,
        command=lambda: _close_tab(app, page),
    ).pack(side=RIGHT)

    bag = StringVar(value="")
    algo = StringVar(value="todos")
    show_progress = IntVar(value=1)
    disable_abrupt_recovery = IntVar(value=0)
    report_file = StringVar(value="")
    status_text = StringVar(value="")

    r1 = ttk.Frame(page)
    r1.pack(fill=X, pady=5)
    ttk.Label(r1, text="Pasta do BagIt").pack(side=LEFT, padx=4)
    ttk.Entry(r1, textvariable=bag).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r1, text="Procurar...", command=lambda: _ask_dir(bag)).pack(side=LEFT, padx=6)

    report_row = ttk.Frame(page)
    report_row.pack(fill=X, pady=5)
    ttk.Label(report_row, text="Relatório completo (.txt)").pack(side=LEFT, padx=4)
    ttk.Entry(report_row, textvariable=report_file).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(report_row, text="Salvar como...", command=lambda: _ask_report(report_file)).pack(side=LEFT, padx=6)

    r2 = ttk.Frame(page)
    r2.pack(fill=X, pady=5)
    ttk.Label(r2, text="Algoritmo").pack(side=LEFT, padx=4)
    ttk.Combobox(r2, textvariable=algo, values=ALGOS, state="readonly", width=14).pack(side=LEFT)
    ttk.Checkbutton(
        r2,
        text="Mostrar progresso",
        variable=show_progress,
        bootstyle="round-toggle",
    ).pack(side=LEFT, padx=10)

    ttk.Checkbutton(page, text="Desabilitar proteção contra interrupção abrupta", variable=disable_abrupt_recovery).pack(anchor="w", padx=4, pady=4)
    ttk.Label(page, text="Marcada: não grava checkpoint por arquivo. Pausa no mesmo processo pode ser retomada; após parada ou queda, use Reiniciar.", wraplength=1000).pack(fill=X)

    info = ttk.Labelframe(page, text="Validações executadas", padding=10)
    info.pack(fill=X, pady=(10, 8))
    for text in (
        "Estrutura básica: bagit.txt, bag-info.txt e data/",
        "Manifestos de payload: manifest-*.txt",
        "Fixidez dos arquivos em data/",
        "Arquivos extras em data/ ausentes nos manifestos",
        "Tagmanifests: tagmanifest-*.txt, quando existirem",
    ):
        ttk.Label(info, text=f"- {text}").pack(anchor="w", pady=1)

    def _exec():
        bag_path = bag.get().strip()
        if not bag_path:
            messagebox.showwarning("Campo obrigatório", "Informe a pasta raiz do pacote BagIt.", parent=page)
            return
        if not Path(bag_path).is_dir():
            messagebox.showerror("Pasta BagIt", f"A pasta informada não existe:\n{bag_path}", parent=page)
            return

        selected_algo = algo.get().strip()
        payload = {
            "bag": bag_path,
            "algo": None if selected_algo == "todos" else selected_algo,
            "progress": bool(show_progress.get()),
            "disable_abrupt_recovery": bool(disable_abrupt_recovery.get()),
            "report_file": report_file.get().strip() or None,
        }
        try:
            jid = _enqueue_validation(app, enqueue_cb, payload)
            status_text.set(f"Job enfileirado: {jid}")
        except Exception as exc:
            messagebox.showerror("Validar Pacote BagIt", str(exc), parent=page)

    ttk.Button(page, text="Executar", bootstyle=PRIMARY, command=_exec).pack(pady=10)
    ttk.Label(page, textvariable=status_text).pack(fill=X, pady=4)
    ttk.Label(page, text="Para gerenciar o job, use a tela Controle do Worker.").pack(fill=X)
    return page


def _enqueue_validation(app, enqueue_cb, params):
    bag_text = str(params.get("bag") or "").strip()
    if not bag_text or not Path(bag_text).is_dir():
        raise ValueError("Selecione uma pasta BagIt válida.")
    bag = Path(bag_text).resolve()
    algorithm = params.get("algo")
    if algorithm is not None and algorithm not in ALGOS[1:]:
        raise ValueError("Selecione um algoritmo válido.")
    report_text = str(params.get("report_file") or "").strip()
    destination = Path(report_text).resolve() if report_text else default_report_path(bag)
    if _is_inside(bag, destination) or destination.is_dir():
        raise ValueError("Selecione um arquivo de relatório fora do pacote BagIt.")
    for job in app.worker.list_jobs():
        if job["job_type"] == "VALIDATE_BAG" and job["status"] in ("pending", "running", "paused"):
            other = job["params"]
            other_bag = Path(other.get("bag") or other.get("bagit") or other.get("raiz")).resolve()
            other_report = Path(other["report_file"]).resolve() if other.get("report_file") else default_report_path(other_bag)
            if other_report == destination:
                raise ValueError("Já existe um job ativo para este relatório. Use o Controle do Worker.")
    payload = dict(params, bag=str(bag), report_file=str(destination), resume=False)
    jid = enqueue_cb("VALIDATE_BAG", payload)
    if not jid:
        raise RuntimeError("Não foi possível enfileirar a validação BagIt.")
    return jid


def _ask_report(var):
    path = filedialog.asksaveasfilename(title="Salvar relatório fora do pacote BagIt",
        defaultextension=".txt", filetypes=[("Relatório TXT", "*.txt"), ("Todos", "*.*")])
    if path:
        var.set(path)


def _ask_dir(var):
    p = filedialog.askdirectory(title="Selecionar pasta raiz do pacote BagIt")
    if p:
        var.set(p)


def _close_tab(app, page):
    app._main_nb.forget(page)
    page.destroy()
