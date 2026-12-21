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

# ui/panels/verify_fixity.py
from __future__ import annotations
from pathlib import Path
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import StringVar, IntVar, filedialog, messagebox
from tkinter import X
from scripts.verify_fixity import default_report_path

def create_panel(app, enqueue_cb):
    page = ttk.Frame(app._main_nb, padding=10)

    # Topbar com botão de fechar
    topbar = ttk.Frame(page); topbar.pack(fill=X)
    ttk.Button(topbar, text="Fechar aba", bootstyle=DANGER,
               command=lambda: _close_tab(app, page)).pack(side=RIGHT)

    raiz = StringVar(value="")
    manifesto = StringVar(value="")
    report_extras = IntVar(value=1)
    show_progress = IntVar(value=1)
    disable_abrupt_recovery = IntVar(value=0)
    max_list_items = StringVar(value="200")
    report_file = StringVar(value="")
    status_text = StringVar(value="")

    r1 = ttk.Frame(page); r1.pack(fill=X, pady=5)
    ttk.Label(r1, text="Pasta Raiz").pack(side=LEFT, padx=4)
    ttk.Entry(r1, textvariable=raiz).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r1, text="Procurar…", command=lambda: _ask_dir(raiz)).pack(side=LEFT, padx=6)

    r2 = ttk.Frame(page); r2.pack(fill=X, pady=5)
    ttk.Label(r2, text="Manifesto (.txt)").pack(side=LEFT, padx=4)
    ttk.Entry(r2, textvariable=manifesto).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r2, text="Abrir…", command=lambda: _ask_open_manifest(manifesto)).pack(side=LEFT, padx=6)

    r3 = ttk.Frame(page); r3.pack(fill=X, pady=5)
    ttk.Checkbutton(r3, text="Reportar extras", variable=report_extras, bootstyle="round-toggle").pack(side=LEFT, padx=4)
    ttk.Checkbutton(r3, text="Mostrar progresso", variable=show_progress, bootstyle="round-toggle").pack(side=LEFT, padx=10)

    r4 = ttk.Frame(page); r4.pack(fill=X, pady=5)
    ttk.Label(r4, text="Itens por lista no log").pack(side=LEFT, padx=4)
    ttk.Spinbox(r4, from_=0, to=1000000, increment=50, textvariable=max_list_items, width=10).pack(side=LEFT)
    ttk.Label(r4, text="(0 lista tudo)", bootstyle=SECONDARY).pack(side=LEFT, padx=8)

    r5 = ttk.Frame(page); r5.pack(fill=X, pady=5)
    ttk.Label(r5, text="Relatório completo (.txt)").pack(side=LEFT, padx=4)
    ttk.Entry(r5, textvariable=report_file).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r5, text="Salvar como...", command=lambda: _ask_save_report(report_file)).pack(side=LEFT, padx=6)

    ttk.Checkbutton(page, text="Desabilitar proteção contra interrupção abrupta", variable=disable_abrupt_recovery).pack(anchor="w", padx=4, pady=4)
    ttk.Label(page, text="Marcada: não grava checkpoint por arquivo. Pausa no mesmo processo pode ser retomada; após parada ou queda, use Reiniciar.", wraplength=1000).pack(fill=X)

    def _exec():
        try:
            max_items = int(max_list_items.get())
        except ValueError:
            messagebox.showwarning("Limite inválido", "Informe um número inteiro em 'Itens por lista no log'.", parent=page)
            return
        if max_items < 0:
            messagebox.showwarning("Limite inválido", "O limite de itens não pode ser negativo.", parent=page)
            return

        params = {
            "raiz": raiz.get(),
            "manifesto": manifesto.get(),
            "report_extras": bool(report_extras.get()),
            "progress": bool(show_progress.get()),
            "disable_abrupt_recovery": bool(disable_abrupt_recovery.get()),
            "max_list_items": max_items,
            "report_file": report_file.get().strip() or None,
        }
        try:
            jid = _enqueue_verification(app, enqueue_cb, params)
            status_text.set(f"Job enfileirado: {jid}")
        except Exception as exc:
            messagebox.showerror("Verificar Fixidez", str(exc), parent=page)



    ttk.Button(page, text="Executar", bootstyle=PRIMARY, command=_exec).pack(pady=10)
    ttk.Label(page, textvariable=status_text).pack(fill=X, pady=4)
    ttk.Label(page, text="Para gerenciar o job, use a tela Controle do Worker.").pack(fill=X)
    return page


def _enqueue_verification(app, enqueue_cb, params):
    root_text = str(params.get("raiz") or "").strip()
    manifest_text = str(params.get("manifesto") or "").strip()
    if not root_text or not Path(root_text).is_dir():
        raise ValueError("Selecione uma pasta raiz válida.")
    if not manifest_text or not Path(manifest_text).is_file():
        raise ValueError("Selecione um manifesto válido.")
    root, manifest = Path(root_text).resolve(), Path(manifest_text).resolve()
    report_text = str(params.get("report_file") or "").strip()
    report = Path(report_text).resolve() if report_text else default_report_path(manifest)
    if report == manifest or report.is_dir():
        raise ValueError("Selecione um relatório de saída diferente do manifesto.")
    max_items = int(params.get("max_list_items", 200))
    if max_items < 0:
        raise ValueError("O limite de itens não pode ser negativo.")
    for job in app.worker.list_jobs():
        if job["job_type"] == "VERIFY_FIXITY" and job["status"] in ("pending", "running", "paused"):
            existing = job["params"]
            destination = (Path(existing["report_file"]).resolve() if existing.get("report_file")
                           else default_report_path(Path(existing["manifesto"]).resolve()))
            if destination == report:
                raise ValueError("Já existe um job ativo para este relatório. Use a tela Controle do Worker.")
    payload = dict(params, raiz=str(root), manifesto=str(manifest), report_file=str(report),
                   max_list_items=max_items, resume=False)
    jid = enqueue_cb("VERIFY_FIXITY", payload)
    if not jid:
        raise RuntimeError("Não foi possível enfileirar a verificação de fixidez.")
    return jid

def _ask_dir(var):
    p = filedialog.askdirectory(title="Selecionar pasta raiz")
    if p: var.set(p)

def _ask_open_manifest(var):
    p = filedialog.askopenfilename(
        title="Selecionar manifesto BagIt",
        filetypes=[("Manifesto BagIt", "manifest-*.txt"), ("TXT", "*.txt"), ("Todos", "*.*")]
    )
    if p: var.set(p)

def _ask_save_report(var):
    p = filedialog.asksaveasfilename(
        title="Salvar relatório completo como",
        defaultextension=".txt",
        initialfile="verify_fixity_report.txt",
        filetypes=[("Arquivo de texto", "*.txt"), ("Todos", "*.*")]
    )
    if p: var.set(p)

def _close_tab(app, page):
    app._main_nb.forget(page)
    page.destroy()
