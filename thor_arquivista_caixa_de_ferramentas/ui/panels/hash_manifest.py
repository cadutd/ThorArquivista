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

# ui/panels/hash_manifest.py
from __future__ import annotations
from pathlib import Path
import re
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import StringVar, IntVar, filedialog, messagebox
from tkinter import X

ALGOS = ["sha256", "sha512", "md5", "sha1", "blake2b", "blake2s"]
_MANIFEST_RE = re.compile(r"manifest-[A-Za-z0-9_]+\.txt$", re.IGNORECASE)

def create_panel(app, enqueue_cb):
    page = ttk.Frame(app._main_nb, padding=10)

    # Barra superior com botão de fechar
    topbar = ttk.Frame(page); topbar.pack(fill=X)
    ttk.Button(topbar, text="Fechar aba", bootstyle=DANGER,
               command=lambda: _close_tab(app, page)).pack(side=RIGHT)

    # Variáveis de controle
    raiz = StringVar(value="")
    saida = StringVar(value="")
    algo = StringVar(value="sha256")
    show_progress = IntVar(value=1)
    ignore_hidden = IntVar(value=0)
    disable_abrupt_recovery = IntVar(value=0)
    status_text = StringVar(value="")

    # Pasta raiz
    r1 = ttk.Frame(page); r1.pack(fill=X, pady=5)
    ttk.Label(r1, text="Pasta Raiz").pack(side=LEFT, padx=4)
    ttk.Entry(r1, textvariable=raiz).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r1, text="Procurar…", command=lambda: _ask_dir(raiz, saida, algo)).pack(side=LEFT, padx=6)

    # Arquivo de saída
    r2 = ttk.Frame(page); r2.pack(fill=X, pady=5)
    ttk.Label(r2, text="Arquivo de saída").pack(side=LEFT, padx=4)
    ttk.Entry(r2, textvariable=saida).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r2, text="Salvar como…", command=lambda: _ask_save(saida, raiz, algo)).pack(side=LEFT, padx=6)

    # Algoritmo
    r_alg = ttk.Frame(page); r_alg.pack(fill=X, pady=5)
    ttk.Label(r_alg, text="Algoritmo").pack(side=LEFT, padx=4)
    cb_algo = ttk.Combobox(r_alg, textvariable=algo, values=ALGOS, state="readonly", width=14)
    cb_algo.pack(side=LEFT)

    # Atualiza sugestão ao trocar algoritmo
    cb_algo.bind("<<ComboboxSelected>>", lambda e: _suggest_output_filename(raiz, saida, algo))

    # Opções
    r3 = ttk.Frame(page); r3.pack(fill=X, pady=5)
    ttk.Checkbutton(r3, text="Mostrar progresso", variable=show_progress,
                    bootstyle="round-toggle").pack(side=LEFT, padx=4)
    ttk.Checkbutton(r3, text="Ignorar arquivos ocultos", variable=ignore_hidden,
                    bootstyle="round-toggle").pack(side=LEFT, padx=10)

    ttk.Checkbutton(page, text="Desabilitar proteção contra interrupção abrupta", variable=disable_abrupt_recovery).pack(anchor="w", padx=4, pady=4)
    ttk.Label(page, text="Marcada: não grava checkpoint por arquivo. Pausa no mesmo processo pode ser retomada; após parada ou queda, use Reiniciar.", wraplength=1000).pack(fill=X)

    # Botão Executar
    def _exec():
        params = {
            "raiz": raiz.get(),
            "saida": saida.get(),
            "algo": algo.get().strip() or "sha256",
            "progress": bool(show_progress.get()),
            "ignore_hidden": bool(ignore_hidden.get()),
            "disable_abrupt_recovery": bool(disable_abrupt_recovery.get()),
        }
        try:
            jid = _enqueue_manifest(app, enqueue_cb, params)
            status_text.set(f"Job enfileirado: {jid}")
        except Exception as exc:
            messagebox.showerror("Gerar Manifesto", str(exc), parent=page)

    ttk.Button(page, text="Executar", bootstyle=PRIMARY, command=_exec).pack(pady=10)
    ttk.Label(page, textvariable=status_text).pack(fill=X, pady=4)
    ttk.Label(page, text="Para gerenciar o job, use a tela Controle do Worker.").pack(fill=X)
    return page

# --------- helpers ---------
def _enqueue_manifest(app, enqueue_cb, params):
    root_text = params.get("raiz", "").strip()
    output_text = params.get("saida", "").strip()
    if not root_text or not Path(root_text).is_dir():
        raise ValueError("Selecione uma pasta raiz válida.")
    if not output_text or Path(output_text).is_dir():
        raise ValueError("Informe um arquivo de saída válido.")
    if params.get("algo") not in ALGOS:
        raise ValueError("Selecione um algoritmo válido.")
    output = Path(output_text).resolve()
    for job in app.worker.list_jobs():
        if (job["job_type"] == "HASH_MANIFEST" and job["status"] in ("pending", "running", "paused")
                and Path(job["params"]["saida"]).resolve() == output):
            raise ValueError("Já existe um job ativo para esta saída. Use a tela Controle do Worker.")
    payload = dict(params, raiz=str(Path(root_text).resolve()), saida=str(output), resume=False)
    jid = enqueue_cb("HASH_MANIFEST", payload)
    if not jid:
        raise RuntimeError("Não foi possível enfileirar a geração do manifesto.")
    return jid


def _suggest_output_filename(raiz_var: StringVar, saida_var: StringVar, algo_var: StringVar):
    raiz_path = Path(raiz_var.get().strip()) if raiz_var.get().strip() else None
    saida_txt = saida_var.get().strip()
    algo = (algo_var.get() or "sha256").strip().lower()
    new_name = f"manifest-{algo}.txt"

    # regra 1 — se saída estiver vazia → sugere baseada na raiz
    if not saida_txt:
        suggested = raiz_path / new_name if raiz_path else Path(new_name)
        saida_var.set(str(suggested))
        return

    saida_path = Path(saida_txt)
    if _MANIFEST_RE.match(saida_path.name):
        # substitui o nome mantendo o diretório existente
        dirn = saida_path.parent if saida_path.parent != Path("") else (raiz_path or Path.cwd())
        saida_var.set(str(dirn / new_name))
    # caso contrário, respeita o que o usuário já digitou

def _ask_dir(raiz_var: StringVar, saida_var: StringVar, algo_var: StringVar):
    p = filedialog.askdirectory(title="Selecionar pasta raiz")
    if p:
        raiz_var.set(str(Path(p)))
        if not (saida_var.get() or "").strip():
            _suggest_output_filename(raiz_var, saida_var, algo_var)

def _ask_save(saida_var: StringVar, raiz_var: StringVar, algo_var: StringVar):
    algo = (algo_var.get() or "sha256").strip().lower()
    initialfile = f"manifest-{algo}.txt"
    initialdir = raiz_var.get().strip() or str(Path.home())
    p = filedialog.asksaveasfilename(
        title="Salvar manifesto como",
        defaultextension=".txt",
        initialfile=initialfile,
        initialdir=initialdir,
        filetypes=[("Manifesto BagIt", "manifest-*.txt"), ("TXT", "*.txt"), ("Todos", "*.*")]
    )
    if p:
        saida_var.set(str(Path(p)))

def _close_tab(app, page):
    app._main_nb.forget(page)
    page.destroy()
