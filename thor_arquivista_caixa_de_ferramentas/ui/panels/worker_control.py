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

# ui/panels/worker_control.py
from __future__ import annotations

from pathlib import Path
import json
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import BOTH, X, YES, StringVar, IntVar, END, Toplevel, Text, filedialog, messagebox

from ui.dialog_position import center_window

REFRESH_MS_DEFAULT = 1000  # valor padrão (1 segundo)
ROW_HEIGHT = 12
STATUS_LABELS = {
    "pending": "Pendentes",
    "running": "Em execução",
    "paused": "Pausados",
    "stopped": "Parados",
    "done": "Concluídos",
    "error": "Com erro",
    "canceled": "Cancelados",
}

STATUS_ROW_LABELS = {
    "pending": "Pendente", "running": "Em execução", "paused": "Pausado",
    "stopped": "Parado", "done": "Concluído", "error": "Com erro", "canceled": "Cancelado",
}

CLEANUP_ACTIONS = {
    "Limpar pendentes": "pending", "Limpar em execução": "running",
    "Limpar pausados": "paused", "Limpar parados": "stopped",
    "Limpar concluídos": "done", "Limpar com erro": "error", "Limpar cancelados": "canceled",
}

STATUS_FILTERS = {label: status for status, label in STATUS_LABELS.items()}


