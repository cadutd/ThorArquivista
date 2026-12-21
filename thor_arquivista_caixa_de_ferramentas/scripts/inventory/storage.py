"""SQLite versionado e bloqueio entre processos. AGPL-3.0-or-later."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import uuid

from .paths import local_database, outside_roots, policy_options, root_identity, io_path

APPLICATION_ID = 0x5448494E
VERSION = 1


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def identifier(value=None) -> str:
    return str(uuid.UUID(value)) if value else str(uuid.uuid4())


SCHEMA = """
CREATE TABLE inventario(id TEXT PRIMARY KEY,nome TEXT NOT NULL,descricao TEXT NOT NULL,criado_em TEXT NOT NULL,versao_thor TEXT NOT NULL);
CREATE TABLE raizes(id TEXT PRIMARY KEY,id_inventario TEXT NOT NULL REFERENCES inventario(id),storage TEXT NOT NULL,rotulo TEXT NOT NULL,
 caminho_raiz TEXT NOT NULL,plataforma_origem TEXT NOT NULL,politica_json TEXT NOT NULL,identidade_json TEXT NOT NULL,
 criado_em TEXT NOT NULL,id_ultima_publicacao TEXT REFERENCES execucoes(id),exige_completo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE execucoes(id TEXT PRIMARY KEY,id_raiz TEXT NOT NULL REFERENCES raizes(id),id_operacao TEXT NOT NULL,id_job TEXT,
 modo TEXT NOT NULL CHECK(modo IN ('completo','incremental','verificacao')),status TEXT NOT NULL
 CHECK(status IN ('pendente','executando','interrompida','cancelada','concluida','concluida_com_erros','falhou')),
 parametros_json TEXT NOT NULL,iniciado_em TEXT NOT NULL,atualizado_em TEXT NOT NULL,encerrado_em TEXT,publicado_em TEXT,
 enumeracao_completa INTEGER NOT NULL DEFAULT 0 CHECK(enumeracao_completa IN (0,1)),contadores_json TEXT NOT NULL DEFAULT '{}',
 id_passagem TEXT,UNIQUE(id_operacao,id_raiz));
CREATE TABLE arquivos(id INTEGER PRIMARY KEY,id_raiz TEXT NOT NULL REFERENCES raizes(id),caminho_relativo TEXT NOT NULL,chave_caminho TEXT NOT NULL,
 diretorio_relativo TEXT NOT NULL,nome_arquivo TEXT NOT NULL,extensao TEXT NOT NULL,tamanho_bytes INTEGER CHECK(tamanho_bytes>=0),
 mtime_ns INTEGER,ctime_ns INTEGER,data_criacao_ns INTEGER,id_dispositivo TEXT,id_arquivo_origem TEXT,quantidade_links INTEGER,
 sha256 TEXT CHECK(sha256 IS NULL OR (length(sha256)=64 AND sha256 NOT GLOB '*[^0-9a-f]*')),
 origem_hash TEXT CHECK(origem_hash IS NULL OR origem_hash IN ('calculado','reutilizado')),hash_calculado_em TEXT,
 primeira_observacao_em TEXT NOT NULL,ultima_observacao_em TEXT NOT NULL,id_execucao_publicacao TEXT NOT NULL REFERENCES execucoes(id),
 status TEXT NOT NULL CHECK(status IN ('presente','removido','inacessivel','instavel','nao_verificado')),UNIQUE(id_raiz,chave_caminho));
CREATE TABLE observacoes_execucao(id_execucao TEXT NOT NULL REFERENCES execucoes(id),id_passagem TEXT NOT NULL,
 chave_caminho TEXT NOT NULL,caminho_relativo TEXT NOT NULL,dados_json TEXT NOT NULL,concluido INTEGER NOT NULL DEFAULT 1,
 PRIMARY KEY(id_execucao,chave_caminho));
CREATE TABLE ocorrencias_execucao(id INTEGER PRIMARY KEY,id_execucao TEXT NOT NULL REFERENCES execucoes(id),caminho_relativo TEXT NOT NULL,
 etapa TEXT NOT NULL,categoria TEXT NOT NULL,codigo_erro TEXT,mensagem TEXT NOT NULL,registrado_em TEXT NOT NULL,id_passagem TEXT);
CREATE TABLE historico_alteracoes(id INTEGER PRIMARY KEY,id_execucao TEXT NOT NULL REFERENCES execucoes(id),
 id_arquivo INTEGER NOT NULL REFERENCES arquivos(id),tipo TEXT NOT NULL,registrado_em TEXT NOT NULL,antes_json TEXT,depois_json TEXT NOT NULL);
CREATE TABLE eventos_administrativos(id INTEGER PRIMARY KEY,id_raiz TEXT NOT NULL REFERENCES raizes(id),registrado_em TEXT NOT NULL,
 tipo TEXT NOT NULL,antes_json TEXT NOT NULL,depois_json TEXT NOT NULL);
CREATE INDEX arquivos_hash ON arquivos(status,sha256,tamanho_bytes);
CREATE INDEX arquivos_diretorio ON arquivos(id_raiz,diretorio_relativo);
CREATE INDEX arquivos_extensao ON arquivos(id_raiz,extensao);
CREATE INDEX arquivos_publicacao ON arquivos(id_execucao_publicacao);
CREATE INDEX execucoes_raiz ON execucoes(id_raiz,iniciado_em);
CREATE INDEX execucoes_operacao ON execucoes(id_operacao);
CREATE INDEX ocorrencias_execucao_idx ON ocorrencias_execucao(id_execucao,id_passagem);
CREATE INDEX historico_arquivo ON historico_alteracoes(id_arquivo,id);
CREATE INDEX historico_execucao ON historico_alteracoes(id_execucao);
CREATE INDEX observacoes_passagem ON observacoes_execucao(id_execucao,id_passagem);
CREATE VIEW vw_arquivos_analisaveis AS SELECT r.id_inventario,r.id AS id_raiz,r.storage,r.rotulo,a.id AS id_arquivo,
 a.caminho_relativo,a.diretorio_relativo,a.nome_arquivo,a.extensao,a.tamanho_bytes,a.sha256,a.origem_hash,a.hash_calculado_em,
 a.ultima_observacao_em,a.id_execucao_publicacao,e.publicado_em,e.status AS status_execucao,e.enumeracao_completa
 FROM arquivos a JOIN raizes r ON a.id_raiz=r.id JOIN execucoes e ON e.id=a.id_execucao_publicacao
 WHERE a.status='presente' AND a.tamanho_bytes IS NOT NULL AND length(a.sha256)=64 AND a.sha256 NOT GLOB '*[^0-9a-f]*'
 AND a.id_execucao_publicacao=r.id_ultima_publicacao;
"""


class WriterLock:
    def __init__(self, database):
        self.database = Path(database)
        self.path = Path(str(database) + ".inventory.lock")
        self.stream = None

    def __enter__(self):
        if self.database.exists() and self.database.stat().st_size:
            with connect(self.database) as db:
                outside_roots(self.path, roots(db))
        self.stream = self.path.open("a+b")
        try:
            self.stream.seek(0, 2)
            if not self.stream.tell():
                self.stream.write(b"0")
                self.stream.flush()
            self.stream.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.stream.close()
            raise RuntimeError("Ja existe um escritor ativo neste inventario.") from exc
        return self

    def __exit__(self, *exc):
        self.stream.close()


@contextmanager
def connect(database, *, writable=False, integrity=False, cancel=None):
    path = local_database(database) if writable else Path(database).expanduser().absolute()
    uri = path.as_uri() + ("?mode=rw" if writable else "?mode=ro")
    connection = sqlite3.connect(uri, uri=True, timeout=5, isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
            raise ValueError("O arquivo nao e um inventario do Thor. Nenhuma conversao automatica foi feita.")
        if connection.execute("PRAGMA user_version").fetchone()[0] != VERSION:
            raise ValueError("Versao de inventario incompativel; use uma versao compativel do Thor.")
        if integrity and connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Inventario corrompido; restaure uma copia valida.")
        if writable:
            connection.execute("PRAGMA synchronous=FULL")
        else:
            connection.execute("PRAGMA query_only=ON")
        if cancel:
            connection.set_progress_handler(lambda: int(cancel.is_set()), 1000)
        yield connection
    finally:
        connection.close()


@contextmanager
def transaction(connection):
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def roots(connection):
    return [dict(row) for row in connection.execute("SELECT * FROM raizes ORDER BY criado_em,id")]


def create_inventory(database, name: str, description="") -> dict:
    if not name.strip():
        raise ValueError("Informe o nome do inventario.")
    path = local_database(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Reserva exclusiva: nunca abre um arquivo existente como banco novo.
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with WriterLock(path):
            db = sqlite3.connect(path)
            try:
                db.executescript("BEGIN IMMEDIATE;" + SCHEMA)
                inventory_id = identifier()
                db.execute("INSERT INTO inventario VALUES (?,?,?,?,?)", (inventory_id, name.strip(), description, now(), "1.0"))
                db.execute(f"PRAGMA application_id={APPLICATION_ID}")
                db.execute(f"PRAGMA user_version={VERSION}")
                db.commit()
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA synchronous=FULL")
            finally:
                db.close()
        return {"id": inventory_id, "banco": str(path)}
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def add_root(database, storage: str, root, label="", policy=None) -> dict:
    if not storage.strip():
        raise ValueError("Informe a identidade declarada do storage.")
    path = Path(root).expanduser().absolute()
    identity = root_identity(path)
    canonical = path.resolve()
    with WriterLock(local_database(database)), connect(database, writable=True, integrity=True) as db:
        existing = roots(db)
        candidate = {"caminho_raiz": str(canonical), "plataforma_origem": "Windows" if os.name == "nt" else "Linux"}
        outside_roots(local_database(database), [candidate])
        for old in existing:
            a, b = os.path.normcase(str(canonical)), os.path.normcase(old["caminho_raiz"])
            try:
                overlap = os.path.commonpath([a, b]) in (a, b)
            except ValueError:
                overlap = False
            if overlap or (identity[1] != "0" and identity == json.loads(old["identidade_json"])):
                raise ValueError("Raizes repetidas, equivalentes ou aninhadas nao sao permitidas.")
        config = policy_options(policy)
        item = {"id": identifier(), "id_inventario": db.execute("SELECT id FROM inventario").fetchone()[0],
                "storage": storage.strip(), "rotulo": label or canonical.name, **candidate,
                "politica_json": json.dumps(config, ensure_ascii=False, sort_keys=True),
                "identidade_json": json.dumps(identity), "criado_em": now()}
        with transaction(db):
            db.execute("INSERT INTO raizes(id,id_inventario,storage,rotulo,caminho_raiz,plataforma_origem,politica_json,identidade_json,criado_em) VALUES (:id,:id_inventario,:storage,:rotulo,:caminho_raiz,:plataforma_origem,:politica_json,:identidade_json,:criado_em)", item)
        return item


def remap_root(database, root_id, new_path, *, confirmed=False):
    if not confirmed:
        raise ValueError("Confirme explicitamente a identidade do storage antes de remapear.")
    path = Path(new_path).expanduser().absolute()
    identity = root_identity(path)
    with WriterLock(local_database(database)), connect(database, writable=True) as db:
        item = db.execute("SELECT * FROM raizes WHERE id=?", (root_id,)).fetchone()
        if item is None:
            raise ValueError("Raiz desconhecida.")
        if db.execute("SELECT 1 FROM execucoes WHERE publicado_em IS NULL AND status IN ('pendente','executando','interrompida','cancelada','falhou') LIMIT 1").fetchone():
            raise ValueError("Resolva ou descarte operacoes recuperaveis antes de remapear.")
        others = [r for r in roots(db) if r["id"] != root_id]
        new = str(path.resolve())
        outside_roots(database, [{"caminho_raiz": new, "plataforma_origem": item["plataforma_origem"]}])
        for other in others:
            if identity[1] != "0" and identity == json.loads(other["identidade_json"]):
                raise ValueError("Novo caminho equivale a outra raiz cadastrada.")
            try:
                a, b = os.path.normcase(new), os.path.normcase(other["caminho_raiz"])
                if os.path.commonpath([a, b]) in (a, b):
                    raise ValueError("Novo caminho sobrepoe outra raiz.")
            except ValueError as exc:
                if "sobrepoe" in str(exc):
                    raise
        with transaction(db):
            db.execute("INSERT INTO eventos_administrativos(id_raiz,registrado_em,tipo,antes_json,depois_json) VALUES (?,?,?,?,?)",
                       (root_id, now(), "remapeamento", json.dumps(dict(item)), json.dumps({"caminho_raiz": new, "identidade": identity})))
            db.execute("UPDATE raizes SET caminho_raiz=?,identidade_json=?,plataforma_origem=?,exige_completo=1 WHERE id=?", (new, json.dumps(identity), "Windows" if os.name == "nt" else "Linux", root_id))
