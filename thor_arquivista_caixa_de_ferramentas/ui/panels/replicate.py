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

# ui/panels/replicate.py
from __future__ import annotations
from pathlib import Path
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import BooleanVar, StringVar, Text, filedialog, messagebox, END
from tkinter import X
from scripts.copy_checkpoint import validate_paths, overlaps

def create_panel(app, enqueue_cb):
    page = ttk.Frame(app._main_nb, padding=10)

    topbar = ttk.Frame(page); topbar.pack(fill=X)
    ttk.Button(topbar, text="Fechar", bootstyle=DANGER, command=lambda: _close_tab(app, page)).pack(side=RIGHT)

    fonte = StringVar(value="")
    disable_abrupt_recovery = BooleanVar(value=False)
    status_text = StringVar(value="")
    destinos_text = None

    r1 = ttk.Frame(page); r1.pack(fill=X, pady=5)
    ttk.Label(r1, text="Fonte (pasta)").pack(side=LEFT, padx=4)
    ttk.Entry(r1, textvariable=fonte).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r1, text="Procurar…", command=lambda: _ask_dir(fonte)).pack(side=LEFT, padx=6)

    r2 = ttk.Frame(page); r2.pack(fill=X, pady=5)
    ttk.Label(r2, text="Destinos (um por linha)").pack(side=LEFT, padx=4)

    destinos_text = Text(r2, height=6)
    destinos_text.pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r2, text="Adicionar…", command=lambda: _add_dest(destinos_text)).pack(side=LEFT, padx=6)

    ttk.Checkbutton(page, text="Desabilitar proteção contra interrupção abrupta", variable=disable_abrupt_recovery).pack(anchor="w", pady=4)
    ttk.Label(page, text="Marcada: não grava checkpoint por arquivo. Pausa no mesmo processo pode ser retomada; após parada ou queda, use Reiniciar.", wraplength=1000).pack(fill=X)

    def _exec():
        destinos = [ln.strip() for ln in destinos_text.get("1.0", END).splitlines() if ln.strip()]
        try:
            jid = _enqueue_copy(app, enqueue_cb, {"fonte": fonte.get(), "destinos": destinos, "disable_abrupt_recovery": bool(disable_abrupt_recovery.get())})
            status_text.set(f"Job enfileirado: {jid}")
        except Exception as exc:
            messagebox.showerror("Copiar", str(exc), parent=page)

    ttk.Button(page, text="Executar", bootstyle=PRIMARY, command=_exec).pack(pady=10)
    ttk.Label(page, textvariable=status_text).pack(fill=X)
    ttk.Label(page, text="Cada destino será conferido por SHA-256.").pack(fill=X, pady=4)
    ttk.Label(page, text="Para gerenciar o job, use a tela Controle do Worker.").pack(fill=X)
    return page


def _enqueue_copy(app, enqueue_cb, params):
    source_text = str(params.get("fonte") or "").strip()
    destinations = [str(path).strip() for path in params.get("destinos", []) if str(path).strip()]
    if not source_text or not destinations:
        raise ValueError("Informe a pasta fonte e ao menos um destino.")
    source, destinations = validate_paths(source_text, destinations)
    for job in app.worker.list_jobs():
        if job["job_type"] != "REPLICATE" or job["status"] not in ("pending", "running", "paused"):
            continue
        previous_source = Path(job["params"]["fonte"]).resolve()
        previous_destinations = [Path(path).resolve() for path in job["params"].get("destinos", [])]
        if (any(overlaps(new, old) for new in destinations for old in previous_destinations)
                or any(overlaps(new, previous_source) for new in destinations)
                or any(overlaps(source, old) for old in previous_destinations)):
            raise ValueError("Há um job ativo usando estes caminhos. Use o Controle do Worker.")
    jid = enqueue_cb("REPLICATE", dict(params, fonte=str(source),
        destinos=[str(path) for path in destinations], resume=False))
    if not jid:
        raise RuntimeError("Não foi possível enfileirar a cópia.")
    return jid

def _ask_dir(var):
    p = filedialog.askdirectory(title="Selecionar pasta")
    if p: var.set(p)

def _add_dest(txt: Text):
    p = filedialog.askdirectory(title="Selecionar destino")
    if p:
        current = txt.get("1.0", END).strip()
        txt.insert(END, ("\n" if current else "") + p)

def _close_tab(app, page):
    app._main_nb.forget(page)
    page.destroy()