def create_panel(app, enqueue_cb):
    """
    Painel de controle do Worker com gestão de fila:
      - Estado do worker (Executando / Pausado / Parado)
      - Iniciar, Parar, Pausar, Retomar, Reiniciar
      - Contagem por status
      - Lista de jobs (filtro por status)
      - Ações de fila: Reenfileirar erros, Reenfileirar todos, Limpar por status, Cancelar selecionado
      - Popup Ambiente com estado, intervalo, caminhos e contagens
      - Ver logs do job selecionado (modal), com auto-refresh
      - Configuração do intervalo de refresh pela própria UI
    """
    page = ttk.Frame(app._main_nb, padding=10)

    refresh_var = IntVar(master=page, value=REFRESH_MS_DEFAULT)
    state_var = StringVar(master=page, value="Parado")
    counts_vars = {status: StringVar(master=page, value="0") for status in STATUS_LABELS}
    environment = {"window": None, "state_label": None}
    app._worker_refresh_var = refresh_var

    def _get_interval_ms():
        try:
            return max(200, min(60000, int(refresh_var.get())))
        except Exception:
            return REFRESH_MS_DEFAULT

    def _run_control(callback):
        callback(app)
        _refresh_view()

    def _open_environment():
        _refresh_view()
        return _show_environment_popup(app, page, refresh_var, state_var, counts_vars, environment)

    # Os controles globais permanecem no topo; o popup contém somente ambiente.
    btn_row = ttk.Frame(page)
    btn_row.pack(fill=X, pady=(0, 8))
    ttk.Button(btn_row, text="Ambiente", bootstyle=PRIMARY,
               command=_open_environment).pack(side=RIGHT, padx=4)
    ttk.Button(btn_row, text="Fechar aba", bootstyle=DANGER,
               command=lambda: _close_tab(app, page)).pack(side=RIGHT, padx=4)
    start_btn = ttk.Button(btn_row, text="Iniciar", bootstyle=SUCCESS, command=lambda: _run_control(_start_worker))
    stop_btn = ttk.Button(btn_row, text="Parar", bootstyle=DANGER, command=lambda: _run_control(_stop_worker))
    pause_btn = ttk.Button(btn_row, text="Pausar", bootstyle=WARNING, command=lambda: _run_control(_pause_worker))
    resume_btn = ttk.Button(btn_row, text="Retomar", bootstyle=INFO, command=lambda: _run_control(lambda app: _resume_worker(app, jobs_tree)))
    restart_btn = ttk.Button(btn_row, text="Reiniciar", bootstyle=PRIMARY, command=lambda: _run_control(_restart_worker))
    for button in (start_btn, stop_btn, pause_btn, resume_btn, restart_btn):
        button.pack(side=LEFT, padx=4)

    # Filtro e ações de fila
    actions = ttk.Frame(page)
    actions.pack(fill=X, pady=(10, 6))
    actions_row1 = ttk.Frame(actions)
    actions_row1.pack(fill=X)
    actions_row2 = ttk.Frame(actions)
    actions_row2.pack(fill=X, pady=(6, 0))

    ttk.Label(actions_row1, text="Filtrar:").pack(side=LEFT, padx=(2, 6))
    filt = StringVar(value="Todos")
    ttk.Combobox(
        actions_row1,
        textvariable=filt,
        state="readonly",
        values=[*STATUS_FILTERS, "Todos"],
        width=16,
    ).pack(side=LEFT)

    ttk.Button(
        actions_row1,
        text="Atualizar",
        bootstyle=SECONDARY,
        command=lambda: _refresh_jobs(app, jobs_tree, filt.get()),
    ).pack(side=LEFT, padx=6)

    ttk.Button(
        actions_row1,
        text="Cancelar selecionado",
        bootstyle=DANGER,
        command=lambda: _do_cancel_selected(app, jobs_tree, filt),
    ).pack(side=LEFT, padx=6)
    ttk.Button(
        actions_row1,
        text="Ver logs",
        bootstyle=INFO,
        command=lambda: _show_logs_modal(app, jobs_tree, refresh_var),
    ).pack(side=LEFT, padx=6)

    ttk.Label(actions_row2, text="Ação em lote:").pack(side=LEFT, padx=(2, 6))
    batch_action = StringVar(value="Limpar pendentes")
    ttk.Combobox(
        actions_row2,
        textvariable=batch_action,
        state="readonly",
        values=[*CLEANUP_ACTIONS, "Reenfileirar erros", "Reenfileirar todos"],
        width=24,
    ).pack(side=LEFT)
    ttk.Button(
        actions_row2,
        text="Executar",
        bootstyle=WARNING,
        command=lambda: _do_batch_action(app, jobs_tree, filt, batch_action.get()),
    ).pack(side=LEFT, padx=6)

    # Tabela de jobs
    cols = ("id", "tipo", "status", "criado", "params")
    jobs_tree = ttk.Treeview(page, columns=cols, show="headings", height=ROW_HEIGHT, bootstyle=INFO)
    for c, t, w in (
        ("id", "ID", 180),
        ("tipo", "Tipo", 150),
        ("status", "Status", 100),
        ("criado", "Criado em", 160),
        ("params", "Parâmetros", 600),
    ):
        jobs_tree.heading(c, text=t)
        jobs_tree.column(c, width=w, anchor="w")
    jobs_tree.pack(fill=BOTH, expand=YES, pady=(8, 0))

    def _update_resume_button(event=None):
        paused = app.worker.is_alive() and app.worker.is_paused() and not app.worker.graceful_backup_pending()
        resume_btn.configure(state=NORMAL if paused or _selected_resumable_job(app, jobs_tree) else DISABLED)

    jobs_tree.bind("<<TreeviewSelect>>", _update_resume_button)

    # Atualização periódica de estado/contagens
    def _refresh_view():
        alive = app.worker.is_alive() if app.worker else False
        paused = app.worker.is_paused() if app.worker else False
        if alive and not paused:
            state_var.set("Em execução")
            state_style = SUCCESS
            start_btn.configure(state=DISABLED)
            stop_btn.configure(state=NORMAL)
            pause_btn.configure(state=NORMAL)
            resume_btn.configure(state=DISABLED)
        elif alive and paused:
            state_var.set("Pausado")
            state_style = WARNING
            start_btn.configure(state=DISABLED)
            stop_btn.configure(state=NORMAL)
            pause_btn.configure(state=DISABLED)
            resume_btn.configure(state=NORMAL)
        else:
            state_var.set("Parado")
            state_style = DANGER
            start_btn.configure(state=NORMAL)
            stop_btn.configure(state=DISABLED)
            pause_btn.configure(state=DISABLED)
            resume_btn.configure(state=DISABLED)

        _refresh_jobs(app, jobs_tree, filt.get())
        _update_resume_button()

        # contagens
        counts = app.worker.counts_by_status()
        for k, var in counts_vars.items():
            var.set(str(counts.get(k, 0)))

        popup = environment["window"]
        if popup is not None and popup.winfo_exists():
            environment["state_label"].configure(bootstyle=state_style)

    timer = {"id": None}

    def _tick():
        if not page.winfo_exists():
            return
        _refresh_view()
        timer["id"] = page.after(_get_interval_ms(), _tick)

    def _cleanup(event):
        if event.widget is not page:
            return
        if timer["id"] is not None:
            page.after_cancel(timer["id"])
        popup = environment["window"]
        if popup is not None and popup.winfo_exists():
            popup.destroy()

    page.bind("<Destroy>", _cleanup, add="+")
    _tick()

    return page


