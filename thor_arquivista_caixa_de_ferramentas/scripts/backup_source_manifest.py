"""Complete source hashes for resuming one backup, independently of per-file journals."""
from __future__ import annotations

import hashlib
import json

try:
    from .backup_common import write_json
except ImportError:
    from backup_common import write_json


class SourceManifest:
    def __init__(self, path, *, execution, plan, algorithm, reference=None, fallback=None):
        self.path = path
        self.header = {"version": 1, "execution": execution, "plan": plan, "algorithm": algorithm}
        self.fallback = fallback
        self.entries = {}
        self.reference = None
        self.problem = None
        self.reused = self.calculated = 0
        if reference:
            try:
                if reference.get("file") != path.name:
                    raise ValueError("referencia incompativel")
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != reference.get("sha256"):
                    raise ValueError("checksum divergente")
                data = json.loads(raw)
                if any(data.get(key) != value for key, value in self.header.items()):
                    raise ValueError("execucao, plano ou algoritmo incompativel")
                entries = data["entries"]
                if not isinstance(entries, dict):
                    raise ValueError("entradas invalidas")
                size = hashlib.new(algorithm).digest_size * 2
                for key, entry in entries.items():
                    digest, stat = entry["digest"], entry["signature"]
                    if (not isinstance(key, str) or not key or key.startswith("/") or ".." in key.split("/")
                            or not isinstance(digest, str) or len(digest) != size
                            or any(char not in "0123456789abcdef" for char in digest)
                            or not isinstance(stat, list) or len(stat) != 5
                            or any(type(item) is not int for item in stat)):
                        raise ValueError("entrada invalida")
                self.entries, self.reference = entries, reference
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                self.problem = str(exc)

    def get(self, key, stat):
        previous = self.entries.get(key)
        digest = previous["digest"] if previous and previous["signature"] == stat else None
        if digest is None and self.fallback:
            digest = self.fallback.get(key, stat)
        if digest is not None:
            self.reused += 1
        else:
            self.calculated += 1
        return digest

    def save(self, key, stat, digest):
        if self.fallback:
            self.fallback.save(key, stat, digest)

    def publish(self, entries, signatures):
        records = {key: {"digest": digest, "signature": signatures[key]} for key, digest in entries.items()}
        if self.reference is not None and records == self.entries:
            return self.reference
        write_json(self.path, dict(self.header, entries=records))
        self.reference = {"file": self.path.name, "sha256": hashlib.sha256(self.path.read_bytes()).hexdigest()}
        self.entries = records
        return self.reference
