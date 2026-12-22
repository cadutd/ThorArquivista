"""Comparação por hash, com contagens fixas e listagens opcionais."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import ttkbootstrap as ttk

from scripts.compare_manifests import default_report_path, validate_paths
from ui.dialog_position import center_window, centered_dialog


def _enqueue_comparison(app, enqueue_cb, params):
    if any(type(params.get(flag, False)) is not bool for flag in ("list_duplicates_a", "list_duplicates_b")):
        raise ValueError("As opções de listagem devem ser booleanas.")
    if not str(params.get("manifesto_a") or "").strip() or not str(params.get("manifesto_b") or "").strip():
        raise ValueError("Informe os manifestos A e B.")
    a, b, report = validate_paths(params["manifesto_a"], params["manifesto_b"], params.get("report_file"))
    for job in app.worker.list_jobs():
        if (job["job_type"] == "COMPARE_MANIFESTS" and job["status"] in ("pending", "running", "paused")
                and Path(job["params"]["report_file"]).resolve() == report):
            raise ValueError("Já existe um job ativo para este relatório. Use o Controle do Worker.")
    payload = dict(params, manifesto_a=str(a), manifesto_b=str(b), report_file=str(report))
    jid = enqueue_cb("COMPARE_MANIFESTS", payload)
    if not jid:
        raise RuntimeError("Não foi possível enfileirar a comparação.")
    return jid, report


def create_panel(app, enqueue_cb):
    page = ttk.Frame(app._main_nb, padding=10)
    top = ttk.Frame(page)
    top.pack(fill="x")
    def close():
        app._main_nb.forget(page)
        page.destroy()
    ttk.Button(top, text="Fechar aba", bootstyle="danger", command=close).pack(side="right")
    a, b, report = (tk.StringVar(master=page) for _ in range(3))
    list_a, list_b = (tk.BooleanVar(master=page, value=False) for _ in range(2))
    status = tk.StringVar(master=page)
    def choose(var, save=False):
        if save:
            selected = centered_dialog(filedialog.asksaveasfilename, parent=page, title="Salvar relatório",
                defaultextension=".txt", filetypes=[("Texto", "*.txt")])
        else:
            selected = centered_dialog(filedialog.askopenfilename, parent=page, title="Selecionar manifesto",
                filetypes=[("Manifestos", "*.txt *.sha256 *.sha512 *.md5 *.json"), ("Todos", "*.*")])
        if selected:
            var.set(selected)
    for title, var, save in (("Manifesto A", a, False), ("Manifesto B", b, False), ("Relatório (.txt)", report, True)):
        row = ttk.Frame(page)
        row.pack(fill="x", pady=5)
        ttk.Label(row, text=title, width=20).pack(side="left")
        ttk.Entry(row, textvariable=var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Salvar como..." if save else "Abrir...",
            command=lambda var=var, save=save: choose(var, save)).pack(side="left", padx=6)
    ttk.Label(page, text="Comparação pelo hash do conteúdo: nomes ou pastas diferentes não tornam um conteúdo ausente.\nOs dois manifestos devem usar o mesmo algoritmo; os arquivos originais não são acessados.", wraplength=1000).pack(anchor="w", pady=8)
    ttk.Checkbutton(page, text="Gerar listagem de duplicatas do manifesto A", variable=list_a).pack(anchor="w", pady=4)
    ttk.Checkbutton(page, text="Gerar listagem de duplicatas do manifesto B", variable=list_b).pack(anchor="w", pady=4)
    ttk.Label(page, text="As contagens são sempre geradas. Um grupo de 3 caminhos com o mesmo hash tem 2 duplicatas adicionais.\nA listagem de arquivos de B ausentes em A é sempre incluída.", wraplength=1000).pack(anchor="w", pady=8)
    def execute():
        try:
            jid, destination = _enqueue_comparison(app, enqueue_cb, {"manifesto_a": a.get().strip(),
                "manifesto_b": b.get().strip(), "report_file": report.get().strip() or None,
                "list_duplicates_a": bool(list_a.get()), "list_duplicates_b": bool(list_b.get())})
            report.set(str(destination))
            status.set(f"Job enfileirado: {jid}. Relatório: {destination}")
        except Exception as exc:
            centered_dialog(messagebox.showerror, "Comparar manifestos", str(exc), parent=page)
    def view():
        try:
            destination = Path(report.get()) if report.get() else default_report_path(b.get())
            text = destination.read_text(encoding="utf-8")
            popup = tk.Toplevel(page)
            popup.withdraw()
            popup.title("Comparação de manifestos")
            popup.geometry("1000x650")
            popup.transient(page.winfo_toplevel())
            ttk.Button(popup, text="Fechar", bootstyle="danger", command=popup.destroy).pack(anchor="e", padx=8, pady=8)
            output = ScrolledText(popup, wrap="none")
            output.pack(fill="both", expand=True, padx=8, pady=8)
            output.insert("1.0", text)
            output.configure(state="disabled")
            center_window(popup, page)
            popup.deiconify()
        except Exception as exc:
            centered_dialog(messagebox.showerror, "Relatório", f"Relatório ainda não disponível: {exc}", parent=page)
    buttons = ttk.Frame(page)
    buttons.pack(fill="x", pady=10)
    ttk.Button(buttons, text="Executar", bootstyle="primary", command=execute).pack(side="left", padx=4)
    ttk.Button(buttons, text="Ver relatório", bootstyle="info", command=view).pack(side="left", padx=4)
    ttk.Label(page, textvariable=status, wraplength=1000).pack(fill="x", pady=6)
    ttk.Label(page, text="Acompanhe a execução no Controle do Worker. O relatório completo é salvo em TXT.").pack(anchor="w")
    return page
