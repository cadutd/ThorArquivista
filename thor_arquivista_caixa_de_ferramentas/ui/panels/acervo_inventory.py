# Thor Arquivista - Copyright (C) 2025-2026 Carlos Eduardo Carvalho Amand
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Inventario, consulta offline paginada e exportacao em segundo plano."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import ttkbootstrap as ttk

from scripts.inventory.engine import discard_operation
from scripts.inventory.exports import export_csv, portable_copy
from scripts.inventory.query import errors, executions, file_detail, files_page, summary
from scripts.inventory.storage import add_root, create_inventory, identifier, remap_root
from scripts.inventory.paths import outside_roots
from ui.dialog_position import center_window, centered_dialog


def create_panel(app, enqueue_cb, close_cb=None):
    return InventoryPanel(app, enqueue_cb, close_cb).page


class InventoryPanel:
    def __init__(self, app, enqueue, close_cb=None):
        self.app, self.enqueue, self.close_cb = app, enqueue, close_cb
        self.page = ttk.Frame(app._main_nb, padding=10)
        self.page._inventory_controller = self
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="inventario-consulta")
        self.results, self.cancels = queue.Queue(), []
        self.closed, self.generation = False, 0
        self.popups = []
        self.current_summary, self.cursor, self.previous_cursors = None, None, []
        self.bank = tk.StringVar(master=self.page)
        self.status = tk.StringVar(master=self.page, value="Crie ou abra um inventario SQLite. Abertura e consulta nao acessam o storage.")
        self.disable_abrupt_recovery = tk.BooleanVar(master=self.page, value=False)
        self.mode = tk.StringVar(master=self.page, value="incremental")
        self.limit = tk.StringVar(master=self.page, value=str(getattr(app.cfg, "inventory_read_limit_mib_s", 0)))
        self.block = tk.StringVar(master=self.page, value=str(getattr(app.cfg, "inventory_block_mib", 1)))
        self.batch = tk.StringVar(master=self.page, value=str(getattr(app.cfg, "inventory_batch", 500)))
        self.retries = tk.StringVar(master=self.page, value=str(getattr(app.cfg, "inventory_retries", 1)))
        top = ttk.Frame(self.page)
        top.pack(fill="x")
        ttk.Button(top, text="Fechar aba", bootstyle="danger", command=self.close).pack(side="right")
        ttk.Label(top, text="Inventario de Acervos Digitais", bootstyle="primary").pack(side="left")
        bank_row = ttk.Frame(self.page)
        bank_row.pack(fill="x", pady=6)
        ttk.Label(bank_row, text="Banco SQLite").pack(side="left")
        ttk.Entry(bank_row, textvariable=self.bank).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(bank_row, text="Abrir inventario", command=self.open_bank).pack(side="left", padx=3)
        ttk.Button(bank_row, text="Criar inventario", command=self.create_bank).pack(side="left", padx=3)
        notebook = ttk.Notebook(self.page)
        notebook.pack(fill="both", expand=True)
        collect, query_tab, history_tab = (ttk.Frame(notebook, padding=8) for _ in range(3))
        for tab, title in ((collect, "Inventario"), (query_tab, "Consultar inventario"), (history_tab, "Historico e exportacao")):
            notebook.add(tab, text=title)
        controls = ttk.Frame(collect)
        controls.pack(fill="x")
        for title, fn in (("Adicionar raiz", self.add_root), ("Remapear raiz", self.remap), ("Atualizar resumo", self.refresh),
                          ("Controle do Worker", self.worker_panel)):
            ttk.Button(controls, text=title, command=fn).pack(side="left", padx=3)
        self.root_tree = self.tree(collect, ("storage", "rotulo", "caminho", "estado", "publicacao"), height=8)
        settings = ttk.Frame(collect)
        settings.pack(fill="x", pady=6)
        for title, var, values in (("Modo", self.mode, ("completo", "incremental", "verificacao")),):
            ttk.Label(settings, text=title).pack(side="left")
            ttk.Combobox(settings, textvariable=var, values=values, state="readonly", width=15).pack(side="left", padx=4)
        for title, var in (("Limite MiB/s (0=sem limite)", self.limit), ("Bloco MiB", self.block), ("Lote", self.batch), ("Novas tentativas", self.retries)):
            ttk.Label(settings, text=title).pack(side="left", padx=4)
            ttk.Entry(settings, textvariable=var, width=7).pack(side="left")
        ttk.Checkbutton(collect, text="Desabilitar proteção contra interrupção abrupta", variable=self.disable_abrupt_recovery).pack(anchor="w")
        ttk.Label(collect, text="Marcada: progresso em memória, com maior uso de RAM. Após parada ou queda, execute um novo inventário. O banco publicado continua protegido.", wraplength=1000).pack(anchor="w")
        ttk.Button(collect, text="Executar inventario", bootstyle="primary", command=self.execute).pack(anchor="w", pady=6)
        ttk.Button(collect, text="Detalhar resumo e cobertura", command=lambda: self.text_popup("Resumo por raiz", self.current_summary)).pack(anchor="w")
        ttk.Label(collect, text="Selecione as raizes na lista. A primeira coleta/remapeamento exige modo completo.\nOrigem somente leitura; banco e saidas fora das raizes. Raizes em aliases nao detectaveis exigem conferencia do operador.", wraplength=1000).pack(anchor="w")
        self.summary_label = ttk.Label(collect, text="", wraplength=1000)
        self.summary_label.pack(fill="x", pady=8)
        filters = ttk.Frame(query_tab)
        filters.pack(fill="x")
        self.filters = {}
        for index, (key, title) in enumerate((("id_raiz", "UUID raiz"), ("prefixo", "Prefixo caminho"), ("nome", "Nome parcial"),
                ("extensao", "Extensao"), ("status", "Status"), ("tamanho_min", "Bytes min."), ("tamanho_max", "Bytes max."), ("sha256", "SHA-256 exato"))):
            var = self.filters[key] = tk.StringVar(master=self.page)
            ttk.Label(filters, text=title).grid(row=(index // 4) * 2, column=index % 4, sticky="w")
            ttk.Entry(filters, textvariable=var, width=24).grid(row=(index // 4) * 2 + 1, column=index % 4, sticky="ew", padx=3)
            filters.columnconfigure(index % 4, weight=1)
        actions = ttk.Frame(query_tab)
        actions.pack(fill="x", pady=6)
        self.order = tk.StringVar(master=self.page, value="id")
        ttk.Combobox(actions, textvariable=self.order, values=("id", "nome", "tamanho", "caminho"), state="readonly", width=12).pack(side="left")
        for title, fn in (("Consultar", self.search), ("Proxima pagina", self.next_page), ("Pagina anterior", self.previous_page), ("Cancelar consulta", self.cancel_queries)):
            ttk.Button(actions, text=title, command=fn).pack(side="left", padx=3)
        ttk.Label(query_tab, text="Paginas de 200 registros. Nome parcial pode exigir pesquisa mais lenta. Consulta somente ao SQLite; nenhum arquivo original e aberto.").pack(anchor="w")
        self.files_tree = self.tree(query_tab, ("raiz", "caminho", "bytes", "sha256", "status"))
        self.files_tree.bind("<Double-1>", self.detail)
        actions = ttk.Frame(history_tab)
        actions.pack(fill="x")
        for title, fn in (("Atualizar historico", self.history), ("Retomar execucao", self.resume), ("Ver erros", self.show_errors),
                          ("Descartar staging", self.discard)):
            button = ttk.Button(actions, text=title, command=fn)
            button.pack(side="left", padx=3)
            if title == "Retomar execucao":
                self.resume_button = button
                button.configure(state="disabled")
        self.history_tree = self.tree(history_tab, ("raiz", "operacao", "modo", "status", "inicio", "publicacao"), height=8)
        self.history_tree.bind("<<TreeviewSelect>>", self.update_resume)
        self.history_rows = {}
        error_filters = ttk.Frame(history_tab)
        error_filters.pack(fill="x")
        self.error_category = tk.StringVar(master=self.page)
        self.error_prefix = tk.StringVar(master=self.page)
        for label, var in (("Categoria de erro", self.error_category), ("Prefixo do caminho", self.error_prefix)):
            ttk.Label(error_filters, text=label).pack(side="left", padx=3)
            ttk.Entry(error_filters, textvariable=var, width=22).pack(side="left")
        self.errors_tree = self.tree(history_tab, ("execucao", "categoria", "caminho", "mensagem"), height=4)
        actions = ttk.Frame(history_tab)
        actions.pack(fill="x", pady=8)
        for title, fn in (("Exportar CSV", lambda: self.export("csv")), ("Exportar CSV legado", lambda: self.export("csv-legado")),
                          ("Exportar erros", lambda: self.export("erros")), ("Copia portatil SQLite", self.copy)):
            ttk.Button(actions, text=title, command=fn).pack(side="left", padx=3)
        ttk.Label(history_tab, text="Exportacoes sao feitas em segundo plano. CSV tecnico preserva valores brutos; importe caminhos como texto em planilhas.\nCSV legado exige uma raiz; nao gera comandos de exclusao. Copia SQLite exige operacoes encerradas ou staging descartado.", wraplength=1000).pack(anchor="w")
        ttk.Label(self.page, textvariable=self.status, wraplength=1100).pack(fill="x", pady=6)
        self.page.bind("<Destroy>", self.destroyed, add="+")
        self.bank.trace_add("write", self.bank_changed)
        self.timer = self.page.after(100, self.poll)

    def tree(self, parent, columns, height=10):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=6)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
        for column in columns:
            tree.heading(column, text=column.replace("_", " ").capitalize())
            tree.column(column, width=150, minwidth=60)
        tree.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(frame, command=tree.yview)
        scroll.pack(side="right", fill="y")
        tree.configure(yscrollcommand=scroll.set)
        horizontal = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)
        horizontal.pack(fill="x")
        tree.configure(xscrollcommand=horizontal.set)
        return tree

    def background(self, function, callback=None):
        if self.closed:
            return
        event = threading.Event()
        self.cancels.append(event)
        generation = self.generation
        self.status.set("Processando em segundo plano...")
        future = self.pool.submit(function, event)
        future.add_done_callback(lambda result: self.results.put((generation, result, callback, event)))
        return event

    def poll(self):
        if self.closed:
            return
        while not self.results.empty():
            generation, future, callback, event = self.results.get()
            if event in self.cancels:
                self.cancels.remove(event)
            if generation != self.generation:
                continue
            try:
                value = future.result()
                if callback:
                    callback(value)
                self.status.set("Processando em segundo plano..." if self.cancels else "Concluido. " + (json.dumps(value, ensure_ascii=False)[:220] if isinstance(value, dict) and "saida" in value else ""))
            except Exception as exc:
                if event.is_set():
                    self.status.set("Consulta/exportacao cancelada; saida anterior preservada quando nao publicada.")
                    continue
                self.status.set("Operacao nao concluida: " + str(exc))
                centered_dialog(messagebox.showerror, "Inventario", str(exc), parent=self.page)
        self.timer = self.page.after(100, self.poll)

    def cancel_queries(self):
        for event in self.cancels:
            event.set()
        self.cancels.clear()
        self.status.set("Cancelamento solicitado; dados publicados permanecem preservados.")

    def bank_changed(self, *args):
        self.cancel_queries()
        self.generation += 1
        self.current_summary = None
        for tree in (self.root_tree, self.files_tree, self.history_tree, self.errors_tree):
            tree.delete(*tree.get_children())
        self.history_rows = {}
        self.summary_label.configure(text="")
        self.update_resume()

    def open_bank(self):
        chosen = centered_dialog(filedialog.askopenfilename, parent=self.page, title="Abrir inventario SQLite", filetypes=[("SQLite", "*.sqlite3 *.sqlite *.db"), ("Todos", "*.*")])
        if chosen:
            self.cancel_queries()
            self.generation += 1
            self.bank.set(chosen)
            self.refresh()

    def create_bank(self):
        name = simpledialog.askstring("Inventario", "Nome do inventario", parent=self.page)
        if not name:
            return
        description = simpledialog.askstring("Inventario", "Descricao (opcional)", parent=self.page) or ""
        chosen = centered_dialog(filedialog.asksaveasfilename, parent=self.page, title="Criar inventario local",
                                initialdir=getattr(self.app.cfg, "inventory_dir", "."), defaultextension=".sqlite3")
        if chosen:
            def created(value):
                self.bank.set(chosen)
                self.refresh()
            self.background(lambda cancel: create_inventory(chosen, name, description), created)

    def refresh(self):
        bank = self.bank.get().strip()
        if not bank:
            self.status.set("Selecione um banco.")
            return
        self.background(lambda event: summary(bank, cancel=event, integrity=True), self.apply_summary)

    def apply_summary(self, result):
        self.current_summary = result
        self.root_tree.delete(*self.root_tree.get_children())
        for root in result["raizes"]:
            published = root["ultima_execucao"]
            self.root_tree.insert("", "end", iid=root["id"], values=(root["storage"], root["rotulo"], root["caminho_raiz"], root["estado"], published["publicado_em"] if published else ""))
        self.summary_label.configure(text=f"{result['inventario']['nome']} | Cobertura: {result['cobertura']} | Presentes com hash: {result['presentes_com_hash']} | Volume logico: {result['volume_logico_bytes']} bytes ({result['volume_logico_bytes']/1024**3:.3f} GiB)\nDatas, contadores e cobertura por raiz estao no resumo e no historico; uma base pode ter publicacoes de datas diferentes.")
        self.history()

    def add_root(self):
        bank = self.bank.get()
        path = centered_dialog(filedialog.askdirectory, parent=self.page, title="Raiz somente leitura")
        if not path:
            return
        storage = simpledialog.askstring("Raiz", "Identidade declarada do storage", parent=self.page)
        if not storage:
            return
        label = simpledialog.askstring("Raiz", "Rotulo do projeto", parent=self.page) or ""
        exclusions = simpledialog.askstring("Politica imutavel", 'Exclusoes glob em JSON (ex.: ["*.tmp","cache/**"])', initialvalue="[]", parent=self.page)
        if exclusions is None:
            return
        try:
            exclusions = json.loads(exclusions)
            if not isinstance(exclusions, list):
                raise ValueError("Informe uma lista JSON de padroes glob.")
        except (ValueError, json.JSONDecodeError) as exc:
            centered_dialog(messagebox.showerror, "Politica", str(exc), parent=self.page)
            return
        extensions = simpledialog.askstring("Politica imutavel", "Extensoes excluidas, separadas por virgula", parent=self.page) or ""
        hidden = centered_dialog(messagebox.askyesno, "Politica imutavel", "Ignorar arquivos ocultos? O padrao e incluir todos.", parent=self.page)
        sensitive = centered_dialog(messagebox.askyesno, "Semantica da raiz", "Distinguir maiusculas de minusculas? Confirme a semantica do volume. Ambiguidades interrompem a publicacao.", parent=self.page)
        policy = {"ignore_hidden": hidden, "case_sensitive": sensitive, "exclude": exclusions, "exclude_extensions": [item.strip() for item in extensions.split(",") if item.strip()]}
        self.background(lambda event: add_root(bank, storage, path, label, policy), lambda value: self.refresh())

    def remap(self):
        selected = self.root_tree.selection()
        if len(selected) != 1:
            self.status.set("Selecione uma raiz para remapear.")
            return
        chosen = centered_dialog(filedialog.askdirectory, parent=self.page, title="Nova montagem do mesmo storage")
        if chosen and centered_dialog(messagebox.askyesno, "Confirmar identidade", "Confirma que a nova montagem corresponde ao MESMO storage e escopo? A proxima varredura sera completa.", parent=self.page):
            bank, root_id = self.bank.get(), selected[0]
            self.background(lambda event: remap_root(bank, root_id, chosen, confirmed=True), lambda value: self.refresh())

    def execute(self):
        selected = list(self.root_tree.selection())
        if not selected:
            self.status.set("Selecione ao menos uma raiz.")
            return
        try:
            params = {"acao": "executar", "banco": self.bank.get(), "ids_raizes": selected, "id_operacao": identifier(),
                      "modo": self.mode.get(), "bloco_mib": int(self.block.get()), "lote": int(self.batch.get()),
                      "tentativas": int(self.retries.get()), "limite_mib_s": float(self.limit.get()), "mostrar_progresso": True, "disable_abrupt_recovery": bool(self.disable_abrupt_recovery.get())}
            self.enqueue_inventory(params)
        except Exception as exc:
            centered_dialog(messagebox.showerror, "Inventario", str(exc), parent=self.page)

    def enqueue_inventory(self, params):
        bank = str(Path(params["banco"]).resolve())
        for job in self.app.worker.list_jobs():
            if job["job_type"] == "ACERVO_INVENTORY" and str(Path(job["params"]["banco"]).resolve()) == bank and job["status"] in ("pending", "running", "paused"):
                raise ValueError("Ja existe job ativo para este banco.")
        jid = self.enqueue("ACERVO_INVENTORY", params)
        self.status.set(f"Job {jid}; operacao {params['id_operacao']} enviada para o Worker.")

    def search(self):
        self.cursor, self.previous_cursors = None, []
        self.load_page()

    def filter_values(self):
        return {key: var.get().strip() for key, var in self.filters.items() if var.get().strip()}

    def load_page(self):
        bank, filters, cursor, order = self.bank.get(), self.filter_values(), self.cursor, self.order.get()
        signature = (bank, tuple(sorted(filters.items())), order)
        if getattr(self, "query_signature", signature) != signature:
            self.cursor, self.previous_cursors, cursor = None, [], None
        self.query_signature = signature
        previous_event = getattr(self, "query_event", None)
        if previous_event:
            previous_event.set()
        self.query_sequence = sequence = getattr(self, "query_sequence", 0) + 1
        def show(result):
            if sequence != self.query_sequence:
                return
            self.files_tree.delete(*self.files_tree.get_children())
            for item in result["registros"]:
                self.files_tree.insert("", "end", iid=str(item["id"]), values=(item["id_raiz"], item["caminho_relativo"], item["tamanho_bytes"], item["sha256"], item["status"]))
            self.next_cursor = result["proximo_cursor"]
        self.query_event = self.background(lambda event: files_page(bank, filters, after=cursor, order=order, cancel=event), show)

    def next_page(self):
        if getattr(self, "next_cursor", None):
            self.previous_cursors.append(self.cursor)
            self.cursor = self.next_cursor
            self.load_page()

    def previous_page(self):
        if self.previous_cursors:
            self.cursor = self.previous_cursors.pop()
            self.load_page()

    def text_popup(self, title, value):
        win = tk.Toplevel(self.page.winfo_toplevel())
        self.popups.append(win)
        win.withdraw()
        win.title(title)
        win.geometry("850x550")
        win.transient(self.page.winfo_toplevel())
        ttk.Button(win, text="Fechar", bootstyle="danger", command=win.destroy).pack(anchor="e")
        text = tk.Text(win, wrap="word")
        text.pack(fill="both", expand=True)
        text.insert("1.0", json.dumps(value, ensure_ascii=False, indent=2))
        text.configure(state="disabled")
        center_window(win, self.page)
        win.deiconify()

    def detail(self, event=None):
        selected = self.files_tree.selection()
        if selected:
            bank, file_id = self.bank.get(), int(selected[0])
            self.background(lambda cancel: file_detail(bank, file_id, cancel=cancel), lambda value: self.text_popup("Detalhe da ocorrencia (somente inventario)", value))

    def history(self):
        bank = self.bank.get()
        def show(rows):
            self.history_tree.delete(*self.history_tree.get_children())
            self.history_rows = {row["id"]: row for row in rows}
            for row in rows:
                self.history_tree.insert("", "end", iid=row["id"], values=(row["id_raiz"], row["id_operacao"], row["modo"], row["status"], row["iniciado_em"], row["publicado_em"]))
            self.update_resume()
        self.background(lambda event: executions(bank, cancel=event), show)

    def selected_execution(self):
        chosen = self.history_tree.selection()
        return self.history_rows.get(chosen[0]) if len(chosen) == 1 else None

    def update_resume(self, event=None):
        row = self.selected_execution()
        recoverable = row and not row["publicado_em"] and not json.loads(row["parametros_json"]).get("descartada") and not json.loads(row["parametros_json"]).get("disable_abrupt_recovery")
        if recoverable:
            recoverable = not any(job["job_type"] == "ACERVO_INVENTORY" and job["params"].get("id_operacao") == row["id_operacao"]
                                  and job["status"] in ("pending", "running", "paused") for job in self.app.worker.list_jobs())
        self.resume_button.configure(state="normal" if recoverable else "disabled")

    def resume(self):
        row = self.selected_execution()
        if row and not row["publicado_em"]:
            if json.loads(row["parametros_json"]).get("disable_abrupt_recovery"):
                self.status.set("Execução sem checkpoint. Use Executar inventario para iniciar nova operação.")
                return
            try:
                self.enqueue_inventory({"acao": "retomar", "banco": self.bank.get(), "id_operacao": row["id_operacao"], "mostrar_progresso": True})
            except Exception as exc:
                centered_dialog(messagebox.showerror, "Inventario", str(exc), parent=self.page)

    def discard(self):
        row = self.selected_execution()
        if row and not row["publicado_em"] and centered_dialog(messagebox.askyesno, "Descartar staging local", "Descartar observacoes nao publicadas desta operacao? Nenhum arquivo do storage sera alterado.", parent=self.page):
            bank, operation = self.bank.get(), row["id_operacao"]
            self.background(lambda event: discard_operation(bank, operation, confirmed=True), lambda value: self.history())

    def show_errors(self):
        row, bank = self.selected_execution(), self.bank.get()
        category, prefix = self.error_category.get().strip(), self.error_prefix.get().strip()
        def show(records):
            self.errors_tree.delete(*self.errors_tree.get_children())
            for record in records:
                self.errors_tree.insert("", "end", iid=str(record["id"]), values=(record["id_execucao"], record["categoria"], record["caminho_relativo"], record["mensagem"]))
        self.background(lambda event: errors(bank, execution_id=row["id"] if row else None, category=category, prefix=prefix, cancel=event), show)

    def output(self, title, extension):
        if self.current_summary is None:
            self.status.set("Abra o inventario ou atualize o resumo antes de exportar/copiar.")
            return None
        chosen = centered_dialog(filedialog.asksaveasfilename, parent=self.page, title=title, defaultextension=extension)
        if not chosen:
            return None
        try:
            outside_roots(chosen, (self.current_summary or {}).get("raizes", []))
        except ValueError as exc:
            centered_dialog(messagebox.showerror, "Saida fora da origem", str(exc), parent=self.page)
            return None
        if Path(chosen).exists() and not centered_dialog(messagebox.askyesno, "Substituir saida", "Confirma substituir o arquivo de saida?", parent=self.page):
            return None
        return chosen

    def export(self, format):
        chosen = self.output("Exportar inventario", ".csv")
        if not chosen:
            return
        bank, filters = self.bank.get(), self.filter_values()
        if format == "erros":
            row = self.selected_execution()
            filters = {"id_execucao": row["id"]} if row else {}
            if self.error_category.get().strip():
                filters["categoria"] = self.error_category.get().strip()
            if self.error_prefix.get().strip():
                filters["prefixo"] = self.error_prefix.get().strip()
            if self.errors_tree.selection():
                filters["ids"] = list(self.errors_tree.selection())
        allow_partial = False
        if format == "csv-legado":
            selected = self.root_tree.selection()
            if len(selected) != 1:
                self.status.set("Selecione uma unica raiz na aba Inventario para exportar legado.")
                return
            filters["id_raiz"] = selected[0]
            allow_partial = centered_dialog(messagebox.askyesno, "Cobertura legado", "Autoriza exportacao mesmo se a publicacao tiver erros ou cobertura parcial? Os metadados adjacentes registrarao a cobertura.", parent=self.page)
        self.background(lambda event: export_csv(bank, chosen, format=format, filters=filters, overwrite=True, allow_partial=allow_partial, cancel=event))

    def copy(self):
        chosen = self.output("Copia portatil SQLite", ".sqlite3")
        if chosen:
            bank = self.bank.get()
            self.background(lambda event: portable_copy(bank, chosen, overwrite=True, cancel=event))

    def worker_panel(self):
        from ui.panels.worker_control import create_panel
        frame = create_panel(self.app, self.enqueue)
        self.app._main_nb.add(frame, text="Controle do Worker")
        self.app._main_nb.select(frame)

    def destroyed(self, event):
        if event.widget is self.page and not self.closed:
            self.closed = True
            self.cancel_queries()
            self.page.after_cancel(self.timer)
            for popup in self.popups:
                if popup.winfo_exists():
                    popup.destroy()
            self.pool.shutdown(wait=False, cancel_futures=True)

    def close(self):
        if self.close_cb:
            self.close_cb()
        else:
            self.app._main_nb.forget(self.page)
            self.page.destroy()
