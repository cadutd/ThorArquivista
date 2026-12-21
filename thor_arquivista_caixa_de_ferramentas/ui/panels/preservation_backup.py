# Thor Arquivista – Caixa de Ferramentas de Preservação Digital
from __future__ import annotations

import json
from pathlib import Path
from tkinter import END, IntVar, StringVar, Text, filedialog, messagebox
from tkinter import BOTH, LEFT, RIGHT, X, Y

import ttkbootstrap as ttk
from ttkbootstrap.constants import DANGER, INFO, PRIMARY, SECONDARY, SUCCESS, WARNING

from scripts.backup_common import normalize_sources, validate_source_paths
from scripts.backup_runtime import freeze_plan, fingerprint, job_destination, graceful_only


def create_panel(app, enqueue_cb):
    page = ttk.Frame(app._main_nb, padding=10)

    topbar = ttk.Frame(page)
    topbar.pack(fill=X)
    ttk.Button(topbar, text="Fechar aba", bootstyle=DANGER, command=lambda: _close_tab(app, page)).pack(side=RIGHT)

    plan_path = StringVar(value="")
    dest_path = StringVar(value="")
    backup_name = StringVar(value="")
    disable_abrupt_recovery = IntVar(value=0)
    status = StringVar(value="Selecione um plano JSON.")

    r1 = ttk.Frame(page)
    r1.pack(fill=X, pady=5)
    ttk.Label(r1, text="Plano JSON").pack(side=LEFT, padx=4)
    ttk.Entry(r1, textvariable=plan_path).pack(side=LEFT, fill=X, expand=True)
    ttk.Button(r1, text="Abrir...", command=lambda: _ask_plan(plan_path, dest_path, backup_name, status, disable_abrupt_recovery=disable_abrupt_recovery)).pack(side=LEFT, padx=6)

    r2 = ttk.Frame(page)
    r2.pack(fill=X, pady=5)
    ttk.Label(r2, text="Destino do backup").pack(side=LEFT, padx=4)
    ttk.Entry(r2, textvariable=dest_path, state="readonly").pack(side=LEFT, fill=X, expand=True)

    r3 = ttk.Frame(page)
    r3.pack(fill=X, pady=5)
    ttk.Label(r3, text="Backup").pack(side=LEFT, padx=4)
    ttk.Entry(r3, textvariable=backup_name, width=30, state="readonly").pack(side=LEFT)
    ttk.Label(r3, textvariable=status, bootstyle=SECONDARY).pack(side=LEFT, padx=12)

    ttk.Label(page, text="Arquivos: <destino>/<origem>/ | Manifestos: thor-backup/manifests/<origem>/manifest-<algoritmo>.txt").pack(fill=X, pady=4)

    ttk.Checkbutton(page, text="Desabilitar proteção contra interrupção abrupta", variable=disable_abrupt_recovery).pack(anchor="w", pady=4)
    ttk.Label(page, text="Esta escolha prevalece sobre o plano apenas neste job, sem alterar o JSON. Quando marcada, pausa/parada aguardam o arquivo atual; não há recuperação garantida após queda de energia.", wraplength=1050).pack(fill=X)

    actions = ttk.Frame(page)
    actions.pack(fill=X, pady=8)
    ttk.Button(actions, text="Validar plano", bootstyle=INFO, command=lambda: _validate(plan_path, dest_path, backup_name, status, output, disable_abrupt_recovery=bool(disable_abrupt_recovery.get()))).pack(side=LEFT, padx=4)
    ttk.Button(actions, text="Executar", bootstyle=PRIMARY, command=lambda: _enqueue_plan(enqueue_cb, plan_path, page, app, disable_abrupt_recovery=bool(disable_abrupt_recovery.get()))).pack(side=LEFT, padx=4)
    ttk.Button(actions, text="Verificar integridade", bootstyle=INFO, command=lambda: _enqueue_verify(enqueue_cb, dest_path, page, app)).pack(side=LEFT, padx=4)
    ttk.Button(actions, text="Histórico", bootstyle=SECONDARY, command=lambda: _show_history(dest_path, backup_name, output)).pack(side=LEFT, padx=4)
    ttk.Label(page, text="Para pausar, parar, retomar ou reiniciar jobs, use o Controle do Worker.").pack(fill=X)

    body = ttk.Frame(page)
    body.pack(fill=BOTH, expand=True, pady=(8, 0))
    output = Text(body, height=18, wrap="none")
    output.pack(side=LEFT, fill=BOTH, expand=True)
    scroll = ttk.Scrollbar(body, orient="vertical", command=output.yview)
    scroll.pack(side=RIGHT, fill=Y)
    output.configure(yscrollcommand=scroll.set)

    return page