# ---------------- helpers UI ----------------


def _show_environment_popup(app, page, refresh_var, state_var, counts_vars, environment):
    existing = environment["window"]
    if existing is not None and existing.winfo_exists():
        existing.deiconify()
        existing.lift()
        existing.focus_set()
        return existing

    win = Toplevel(page.winfo_toplevel())
    win.withdraw()
    win.title("Ambiente do Worker")
    win.transient(page.winfo_toplevel())
    body = ttk.Frame(win, padding=12)
    body.pack(fill=BOTH, expand=YES)

    state_row = ttk.Frame(body)
    state_row.pack(fill=X, pady=(0, 8))
    ttk.Label(state_row, text="Estado:").pack(side=LEFT, padx=(0, 8))
    state_label = ttk.Label(state_row, textvariable=state_var, bootstyle={"Em execução": SUCCESS, "Pausado": WARNING, "Parado": DANGER}[state_var.get()])
    state_label.pack(side=LEFT)

    refresh_row = ttk.Frame(body)
    refresh_row.pack(fill=X, pady=(0, 8))
    ttk.Label(refresh_row, text="Intervalo de atualização (ms):").pack(side=LEFT, padx=(0, 8))
    ttk.Spinbox(refresh_row, from_=200, to=60000, increment=200, textvariable=refresh_var,
                width=8).pack(side=LEFT, padx=(0, 8))
    ttk.Label(refresh_row, text="(mín. 200 ms, máx. 60000 ms)", bootstyle=SECONDARY).pack(side=LEFT)

    info = ttk.Labelframe(body, text="Ambiente", padding=10)
    info.pack(fill=X, pady=(0, 8))
    _add_info(info, "JobStore", Path(app.jobstore.path).resolve())
    _add_info(info, "Scripts", Path(app.cfg.scripts_dir).resolve())
    _add_info(info, "PREMIS log", Path(app.cfg.premis_log).resolve())

    counts_frame = ttk.Labelframe(body, text="Contagem por status", padding=10)
    counts_frame.pack(fill=X, pady=(0, 8))
    for column, (status, var) in enumerate(counts_vars.items()):
        _add_count_cell(counts_frame, 0, column, STATUS_LABELS[status], var)
    ttk.Button(body, text="Fechar", bootstyle=DANGER, command=win.destroy).pack(side=RIGHT)

    environment.update(window=win, state_label=state_label)
    center_window(win, page)
    win.deiconify()
    return win


def _add_info(parent, label, value):
    row = ttk.Frame(parent)
    row.pack(fill=X, pady=2)
    ttk.Label(row, text=f"{label}:", width=14, anchor="e").pack(side=LEFT, padx=(0, 8))
    ttk.Label(row, text=str(value), anchor="w", wraplength=680).pack(side=LEFT)


def _add_count_row(parent, name, var):
    row = ttk.Frame(parent)
    row.pack(fill=X, pady=2)
    ttk.Label(row, text=f"{name}:", width=12, anchor="e").pack(side=LEFT, padx=(0, 8))
    ttk.Entry(row, textvariable=var, width=8, state="readonly").pack(side=LEFT)


def _add_count_cell(parent, row, col, name, var):
    """Adiciona um contador (label + valor) em uma célula da grid."""
    ttk.Label(parent, text=f"{name}:", width=12, anchor="e").grid(row=row * 2, column=col, padx=4, pady=(0, 2))
    ttk.Entry(parent, textvariable=var, width=6, state="readonly", justify="center").grid(
        row=row * 2 + 1, column=col, padx=4
    )
    parent.grid_columnconfigure(col, weight=1)


def _refresh_jobs(app, tree, status_filter):
    selected = tree.selection()
    tree.delete(*tree.get_children())
    status = None if status_filter in ("Todos", "todos") else STATUS_FILTERS.get(status_filter, status_filter)
    jobs = app.worker.list_jobs(status=status)
    for j in jobs:
        jid = j.get("_id", "")
        jtype = j.get("job_type", "")
        st = j.get("status", "")
        created = j.get("created_at", "")
        params = j.get("params", {})
        tree.insert("", "end", iid=jid, values=(jid, jtype, STATUS_ROW_LABELS.get(st, st), created, _pretty_params(params)))
    remaining = [jid for jid in selected if tree.exists(jid)]
    if remaining:
        tree.selection_set(remaining)


