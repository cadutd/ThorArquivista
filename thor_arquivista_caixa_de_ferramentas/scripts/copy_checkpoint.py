"""Checkpoint por destino e publicação de cada arquivo somente após conferir a cópia."""
import json
import os
from pathlib import Path
import shutil
import stat
import uuid

try:
    from .manifest_checkpoint import ManifestCheckpoint
except ImportError:
    from manifest_checkpoint import ManifestCheckpoint


def overlaps(first, second):
    return first == second or first in second.parents or second in first.parents


def control_directory(destination):
    return Path(str(destination) + ".thor-copy")


def validate_paths(source, destinations):
    source = Path(source).resolve()
    if not source.is_dir():
        raise ValueError(f"Pasta de origem inválida: {source}")
    destinations = list(dict.fromkeys(Path(path).resolve() for path in destinations))
    if not destinations:
        raise ValueError("Informe ao menos um destino.")
    controls = [control_directory(path) for path in destinations]
    for index, destination in enumerate(destinations):
        if overlaps(source, destination):
            raise ValueError("Origem e destinos não podem se sobrepor.")
        if destination.exists() and not destination.is_dir():
            raise ValueError(f"Destino não é pasta: {destination}")
        for other in destinations[index + 1:]:
            if overlaps(destination, other):
                raise ValueError("Destinos não podem se sobrepor.")
    for control in controls:
        if control.is_symlink() or any(overlaps(control.resolve(), data) for data in [source, *destinations]):
            raise ValueError("A área de controle não pode se sobrepor aos dados.")
        if control.exists() and (not control.is_dir() or
                (any(control.iterdir()) and not (control / "owner.json").is_file())):
            raise ValueError(f"Área de controle já contém dados não reconhecidos: {control}")
    return source, destinations


def atomic_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".partial")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


class CopyCheckpoint:
    def __init__(self, source, destination, *, resume, checkpoint_enabled=True):
        if resume and not checkpoint_enabled:
            raise ValueError("Protecao desabilitada: use --restart para copiar novamente.")
        self.destination = destination
        self.directory = control_directory(destination)
        self.source = source
        self.store = ManifestCheckpoint(self.directory / "copy", {
            "operation": "REPLICATE", "source": str(source), "destination": str(destination),
        }, resume=resume, enabled=checkpoint_enabled)

    def __enter__(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        owner = self.directory / "owner.json"
        expected = {"operation": "REPLICATE", "destination": str(self.destination)}
        if owner.exists():
            if json.loads(owner.read_text(encoding="utf-8")) != expected:
                raise ValueError("Área de controle incompatível; dados preservados.")
        else:
            atomic_text(owner, json.dumps(expected))
        try:
            self.store.__enter__()
            self.db = self.store.connection
            if self.db is not None:
                self.db.execute("CREATE TABLE IF NOT EXISTS temporary_files (path TEXT PRIMARY KEY)")
                self.db.commit()
                self._clean_temporary_files()
            self.destination.mkdir(parents=True, exist_ok=True)
            return self
        except BaseException:
            self.store.__exit__(None, None, None)
            raise

    def _clean_temporary_files(self):
        for (name,) in self.db.execute("SELECT path FROM temporary_files").fetchall():
            path = Path(name)
            if (not path.name.startswith(".thor-copy-") or path.is_symlink()
                    or not path.resolve().is_relative_to(self.destination)):
                raise ValueError("Arquivo temporário incompatível com o destino; preservado.")
            try:
                path.unlink(missing_ok=True)
            except PermissionError:
                path.chmod(path.stat().st_mode | stat.S_IWRITE)
                path.unlink()
        self.db.execute("DELETE FROM temporary_files")
        self.db.commit()

    def target(self, relative):
        path = self.destination / relative
        if not path.resolve().is_relative_to(self.destination):
            raise ValueError(f"Caminho de destino aponta para fora da pasta: {path}")
        return path

    def copy(self, source, relative, expected, source_signature, *, digest, signature):
        target = self.target(relative)
        if target.is_file():
            cached = self.store.get("copy:" + relative, source_signature + signature(target))
            if cached == expected:
                return True
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".thor-copy-{uuid.uuid4().hex}.partial")
        if self.db is not None:
            self.db.execute("INSERT INTO temporary_files VALUES (?)", (str(temporary),))
            self.db.commit()
        try:
            with source.open("rb") as original, temporary.open("xb") as output:
                shutil.copyfileobj(original, output, length=1024 * 1024)
                output.flush()
                os.fsync(output.fileno())
            shutil.copystat(source, temporary)
            if digest(temporary) != expected or signature(source) != source_signature:
                raise RuntimeError(f"Falha de integridade durante a cópia: {source}")
            previous_mode = target.stat().st_mode if target.exists() else None
            readonly = previous_mode is not None and not (previous_mode & stat.S_IWRITE)
            if readonly:
                if source.samefile(target):
                    raise ValueError("Origem e destino compartilham o mesmo arquivo somente leitura; preservados.")
                target.chmod(previous_mode | stat.S_IWRITE)
            try:
                temporary.replace(target)
            except BaseException:
                if readonly and target.exists():
                    target.chmod(previous_mode)
                raise
            self.store.save("copy:" + relative, source_signature + signature(target), expected)
            if self.db is not None:
                self.db.execute("DELETE FROM temporary_files WHERE path=?", (str(temporary),))
                self.db.commit()
            return False
        finally:
            if self.db is None and temporary.exists():
                temporary.chmod(temporary.stat().st_mode | stat.S_IWRITE)
                temporary.unlink()

    def __exit__(self, *exc):
        self.store.__exit__(*exc)
