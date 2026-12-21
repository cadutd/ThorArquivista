"""Checkpoint durável e trava exclusiva para geração e verificação de manifestos."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sqlite3
import time


def signature(path: Path) -> list[int]:
    stat = path.stat()
    return [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_dev, stat.st_ino]


def artifacts(output: Path) -> set[Path]:
    return {Path(str(output) + suffix) for suffix in (
        "", ".partial", ".checkpoint.sqlite3", ".checkpoint.sqlite3-journal",
        ".checkpoint.sqlite3-wal", ".checkpoint.sqlite3-shm", ".lock",
    )}


class ManifestCheckpoint:
    def __init__(self, output: Path, configuration: dict, *, resume: bool, batch_size: int = 1, flush_seconds: float = 5.0, enabled: bool = True):
        self.enabled = enabled
        self.output = output
        self.configuration = configuration
        self.resume = resume
        self.connection = None
        self.lock = None
        if batch_size < 1 or flush_seconds <= 0:
            raise ValueError("Parametros invalidos para lote do checkpoint.")
        self.batch_size, self.flush_seconds = batch_size, flush_seconds
        self.pending = {}
        self.last_flush = time.monotonic()

    def __enter__(self):
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.lock = Path(str(self.output) + ".lock").open("a+b")
        try:
            self.lock.seek(0, 2)
            if not self.lock.tell():
                self.lock.write(b"0")
                self.lock.flush()
            self.lock.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.lock.close()
            self.lock = None
            raise RuntimeError("Já existe uma execução ativa para este arquivo de saída.") from exc
        if not self.enabled:
            return self
        try:
            self.connection = sqlite3.connect(str(self.output) + ".checkpoint.sqlite3")
            self.connection.execute("PRAGMA synchronous=FULL")
            self.connection.execute("CREATE TABLE IF NOT EXISTS metadata (configuration TEXT)")
            self.connection.execute("CREATE TABLE IF NOT EXISTS hashes (path TEXT PRIMARY KEY, signature TEXT, digest TEXT)")
            config = json.dumps(self.configuration, sort_keys=True)
            previous = self.connection.execute("SELECT configuration FROM metadata").fetchone()
            if not self.resume or previous != (config,):
                self.connection.execute("DELETE FROM hashes")
                self.connection.execute("DELETE FROM metadata")
                self.connection.execute("INSERT INTO metadata VALUES (?)", (config,))
                self.connection.commit()
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def get(self, relative: str, stat: list[int]) -> str | None:
        if not self.enabled:
            return None
        row = self.pending.get(relative)
        if row is None:
            row = self.connection.execute("SELECT signature, digest FROM hashes WHERE path=?", (relative,)).fetchone()
        if row and json.loads(row[0]) == stat:
            return row[1]
        return None

    def save(self, relative: str, stat: list[int], digest: str):
        if not self.enabled:
            return
        self.pending[relative] = (json.dumps(stat), digest)
        self.flush()

    def flush(self, *, force=False):
        if not self.pending or (not force and len(self.pending) < self.batch_size
                                and time.monotonic() - self.last_flush < self.flush_seconds):
            return
        with self.connection:
            self.connection.executemany("INSERT OR REPLACE INTO hashes VALUES (?, ?, ?)",
                                        ((path, *data) for path, data in self.pending.items()))
        self.pending.clear()
        self.last_flush = time.monotonic()

    def __exit__(self, *exc):
        try:
            if self.connection is not None:
                try:
                    self.flush(force=True)
                finally:
                    self.connection.close()
        finally:
            if self.lock is not None:
                self.lock.close()  # OS releases the lock after process termination too.
