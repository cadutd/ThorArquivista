"""Cache de hashes para validação, sem escrita no pacote examinado."""
import json

try:
    from .manifest_checkpoint import signature
except ImportError:
    from manifest_checkpoint import signature


class ValidationDigests:
    def __init__(self, checkpoint, digest):
        self.checkpoint, self.digest = checkpoint, digest
        self.seen = {}
        self.reused = 0

    def observe(self, paths):
        for path in paths:
            try:
                self.seen[path] = signature(path)
            except OSError:
                self.seen[path] = None

    def check(self, path, algorithm, context):
        before = signature(path)
        key = json.dumps([context, algorithm, str(path)])
        cached = self.checkpoint.get(key, before) if self.checkpoint else None
        if cached is None:
            actual = self.digest(path, algorithm)
            if signature(path) != before:
                raise RuntimeError(f"Arquivo alterado durante a validação: {path}")
            if self.checkpoint:
                self.checkpoint.save(key, before, actual)
        else:
            actual = cached
            self.reused += 1
        self.seen.setdefault(path, before)
        return actual

    def changed(self):
        for path, before in self.seen.items():
            try:
                if signature(path) != before:
                    return True
            except OSError:
                if before is not None:
                    return True
        return False