def _load_plan(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise ValueError(f"Plano não encontrado: {p}")
    with p.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("O plano JSON deve conter um objeto.")
    return data


def _plan_dest(data: dict) -> str:
    return str(data.get("destination") or data.get("destino") or "")


def _plan_name(data: dict, plan_path: str) -> str:
    return str(data.get("name") or data.get("nome") or Path(plan_path).stem)


def _plan_sources(data: dict) -> list:
    return data.get("sources") or data.get("pastas") or data.get("folders") or []


def _ask_plan(plan_path, dest_path, backup_name, status, disable_abrupt_recovery=None):
    p = filedialog.askopenfilename(title="Selecionar plano de backup", filetypes=[("JSON", "*.json"), ("Todos", "*.*")])
    if not p:
        return
    plan_path.set(p)
    try:
        data = _load_plan(p)
        if disable_abrupt_recovery is not None:
            disable_abrupt_recovery.set(int(graceful_only(data)))
        dest_path.set(_plan_dest(data))
        backup_name.set(_plan_name(data, p))
        status.set("Plano carregado.")
    except Exception as e:
        status.set(f"Plano inválido: {e}")


def _ask_dir(var):
    p = filedialog.askdirectory(title="Selecionar destino do backup")
    if p:
        var.set(p)


def _validate(plan_path, dest_path, backup_name, status, output, *, disable_abrupt_recovery=None):
    output.delete("1.0", END)
    try:
        data = _execution_plan(_load_plan(plan_path.get()), disable_abrupt_recovery)
        sources = _plan_sources(data)
        dest = _plan_dest(data)
        if not dest:
            raise ValueError("Campo 'destination'/'destino' ausente.")
        if not isinstance(sources, list) or not sources:
            raise ValueError("Lista 'sources'/'pastas' ausente.")
        normalized = normalize_sources(data)
        validate_source_paths(Path(dest).resolve(), normalized)
        missing = []
        for item in sources:
            p = item if isinstance(item, str) else item.get("path") or item.get("raiz") or item.get("source")
            if not p or not Path(p).exists():
                missing.append(str(p))
        dest_path.set(dest)
        backup_name.set(_plan_name(data, plan_path.get()))
        output.insert(END, json.dumps(data, ensure_ascii=False, indent=2))
        output.insert(END, "\n\nOrganização no destino:\n")
        opts = data.get("options") or data.get("opcoes") or {}
        algo = opts.get("algo") or opts.get("algorithm") or "sha256"
        for source in normalized:
            output.insert(END, f"  {source['name']}/\n  thor-backup/manifests/{source['name']}/manifest-{algo}.txt\n")
        if missing:
            status.set(f"Plano válido com {len(missing)} origem(ns) não encontrada(s).")
            output.insert(END, "\n\nOrigens não encontradas:\n" + "\n".join(missing))
        else:
            status.set("Plano válido.")
    except Exception as e:
        status.set(f"Plano inválido: {e}")
        output.insert(END, str(e))


def _check_destination_available(app, dest):
    if app is None:
        return
    for job in app.worker.list_jobs():
        if job["job_type"] not in ("BACKUP_PLAN", "BACKUP_VERIFY") or job["status"] not in ("pending", "running", "paused"):
            continue
        other = job_destination(job["job_type"], job["params"])
        if dest == other or dest in other.parents or other in dest.parents:
            raise ValueError("Já existe um job ativo neste repositório. Use o Controle do Worker.")


def _execution_plan(plan, disable_abrupt_recovery):
    if disable_abrupt_recovery is None:
        return plan
    if not isinstance(disable_abrupt_recovery, bool):
        raise ValueError("disable_abrupt_recovery deve ser booleano.")
    options = dict(plan.get("options") or plan.get("opcoes") or {})
    options["disable_abrupt_recovery"] = disable_abrupt_recovery
    return dict(plan, options=options)


def _enqueue_backup(app, enqueue_cb, path, *, disable_abrupt_recovery=None):
    snapshot = _execution_plan(freeze_plan(Path(path)), disable_abrupt_recovery)
    for source in snapshot["sources"]:
        if not Path(source["path"]).is_dir():
            raise ValueError(f"Origem inválida: {source['path']}")
    _check_destination_available(app, Path(snapshot["destination"]))
    jid = enqueue_cb("BACKUP_PLAN", {"config": str(Path(path).resolve()), "plan_snapshot": snapshot,
        "plan_fingerprint": fingerprint(snapshot), "resume": False, "progress": True})
    if not jid:
        raise RuntimeError("Não foi possível enfileirar o backup.")
    return jid


def _enqueue_plan(enqueue_cb, plan_path, page, app=None, *, disable_abrupt_recovery=None):
    try:
        jid = _enqueue_backup(app, enqueue_cb, plan_path.get().strip(), disable_abrupt_recovery=disable_abrupt_recovery)
        messagebox.showinfo("Backup preservacional", f"Job enviado para a fila: {jid}", parent=page)
    except Exception as exc:
        messagebox.showerror("Backup preservacional", str(exc), parent=page)


def _enqueue_verify(enqueue_cb, dest_path, page, app=None):
    try:
        if not dest_path.get().strip() or not Path(dest_path.get().strip()).is_dir():
            raise ValueError("Informe um destino de backup válido.")
        dest = Path(dest_path.get().strip()).resolve()
        _check_destination_available(app, dest)
        enqueue_cb("BACKUP_VERIFY", {"destino": str(dest), "resume": False, "progress": True})
        messagebox.showinfo("Verificação", "Job de verificação enviado para a fila.", parent=page)
    except Exception as exc:
        messagebox.showerror("Verificação", str(exc), parent=page)


def _show_history(dest_path, backup_name, output):
    output.delete("1.0", END)
    if not dest_path.get().strip():
        output.insert(END, "Informe o destino do backup.")
        return
    tb = Path(dest_path.get().strip()) / "thor-backup"
    if not tb.exists():
        output.insert(END, f"Estrutura não encontrada: {tb}")
        return
    checkpoint = tb / "checkpoints" / f"{backup_name.get().strip()}.state.json"
    sections = [
        ("Checkpoint", [checkpoint] if checkpoint.exists() else sorted((tb / "checkpoints").glob("*.state.json"))),
        ("Relatórios", sorted(p for p in (tb / "relatorios").rglob("*") if p.is_file())),
        ("Manifestos atuais", sorted((tb / "manifests").glob("*/manifest-*.txt"))),
        ("Manifestos históricos", sorted((tb / "historico").glob("*/*/manifest-*.txt"))),
    ]
    for title, paths in sections:
        output.insert(END, f"{title}\n")
        if not paths:
            output.insert(END, "  Nenhum item.\n")
        for p in paths[-50:]:
            output.insert(END, f"  {p}\n")
        output.insert(END, "\n")


def _close_tab(app, page):
    app._main_nb.forget(page)
    page.destroy()
