"""Coleta em streaming, staging e publicacao atomica. AGPL-3.0-or-later."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
import errno
import os
import re
from pathlib import Path
import stat
import time

from .paths import (excluded, io_path, is_link, key_for, local_database, metadata,
                    open_source, outside_roots, reusable, root_identity, signature)
from .storage import WriterLock, connect, identifier, now, roots, transaction

FILE_COLUMNS = ("id_raiz", "caminho_relativo", "chave_caminho", "diretorio_relativo", "nome_arquivo", "extensao",
                "tamanho_bytes", "mtime_ns", "ctime_ns", "data_criacao_ns", "id_dispositivo", "id_arquivo_origem",
                "quantidade_links", "sha256", "origem_hash", "hash_calculado_em", "primeira_observacao_em",
                "ultima_observacao_em", "id_execucao_publicacao", "status")
SUBSTANTIVE = ("caminho_relativo", "tamanho_bytes", "mtime_ns", "ctime_ns", "data_criacao_ns", "id_dispositivo",
               "id_arquivo_origem", "quantidade_links", "sha256", "status")


class Cancelled(RuntimeError):
    pass


def error_category(error):
    if getattr(error, "winerror", None) in (53, 59, 64, 67, 121, 1231, 1232) or getattr(error, "errno", None) in (errno.ENETDOWN, errno.ENETUNREACH, errno.ECONNRESET, errno.ETIMEDOUT, errno.EHOSTUNREACH):
        return "erro_rede"
    if isinstance(error, PermissionError):
        return "erro_permissao"
    if isinstance(error, FileNotFoundError):
        return "desapareceu_durante_coleta"
    if isinstance(error, RuntimeError):
        return "arquivo_instavel"
    return "erro_io"


def control_path(database, operation):
    return Path(str(database) + ".control-" + identifier(operation) + ".json")


def control_operation(database, operation, action):
    if action not in ("pause", "resume", "stop", "cancel"):
        raise ValueError("Controle de inventario invalido.")
    path = control_path(local_database(database), operation)
    with connect(database) as db:
        outside_roots(path, roots(db))
    temporary = path.with_name(path.name + "." + identifier() + ".tmp")
    temporary.write_text(json.dumps({"action": action}), encoding="utf-8")
    temporary.replace(path)


def mark_interrupted(database, operation, *, canceled=False):
    with WriterLock(local_database(database)), connect(database, writable=True) as db, transaction(db):
        db.execute("UPDATE execucoes SET status=?,atualizado_em=? WHERE id_operacao=? AND publicado_em IS NULL AND status!='pendente'",
                   ("cancelada" if canceled else "interrompida", now(), operation))


def discard_operation(database, operation, *, confirmed=False):
    if not confirmed:
        raise ValueError("Confirme o descarte do staging local.")
    with WriterLock(local_database(database)), connect(database, writable=True) as db, transaction(db):
        db.execute("DELETE FROM observacoes_execucao WHERE id_execucao IN (SELECT id FROM execucoes WHERE id_operacao=? AND publicado_em IS NULL)", (operation,))
        db.execute("UPDATE execucoes SET status='cancelada',encerrado_em=?,parametros_json=json_set(parametros_json,'$.descartada',1) WHERE id_operacao=? AND publicado_em IS NULL", (now(), operation))


class Control:
    def __init__(self, database, operation, cancel=None):
        self.path, self.cancel = control_path(database, operation), cancel
        self.checked = 0.0

    def check(self):
        if self.cancel is not None and self.cancel.is_set():
            raise Cancelled("Inventario cancelado; publicacao anterior mantida.")
        if time.monotonic() - self.checked < 0.05:
            return
        while True:
            self.checked = time.monotonic()
            try:
                action = json.loads(self.path.read_text(encoding="utf-8"))["action"]
            except FileNotFoundError:
                return
            if action in ("cancel", "stop"):
                raise Cancelled("Inventario interrompido; publicacao anterior mantida. Consulte a politica de retomada da operacao.")
            if action != "pause":
                return
            if self.cancel is not None and self.cancel.is_set():
                raise Cancelled("Inventario cancelado.")
            time.sleep(0.05)


def walk(root: Path, policy: dict, control: Control):
    """DFS com um iterador por nivel, sem lista global de caminhos."""
    initial = os.scandir(io_path(root))
    stack = [(initial, "")]
    device = os.stat(io_path(root)).st_dev
    mounts = set()
    if os.name != "nt" and Path("/proc/self/mountinfo").exists():
        for line in Path("/proc/self/mountinfo").read_text().splitlines():
            fields = line.split()
            if len(fields) > 4:
                mounts.add(re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), fields[4]))
    try:
        while stack:
            control.check()
            iterator, prefix = stack[-1]
            try:
                entry = next(iterator)
            except StopIteration:
                iterator.close()
                stack.pop()
                continue
            except OSError as exc:
                yield "enumeracao", prefix, None, exc
                iterator.close()
                stack.pop()
                continue
            relative = prefix + "/" + entry.name if prefix else entry.name
            try:
                # DirEntry.stat no Windows omite st_dev/st_ino/st_nlink.
                info = os.stat(entry.path, follow_symlinks=False) if os.name == "nt" else entry.stat(follow_symlinks=False)
                if excluded(relative, entry.name, info, policy):
                    yield "exclusao_configurada", relative, info, None
                elif is_link(info):
                    yield "link_ignorado", relative, info, None
                elif stat.S_ISDIR(info.st_mode):
                    if info.st_dev != device or entry.path in mounts or os.path.ismount(entry.path):
                        yield "montagem_ignorada", relative, info, None
                    else:
                        try:
                            stack.append((os.scandir(entry.path), relative))
                        except OSError as exc:
                            yield "enumeracao", relative, info, exc
                elif stat.S_ISREG(info.st_mode):
                    yield "arquivo", relative, info, None
                else:
                    yield "objeto_nao_regular", relative, info, None
            except OSError as exc:
                yield "metadados", relative, None, exc
    finally:
        for iterator, _ in stack:
            iterator.close()


class Collector:
    def __init__(self, db, database, execution, control, *, progress=None, fault=None):
        self.db, self.database, self.execution, self.control = db, database, execution, control
        self.params = json.loads(execution["parametros_json"])
        self.checkpoint_enabled = not self.params.get("disable_abrupt_recovery", False)
        if not self.checkpoint_enabled:
            # TEMP tables stay in RAM; published inventory retains WAL/FULL durability.
            db.execute("PRAGMA temp_store=MEMORY")
            for table in ("observacoes_execucao", "ocorrencias_execucao"):
                db.execute(f"DROP TABLE IF EXISTS temp.{table}")
                db.execute(f"CREATE TEMP TABLE {table} AS SELECT * FROM main.{table} WHERE 0")
            db.execute("CREATE UNIQUE INDEX temp.observacoes_chave ON observacoes_execucao(id_execucao,chave_caminho)")
        self.root = Path(self.params["raiz"]["caminho_raiz"])
        self.policy = json.loads(self.params["raiz"]["politica_json"])
        self.passage = identifier()
        self.progress, self.fault = progress, fault or (lambda *args: None)
        self.counts = Counter()
        self.started = time.monotonic()
        self.last_report = self.started
        self.pending, self.issues = [], []
        self.pending_keys = {}
        self.last_flush = self.started
        self.complete = True

    def occurrence(self, relative, stage, category, error=""):
        self.issues.append((self.execution["id"], relative, stage, category,
                            str(getattr(error, "winerror", None) or getattr(error, "errno", "")),
                            str(error), now(), self.passage))

    def check_root(self):
        expected = json.loads(self.params["raiz"]["identidade_json"])
        if root_identity(self.root) != expected:
            raise RuntimeError("Identidade da raiz mudou; confirme remapeamento antes de coletar.")
        with os.scandir(io_path(self.root)) as iterator:
            next(iterator, None)

    def flush(self, *, force=False):
        if not force and len(self.pending) + len(self.issues) < self.params["lote"] and time.monotonic() - self.last_flush < 5:
            return
        self.control.check()  # Nunca pausa no meio de uma transacao SQLite.
        with transaction(self.db):
            self.db.executemany("INSERT INTO observacoes_execucao(id_execucao,id_passagem,chave_caminho,caminho_relativo,dados_json) VALUES (?,?,?,?,?) ON CONFLICT(id_execucao,chave_caminho) DO UPDATE SET id_passagem=excluded.id_passagem,caminho_relativo=excluded.caminho_relativo,dados_json=excluded.dados_json", self.pending)
            self.db.executemany("INSERT INTO ocorrencias_execucao(id_execucao,caminho_relativo,etapa,categoria,codigo_erro,mensagem,registrado_em,id_passagem) VALUES (?,?,?,?,?,?,?,?)", self.issues)
            if self.checkpoint_enabled:
                self.db.execute("UPDATE execucoes SET atualizado_em=?,contadores_json=? WHERE id=?", (now(), json.dumps(dict(self.counts)), self.execution["id"]))
        self.pending.clear()
        self.pending_keys.clear()
        self.issues.clear()
        self.last_flush = time.monotonic()

    def hash_file(self, relative):
        last_error = None
        for attempt in range(self.params["tentativas"] + 1):
            try:
                before_stat = os.stat(io_path(self.root / relative), follow_symlinks=False)
                if is_link(before_stat) or not stat.S_ISREG(before_stat.st_mode):
                    raise OSError("Arquivo substituido por link ou objeto nao regular.")
                before = metadata(before_stat)
                digest, length = hashlib.sha256(), 0
                with open_source(self.root, relative, before) as stream:
                    while True:
                        self.control.check()
                        block = stream.read(self.params["bloco_mib"] * 1024 * 1024)
                        if not block:
                            break
                        digest.update(block)
                        length += len(block)
                        self.counts["bytes_lidos"] += len(block)
                        limit = self.params["limite_mib_s"]
                        if limit:
                            deadline = time.monotonic() + len(block) / (limit * 1024 * 1024)
                            delay = deadline - time.monotonic()
                            while delay > 0:
                                self.control.check()
                                time.sleep(min(delay, 0.05))
                                delay = deadline - time.monotonic()
                        if time.monotonic() - self.last_flush >= 5:
                            self.flush(force=True)
                        if self.progress and time.monotonic() - self.last_report >= 5:
                            elapsed = time.monotonic() - self.started
                            self.progress({"fase": "hash", "raiz": str(self.root), "arquivo": relative, **dict(self.counts),
                                           "duracao_s": elapsed, "mib_s": self.counts["bytes_lidos"] / 1048576 / max(elapsed, 0.001)})
                            self.last_report = time.monotonic()
                    self.fault("apos_hash", relative)
                    opened = metadata(os.fstat(stream.fileno()))
                after = metadata(os.stat(io_path(self.root / relative), follow_symlinks=False))
                if signature(before) != signature(opened) or signature(before) != signature(after) or length != before["tamanho_bytes"]:
                    raise RuntimeError("Arquivo alterado durante a leitura.")
                self.counts["hashes_calculados"] += 1
                return {**after, "sha256": digest.hexdigest(), "hash_calculado_em": now(), "origem_hash": "calculado", "status": "presente"}
            except (OSError, RuntimeError) as exc:
                if isinstance(exc, Cancelled):
                    raise
                last_error = exc
                if attempt < self.params["tentativas"]:
                    time.sleep(0.05)
        category = error_category(last_error)
        status = "instavel" if category in ("arquivo_instavel", "desapareceu_durante_coleta") else "inacessivel"
        self.counts["erros"] += 1
        self.occurrence(relative, "hash", category, last_error)
        return {"status": status, "sha256": None, "origem_hash": None, "hash_calculado_em": None}

    def collect(self):
        self.check_root()
        with transaction(self.db):
            self.db.execute("UPDATE execucoes SET status='executando',id_passagem=?,atualizado_em=? WHERE id=?", (self.passage, now(), self.execution["id"]))
        for kind, relative, info, error in walk(self.root, self.policy, self.control):
            self.fault("entrada", relative)
            if kind != "arquivo":
                if error is not None:
                    self.complete = False
                    self.counts["erros"] += 1
                    self.occurrence(relative, kind, error_category(error), error)
                else:
                    self.counts["ignorados"] += 1
                    self.occurrence(relative, "enumeracao", kind)
                if kind != "metadados":
                    self.flush()
                    continue
            key = key_for(relative, self.policy)
            previous_stage = self.db.execute("SELECT * FROM observacoes_execucao WHERE id_execucao=? AND chave_caminho=?", (self.execution["id"], key)).fetchone()
            # Persiste colisao na mesma passagem, inclusive entre dois itens no mesmo lote.
            collision = previous_stage and previous_stage["id_passagem"] == self.passage and previous_stage["caminho_relativo"] != relative
            collision = collision or (key in self.pending_keys and self.pending_keys[key] != relative)
            if collision:
                raise ValueError("Colisao de caminhos na semantica declarada da raiz: " + relative)
            previous = self.db.execute("SELECT * FROM arquivos WHERE id_raiz=? AND chave_caminho=?", (self.execution["id_raiz"], key)).fetchone()
            previous = dict(previous) if previous else None
            self.counts["observados"] += 1
            data = {key: None for key in FILE_COLUMNS}
            data.update(id_raiz=self.execution["id_raiz"], caminho_relativo=relative, chave_caminho=key,
                        diretorio_relativo=relative.rpartition("/")[0], nome_arquivo=relative.rpartition("/")[2],
                        extensao=Path(relative).suffix.lstrip(".").casefold(),
                        primeira_observacao_em=previous["primeira_observacao_em"] if previous else now(),
                        ultima_observacao_em=now(), id_execucao_publicacao=self.execution["id"], status="inacessivel")
            if info is not None:
                observed = metadata(info)
                data.update(observed)
                cached = json.loads(previous_stage["dados_json"]) if previous_stage else None
                if reusable(cached, observed):
                    data.update({key: cached[key] for key in ("sha256", "origem_hash", "hash_calculado_em", "status")})
                    self.counts["hashes_checkpoint"] += 1
                    self.counts["hashes_reutilizados"] += 1
                elif self.execution["modo"] == "incremental" and reusable(previous, observed):
                    data.update(sha256=previous["sha256"], origem_hash="reutilizado", hash_calculado_em=previous["hash_calculado_em"], status="presente")
                    self.counts["hashes_reutilizados"] += 1
                else:
                    data.update(self.hash_file(relative))
            self.counts["processados"] += 1
            self.counts["bytes_logicos"] += data["tamanho_bytes"] or 0
            self.counts[data["status"]] += 1
            self.pending.append((self.execution["id"], self.passage, key, relative, json.dumps(data, ensure_ascii=False)))
            self.pending_keys[key] = relative
            self.flush()
            if self.progress and time.monotonic() - self.last_report >= 5:
                self.progress({"fase": "coleta", "raiz": str(self.root), **dict(self.counts), "duracao_s": time.monotonic() - self.started})
                self.last_report = time.monotonic()
        self.flush(force=True)
        self.check_root()
        self.publish()

    def publish_row(self, data):
        old = self.db.execute("SELECT * FROM arquivos WHERE id_raiz=? AND chave_caminho=?", (data["id_raiz"], data["chave_caminho"])).fetchone()
        old = dict(old) if old else None
        changed = old is None or any(old[field] != data[field] for field in SUBSTANTIVE)
        columns = ",".join(FILE_COLUMNS)
        update = ",".join(f"{field}=excluded.{field}" for field in FILE_COLUMNS if field not in ("id_raiz", "chave_caminho", "primeira_observacao_em"))
        self.db.execute(f"INSERT INTO arquivos({columns}) VALUES ({','.join('?' for _ in FILE_COLUMNS)}) ON CONFLICT(id_raiz,chave_caminho) DO UPDATE SET {update}", [data[key] for key in FILE_COLUMNS])
        file_id = old["id"] if old else self.db.execute("SELECT id FROM arquivos WHERE id_raiz=? AND chave_caminho=?", (data["id_raiz"], data["chave_caminho"])).fetchone()[0]
        reference = old
        if self.execution["modo"] == "verificacao" and (not reference or not reference.get("sha256")):
            reference = self.last_reference(file_id)
        if self.execution["modo"] == "verificacao":
            comparison = "inconclusivo" if data["status"] != "presente" else "novo_sem_referencia" if not reference or not reference.get("sha256") else "igual" if reference["sha256"] == data["sha256"] else "divergente"
            self.counts["verificacao_" + comparison] += 1
        else:
            comparison = None
        if changed:
            kind = "incluido" if old is None else "removido" if data["status"] == "removido" else "reaparecido" if old["status"] == "removido" and data["status"] == "presente" else "status_alterado" if old["status"] != data["status"] else "alterado"
            if comparison == "divergente":
                kind = "divergencia_hash"
            after = dict(data, resultado_verificacao=comparison,
                         referencia_verificacao=reference if comparison else None)
            self.db.execute("INSERT INTO historico_alteracoes(id_execucao,id_arquivo,tipo,registrado_em,antes_json,depois_json) VALUES (?,?,?,?,?,?)",
                            (self.execution["id"], file_id, kind, now(), json.dumps(old, ensure_ascii=False) if old else None, json.dumps(after, ensure_ascii=False)))
            self.counts[kind] += 1

    def last_reference(self, file_id):
        for row in self.db.execute("SELECT antes_json,depois_json FROM historico_alteracoes WHERE id_arquivo=? ORDER BY id DESC", (file_id,)):
            for item in (row["depois_json"], row["antes_json"]):
                data = json.loads(item) if item else None
                if data and data.get("sha256"):
                    return data
        return None

    def publish(self):
        self.control.check()
        self.fault("antes_publicacao", self.execution["id"])
        with transaction(self.db):
            if not self.checkpoint_enabled:
                columns = "id_execucao,caminho_relativo,etapa,categoria,codigo_erro,mensagem,registrado_em,id_passagem"
                self.db.execute(f"INSERT INTO main.ocorrencias_execucao({columns}) SELECT {columns} FROM temp.ocorrencias_execucao")
            cursor = self.db.execute("SELECT dados_json FROM observacoes_execucao WHERE id_execucao=? AND id_passagem=?", (self.execution["id"], self.passage))
            for row in cursor:
                self.publish_row(json.loads(row[0]))
            unseen = self.db.execute("SELECT * FROM arquivos WHERE id_raiz=? AND id_execucao_publicacao!=? ORDER BY id", (self.execution["id_raiz"], self.execution["id"]))
            for row in unseen:
                data = {key: row[key] for key in FILE_COLUMNS}
                data.update(status="removido" if self.complete else "nao_verificado", sha256=None,
                            origem_hash=None, hash_calculado_em=None, id_execucao_publicacao=self.execution["id"])
                self.publish_row(data)
            self.counts["duracao_s"] = time.monotonic() - self.started
            self.counts["mib_s"] = self.counts["bytes_lidos"] / 1048576 / max(self.counts["duracao_s"], 0.000001)
            status = "concluida_com_erros" if self.counts["erros"] or not self.complete else "concluida"
            date = now()
            self.db.execute("UPDATE execucoes SET status=?,enumeracao_completa=?,contadores_json=?,publicado_em=?,encerrado_em=?,atualizado_em=? WHERE id=?",
                            (status, int(self.complete), json.dumps(dict(self.counts)), date, date, date, self.execution["id"]))
            self.db.execute("UPDATE raizes SET id_ultima_publicacao=?,exige_completo=0 WHERE id=?", (self.execution["id"], self.execution["id_raiz"]))
            self.fault("durante_publicacao", self.execution["id"])
            self.db.execute("DELETE FROM observacoes_execucao WHERE id_execucao=?", (self.execution["id"],))
        self.fault("apos_publicacao", self.execution["id"])
        if self.progress:
            self.progress({"fase": "publicado", "raiz": str(self.root), "status": status, **dict(self.counts)})


def run_inventory(database, *, root_ids=None, all_roots=False, mode=None, operation_id=None, resume=False,
                  job_id=None, block_mib=1, batch=500, retries=1, limit_mib_s=0, cancel=None, progress=None, fault=None,
                  disable_abrupt_recovery=False):
    if not isinstance(disable_abrupt_recovery, bool):
        raise ValueError("disable_abrupt_recovery deve ser booleano.")
    if resume and disable_abrupt_recovery:
        raise ValueError("Protecao desabilitada; use Executar inventario para criar uma nova operacao.")
    database = local_database(database)
    operation_id = identifier(operation_id)
    if not 1 <= block_mib <= 64 or not 1 <= batch <= 10000 or not 0 <= retries <= 10 or limit_mib_s < 0 or not math.isfinite(limit_mib_s):
        raise ValueError("Parametros de leitura invalidos.")
    with WriterLock(database), connect(database, writable=True, integrity=True) as db:
        catalog_roots = roots(db)
        outside_roots(database, catalog_roots)
        previous = [dict(row) for row in db.execute("SELECT * FROM execucoes WHERE id_operacao=? ORDER BY iniciado_em,id", (operation_id,))]
        if previous:
            frozen = json.loads(previous[0]["parametros_json"])
            if any(not row["publicado_em"] for row in previous) and frozen.get("disable_abrupt_recovery"):
                raise ValueError("Operacao sem checkpoint; use Executar inventario para iniciar nova operacao.")
            if not resume and bool(frozen.get("disable_abrupt_recovery")) != disable_abrupt_recovery:
                raise ValueError("Protecao imutavel: crie uma nova operacao.")
            selected = {row["id_raiz"] for row in previous}
            if (root_ids and set(root_ids) != selected) or (all_roots and {r["id"] for r in catalog_roots} != selected):
                raise ValueError("Selecao imutavel: crie outra operacao para mudar raizes.")
            if mode and mode != frozen.get("modo_solicitado", previous[0]["modo"]):
                raise ValueError("Modo imutavel: crie outra operacao.")
            if not resume and any(frozen[key] != value for key, value in (("bloco_mib", block_mib), ("lote", batch), ("tentativas", retries), ("limite_mib_s", limit_mib_s))):
                raise ValueError("Parametros da operacao foram alterados.")
        else:
            if bool(root_ids) == bool(all_roots):
                raise ValueError("Selecione ids de raizes ou todas as raizes.")
            selected = set(root_ids or [r["id"] for r in catalog_roots])
            found = [r for r in catalog_roots if r["id"] in selected]
            if not selected or {r["id"] for r in found} != selected:
                raise ValueError("Selecao de raizes vazia ou desconhecida.")
            if mode not in (None, "completo", "incremental", "verificacao"):
                raise ValueError("Modo desconhecido.")
            date = now()
            with transaction(db):
                for root in found:
                    effective = mode or "incremental"
                    if not root["id_ultima_publicacao"] or root["exige_completo"]:
                        effective = "completo"
                        if progress:
                            progress({"fase": "configuracao", "aviso": "Raiz inicial/remapeada exige leitura completa.", "raiz": root["id"]})
                    params = {"raiz": root, "modo_solicitado": mode or "incremental", "bloco_mib": block_mib, "lote": batch, "tentativas": retries, "limite_mib_s": limit_mib_s, "versao": 1, "disable_abrupt_recovery": disable_abrupt_recovery}
                    db.execute("INSERT INTO execucoes(id,id_raiz,id_operacao,id_job,modo,status,parametros_json,iniciado_em,atualizado_em) VALUES (?,?,?,?,?,'pendente',?,?,?)",
                               (identifier(), root["id"], operation_id, job_id, effective, json.dumps(params, ensure_ascii=False, sort_keys=True), date, date))
            previous = [dict(row) for row in db.execute("SELECT * FROM execucoes WHERE id_operacao=? ORDER BY iniciado_em,id", (operation_id,))]
        result = 0
        fatal = False
        control = Control(database, operation_id, cancel)
        if disable_abrupt_recovery and progress:
            progress({"fase": "configuracao", "aviso": "Protecao contra interrupcao abrupta desabilitada; progresso em memoria. Apos parada/queda, inicie nova operacao."})
        for execution in previous:
            if execution["publicado_em"]:
                result = max(result, 2 if execution["status"] == "concluida_com_erros" else 0)
                continue
            params = json.loads(execution["parametros_json"])
            if params.get("descartada"):
                raise ValueError("Operacao descartada; crie uma nova operacao.")
            current = next(root for root in catalog_roots if root["id"] == execution["id_raiz"])
            if any(current[key] != params["raiz"][key] for key in ("caminho_raiz", "politica_json", "identidade_json")):
                raise ValueError("Raiz/seleção mudou; retomada recusada.")
            collector = Collector(db, database, execution, control, progress=progress, fault=fault)
            try:
                collector.collect()
                result = max(result, 2 if collector.counts["erros"] or not collector.complete else 0)
            except BaseException as exc:
                # O commit e autoridade: falha depois dele nao desfaz nem duplica publicacao.
                published = db.execute("SELECT publicado_em FROM execucoes WHERE id=?", (execution["id"],)).fetchone()[0]
                if published:
                    raise
                status = "cancelada" if isinstance(exc, (Cancelled, KeyboardInterrupt)) else "falhou"
                try:
                    with transaction(db):
                        db.execute("UPDATE execucoes SET status=?,atualizado_em=? WHERE id=?", (status, now(), execution["id"]))
                        db.execute("INSERT INTO main.ocorrencias_execucao(id_execucao,caminho_relativo,etapa,categoria,mensagem,registrado_em,id_passagem) VALUES (?,'','execucao',?,?,?,?)",
                                   (execution["id"], status, str(exc), now(), collector.passage))
                except Exception:
                    pass
                if progress:
                    progress({"fase": status, "erro": str(exc), "raiz": execution["id_raiz"]})
                if isinstance(exc, (Cancelled, KeyboardInterrupt)):
                    return {"id_operacao": operation_id, "exit_code": 130, "status": status}
                if not isinstance(exc, Exception):
                    raise
                result = 1
                fatal = True
        return {"id_operacao": operation_id, "exit_code": 1 if fatal else result}