def _pretty_params(params: dict) -> str:
    try:
        # string curta, mas legível
        s = json.dumps(params, ensure_ascii=False)
        if len(s) > 120:
            s = s[:117] + "..."
        return s
    except Exception:
        return str(params)


def _start_worker(app):
    try:
        app.worker.start()
        app._status.configure(text="Worker iniciado; processamento da fila habilitado.")
    except Exception as e:
        app._status.configure(text=f"Falha ao iniciar worker: {e}")


def _stop_worker(app):
    try:
        if app.worker and app.worker.is_alive():
            app.worker.stop()
            app.worker.join(timeout=2.0)
            if app.worker.is_alive():
                app._status.configure(text="Worker encerrando; aguarde antes de iniciar.")
            else:
                app._status.configure(text="Worker parado.")
        else:
            app._status.configure(text="Worker já está parado.")
    except Exception as e:
        app._status.configure(text=f"Falha ao parar worker: {e}")


def _pause_worker(app):
    try:
        if app.worker and app.worker.is_alive() and not app.worker.is_paused():
            app.worker.pause()
            app._status.configure(text="Pausa solicitada; aguardando arquivo atual e checkpoint seguro." if app.worker.graceful_backup_pending() else "Worker pausado.")
        else:
            app._status.configure(text="Worker não está ativo ou já pausado.")
    except Exception as e:
        app._status.configure(text=f"Falha ao pausar worker: {e}")


def _selected_resumable_job(app, tree):
    if tree is None or len(tree.selection()) != 1:
        return None
    jid = tree.selection()[0]
    supported = {"HASH_MANIFEST", "VERIFY_FIXITY", "BUILD_BAG", "VALIDATE_BAG", "REPLICATE", "BACKUP_PLAN", "BACKUP_VERIFY"}
    for job in app.worker.list_jobs():
        if job["_id"] != jid or job["status"] != "paused":
            continue
        if job["job_type"] not in supported:
            return None
        if job["job_type"] not in ("BACKUP_PLAN", "BACKUP_VERIFY") and job.get("params", {}).get("disable_abrupt_recovery"):
            return None
        return job
    return None


def _resume_worker(app, tree=None):
    try:
        if app.worker and app.worker.is_alive() and app.worker.is_paused() and not app.worker.graceful_backup_pending():
            app.worker.resume()
            app._status.configure(text="Worker retomado.")
        elif (job := _selected_resumable_job(app, tree)) is not None:
            app.worker.control_job(job["_id"], "resume")
            app._status.configure(text=f"Retomada solicitada para o job {job['_id']}; processamento a partir do checkpoint.")
        else:
            app._status.configure(text="Somente jobs pausados podem ser retomados. Para jobs parados, use Reiniciar.")
    except Exception as e:
        app._status.configure(text=f"Falha ao retomar worker: {e}")


def _restart_worker(app):
    try:
        app.worker.restart()
        app._status.configure(text="Worker reiniciado.")
    except Exception as e:
        app._status.configure(text=f"Falha ao reiniciar worker: {e}")


