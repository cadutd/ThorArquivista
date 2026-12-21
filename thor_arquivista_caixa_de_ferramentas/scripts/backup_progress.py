# Thor Arquivista - Copyright (C) 2025-2026 Carlos Eduardo Carvalho Amand
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Registros incrementais do checkpoint; o diario protege copias nao agregadas."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import time

BATCH_SIZE = 500
FLUSH_SECONDS = 5.0


class BackupProgress:
    def __init__(self, path: Path, execution: str, configuration: str):
        self.connection = sqlite3.connect(path)
        self.pending = {}
        self.last_flush = time.monotonic()
        try:
            self.connection.execute("PRAGMA synchronous=FULL")
            version = self.connection.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("Versao desconhecida do checkpoint de progresso.")
            self.connection.execute("CREATE TABLE IF NOT EXISTS progress_metadata (execution TEXT, configuration TEXT)")
            self.connection.execute("CREATE TABLE IF NOT EXISTS progress_rows (path TEXT PRIMARY KEY, data TEXT NOT NULL)")
            previous = self.connection.execute("SELECT execution,configuration FROM progress_metadata").fetchone()
            if previous != (execution, configuration):
                self.connection.execute("DELETE FROM progress_rows")
                self.connection.execute("DELETE FROM progress_metadata")
                self.connection.execute("INSERT INTO progress_metadata VALUES (?,?)", (execution, configuration))
            self.connection.execute("PRAGMA user_version=1")
            self.connection.commit()
        except BaseException:
            self.connection.close()
            raise

    def rows(self):
        return [json.loads(row[0]) for row in self.connection.execute("SELECT data FROM progress_rows ORDER BY rowid")]

    def save(self, row):
        self.pending[row["path"]] = json.dumps(row, ensure_ascii=False)
        self.flush()

    def flush(self, *, force=False):
        if not self.pending or (not force and len(self.pending) < BATCH_SIZE
                                and time.monotonic() - self.last_flush < FLUSH_SECONDS):
            return
        with self.connection:
            self.connection.executemany("INSERT INTO progress_rows VALUES (?,?) ON CONFLICT(path) DO UPDATE SET data=excluded.data",
                                        self.pending.items())
        self.pending.clear()
        self.last_flush = time.monotonic()

    def close(self):
        try:
            self.flush(force=True)
        finally:
            self.connection.close()