def _do_requeue_errors(app, tree, filt_var):
    n = app.worker.requeue_errors()
    app._status.configure(text=f"Reenfileirados {n} job(s) com erro.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_requeue_all(app, tree, filt_var):
    confirm = messagebox.askyesno(
        "Reenfileirar jobs",
        "Jobs concluídos, parados, cancelados, com erro e pausados sem processo ativo "
        "voltarão para pending.\n\n"
        "Deseja reenfileirar todos?",
        parent=app,
    )
    if not confirm:
        app._status.configure(text="Reenfileiramento cancelado.")
        return
    n = app.worker.requeue_all()
    app._status.configure(text=f"Reenfileirados {n} job(s).")
    _refresh_jobs(app, tree, filt_var.get())


def _do_clear_pending(app, tree, filt_var):
    if not _confirm_clear_status(app, "pending", "pendentes"):
        return
    n = app.worker.clear_pending()
    app._status.configure(text=f"Removidos {n} job(s) pendentes.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_clear_running(app, tree, filt_var):
    confirm = messagebox.askyesno(
        "Limpar jobs em execução",
        "Remover jobs com status Em execução apenas limpa os registros da fila; "
        "isso não interrompe processos que já tenham sido iniciados.\n\n"
        "Deseja limpar os jobs em execução?",
        parent=app,
    )
    if not confirm:
        app._status.configure(text="Limpeza de jobs em execução cancelada.")
        return
    n = app.worker.clear_running()
    app._status.configure(text=f"Removidos {n} job(s) em execução.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_clear_paused(app, tree, filt_var):
    if not _confirm_clear_status(app, "paused", "pausados"):
        return
    n = app.worker.clear_paused()
    app._status.configure(text=f"Removidos {n} job(s) pausados. Jobs com processo ativo foram preservados.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_clear_stopped(app, tree, filt_var):
    if not _confirm_clear_status(app, "stopped", "parados"):
        return
    n = app.worker.clear_stopped()
    app._status.configure(text=f"Removidos {n} job(s) parados.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_clear_done(app, tree, filt_var):
    if not _confirm_clear_status(app, "done", "concluídos"):
        return
    n = app.worker.clear_done()
    app._status.configure(text=f"Removidos {n} job(s) concluídos.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_clear_error(app, tree, filt_var):
    if not _confirm_clear_status(app, "error", "com erro"):
        return
    n = app.worker.clear_error()
    app._status.configure(text=f"Removidos {n} job(s) com erro.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_clear_canceled(app, tree, filt_var):
    if not _confirm_clear_status(app, "canceled", "cancelados"):
        return
    n = app.worker.clear_canceled()
    app._status.configure(text=f"Removidos {n} job(s) cancelados.")
    _refresh_jobs(app, tree, filt_var.get())


def _do_batch_action(app, tree, filt_var, action: str):
    actions = {
        "Limpar pendentes": _do_clear_pending,
        "Limpar em execução": _do_clear_running,
        "Limpar pausados": _do_clear_paused,
        "Limpar parados": _do_clear_stopped,
        "Limpar concluídos": _do_clear_done,
        "Limpar executados": _do_clear_done,
        "Limpar com erro": _do_clear_error,
        "Limpar cancelados": _do_clear_canceled,
        "Reenfileirar erros": _do_requeue_errors,
        "Reenfileirar todos": _do_requeue_all,
    }
    handler = actions.get(action)
    if not handler:
        app._status.configure(text="Selecione uma ação em lote válida.")
        return
    handler(app, tree, filt_var)


def _confirm_clear_status(app, status: str, label: str) -> bool:
    counts = app.worker.counts_by_status()
    total = counts.get(status, 0)
    if total == 0:
        return True
    text = f"Esta ação removerá até {total} job(s) {label} e seus logs.\n\n"
    if status == "paused":
        text += "Jobs pausados com processo ativo serão preservados; use Parar antes de limpá-los.\n\n"
    return messagebox.askyesno("Limpar jobs", text + "Deseja continuar?", parent=app)


def _do_cancel_selected(app, tree, filt_var):
    sel = tree.selection()
    if not sel:
        app._status.configure(text="Nenhum job selecionado para cancelar.")
        return
    jid = sel[0]
    ok = app.worker.cancel_job(jid)
    app._status.configure(text=f"Job {jid} {'cancelado' if ok else 'não pôde ser cancelado'}.")
    _refresh_jobs(app, tree, filt_var.get())


def _show_logs_modal(app, tree, refresh_var: IntVar):
    sel = tree.selection()
    if not sel:
        app._status.configure(text="Nenhum job selecionado para visualizar logs.")
        return
    jid = sel[0]

    # janela modal
    win = Toplevel(app)
    win.title(f"Logs do Job {jid}")
    win.geometry("900x500")
    win.transient(app)
    win.grab_set()

    top = ttk.Frame(win, padding=6)
    top.pack(fill=X)
    ttk.Label(top, text=f"Job: {jid}", bootstyle=PRIMARY).pack(side=LEFT)
    rendered_count = {"value": 0}
    ttk.Button(top, text="Atualizar", bootstyle=SECONDARY,
               command=lambda: _populate_logs_text(txt, app, jid, rendered_count=rendered_count)).pack(side=RIGHT, padx=4)
    ttk.Button(top, text="Copiar", bootstyle=INFO,
               command=lambda: _copy_logs_to_clipboard(app, txt)).pack(side=RIGHT, padx=4)
    ttk.Button(top, text="Exportar TXT", bootstyle=SUCCESS,
               command=lambda: _export_logs_to_txt(app, txt, jid, win)).pack(side=RIGHT, padx=4)
    ttk.Button(top, text="Fechar", bootstyle=DANGER,
               command=win.destroy).pack(side=RIGHT, padx=4)

    txt = Text(win, wrap="word")
    txt.pack(fill=BOTH, expand=YES, padx=6, pady=6)

    _populate_logs_text(txt, app, jid, rendered_count=rendered_count)

    def _get_interval_ms_logs() -> int:
        try:
            val = int(refresh_var.get())
        except Exception:
            val = REFRESH_MS_DEFAULT
        if val < 5000:
            val = 5000
        if val > 60000:
            val = 60000
        return val

    # auto-refresh enquanto o job estiver em execução
    def _auto_refresh():
        if not win.winfo_exists():
            return

        status, logs = app.worker.jobstore.get_job_status_and_logs(jid)
        _append_new_logs_text(txt, logs, rendered_count)

        # se ainda estiver running, agenda outro refresh
        if status in ("pending", "running", "paused"):
            win.after(_get_interval_ms_logs(), _auto_refresh)

    # inicia o auto-refresh
    win.after(_get_interval_ms_logs(), _auto_refresh)


def _format_log_entry(entry: dict) -> str:
    return f"[{entry.get('ts','')}] {entry.get('level','INFO')}: {entry.get('msg','')}\n"


def _populate_logs_text(txt: Text, app, job_id: str, rendered_count: dict | None = None):
    txt.configure(state="normal")
    txt.delete("1.0", END)
    logs = app.worker.jobstore.get_logs(job_id)
    # ordena por timestamp
    def _ts(l): return l.get("ts", "")
    logs = sorted(logs, key=_ts)
    for entry in logs:
        txt.insert(END, _format_log_entry(entry))
    if not logs:
        txt.insert(END, "Sem logs para este job.")
    if rendered_count is not None:
        rendered_count["value"] = len(logs)
    txt.see(END)
    txt.configure(state="disabled")


def _append_new_logs_text(txt: Text, logs: list[dict], rendered_count: dict):
    def _ts(l): return l.get("ts", "")
    logs = sorted(logs, key=_ts)
    already_rendered = int(rendered_count.get("value", 0))
    if already_rendered > len(logs):
        txt.configure(state="normal")
        txt.delete("1.0", END)
        for entry in logs:
            txt.insert(END, _format_log_entry(entry))
        rendered_count["value"] = len(logs)
        txt.see(END)
        txt.configure(state="disabled")
        return
    new_logs = logs[already_rendered:]
    if not new_logs:
        return
    txt.configure(state="normal")
    if already_rendered == 0:
        txt.delete("1.0", END)
    for entry in new_logs:
        txt.insert(END, _format_log_entry(entry))
    rendered_count["value"] = len(logs)
    txt.see(END)
    txt.configure(state="disabled")


def _copy_logs_to_clipboard(app, txt: Text):
    content = txt.get("1.0", END)
    app.clipboard_clear()
    app.clipboard_append(content.strip())
    app._status.configure(text="Logs copiados para a área de transferência.")


def _export_logs_to_txt(app, txt: Text, job_id: str, parent):
    default_name = f"logs_job_{job_id}.txt"
    path = filedialog.asksaveasfilename(
        parent=parent,
        title="Exportar logs como TXT",
        defaultextension=".txt",
        initialfile=default_name,
        filetypes=[("Arquivo de texto", "*.txt"), ("Todos os arquivos", "*.*")],
    )
    if not path:
        return
    try:
        content = txt.get("1.0", END).rstrip() + "\n"
        Path(path).write_text(content, encoding="utf-8")
        app._status.configure(text=f"Logs exportados para: {path}")
        messagebox.showinfo("Exportação concluída", f"Logs exportados para:\n{path}", parent=parent)
    except Exception as e:
        app._status.configure(text=f"Falha ao exportar logs: {e}")
        messagebox.showerror("Falha ao exportar", str(e), parent=parent)


def _close_tab(app, page):
    app._main_nb.forget(page)
    page.destroy()
