"""Trava de repositório e operações recuperáveis do Backup Preservacional."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import uuid

try:
    from .backup_common import digest_file, read_json, write_json, read_source_manifests, write_source_manifests, load_plan, normalize_sources, destination, plan_name, validate_source_paths, utc_now
    from .manifest_checkpoint import signature
except ImportError:
    from backup_common import digest_file, read_json, write_json, read_source_manifests, write_source_manifests, load_plan, normalize_sources, destination, plan_name, validate_source_paths, utc_now
    from manifest_checkpoint import signature

PAUSED_EXIT = 75


def fingerprint(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def freeze_plan(path):
    path = Path(path).resolve()
    plan = load_plan(path)
    graceful_only(plan)
    plan["name"] = plan_name(plan, path)
    plan["destination"] = str(destination(plan))
    plan["sources"] = [dict(source, path=str(Path(source["path"]).resolve())) for source in normalize_sources(plan)]
    validate_source_paths(Path(plan["destination"]), plan["sources"])
    return plan


def job_destination(job_type, params):
    if job_type == "BACKUP_PLAN":
        plan = params.get("plan_snapshot") or freeze_plan(params["config"])
        return destination(plan)
    return Path(params.get("destino") or params["destination"]).resolve()


def job_state_path(job_type, params, job_id):
    dest = job_destination(job_type, params)
    if job_type == "BACKUP_PLAN":
        plan = params.get("plan_snapshot") or freeze_plan(params["config"])
        name = plan_name(plan, Path(params["config"]))
        return dest / "thor-backup/checkpoints" / f"{name}.state.json"
    return dest / "thor-backup/checkpoints" / f"verify-{job_id}.state.json"



def graceful_only(plan):
    opts = plan.get("options") or plan.get("opcoes") or {}
    flag = opts.get("disable_abrupt_recovery", False)
    if not isinstance(flag, bool):
        raise ValueError("disable_abrupt_recovery deve ser booleano.")
    return flag


def job_control_path(params, job_id):
    state = job_state_path("BACKUP_PLAN", params, job_id)
    return state.with_name(state.name + ".control-" + str(job_id) + ".json")


def update_job_state(job_type, params, job_id, status):
    path = job_state_path(job_type, params, job_id)
    state = read_json(path)
    if not state or state.get("job_id") != job_id or state.get("status") in ("COMPLETED", "COMPLETED_WITH_DIVERGENCES"):
        return False
    state.update(status=status, updated_at=utc_now())
    write_json(path, state)
    return True


class RepositoryLock:
    def __init__(self, destination):
        self.path = Path(destination) / "thor-backup/checkpoints/repository.lock"
        self.stream = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = self.path.open("a+b")
        if self.stream.seek(0, 2) == 0:
            self.stream.write(b"0")
            self.stream.flush()
        self.stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.stream.close()
            raise RuntimeError("Já existe uma operação ativa neste repositório de backup.") from exc
        return self

    def __exit__(self, *exc):
        self.stream.close()


def durable_file(path):
    mode = path.stat().st_mode
    try:
        if not mode & stat.S_IWRITE:
            path.chmod(mode | stat.S_IWRITE)
        with path.open("r+b") as stream:
            os.fsync(stream.fileno())
    finally:
        path.chmod(mode)


def replace_file(temporary, target):
    mode = target.stat().st_mode if target.exists() else None
    readonly = mode is not None and not mode & stat.S_IWRITE
    if readonly:
        target.chmod(mode | stat.S_IWRITE)
    try:
        temporary.replace(target)
    except BaseException:
        if readonly and target.exists():
            target.chmod(mode)
        raise


class BackupTransactions:
    def __init__(self, destination, algorithm, *, journal=True):
        self.journal = journal
        self.dest, self.algo = Path(destination), algorithm
        self.tb = self.dest / "thor-backup"
        self.directory = self.tb / "checkpoints/operations"

    def mark(self, path, operation, phase):
        operation["phase"] = phase
        if self.journal:
            write_json(path, operation)

    def validate(self, operation):
        relative = operation["relative"]
        if relative.startswith(("/", "\\")) or ":" in relative or ".." in Path(relative).parts:
            raise ValueError("Caminho inválido no diário de backup.")
        target = self.dest / relative
        temporary = Path(operation["temporary"])
        archive = Path(operation["archive"]) if operation.get("archive") else None
        if (not target.resolve().is_relative_to(self.dest) or target.is_symlink()
                or temporary.parent != target.parent or not temporary.name.startswith(".thor-backup-")):
            raise ValueError("Operação de backup fora do repositório; arquivos preservados.")
        if archive and (not archive.resolve().is_relative_to(self.tb) or archive.is_symlink()):
            raise ValueError("Versão anterior fora do repositório; arquivos preservados.")
        return target, temporary, archive

    def install(self, path, operation):
        target, temporary, archive = self.validate(operation)
        expected, old = operation["expected"], operation["old_actual"]
        actual = digest_file(target, operation["algorithm"]) if target.is_file() else None
        # The process may have stopped immediately after rename and before recording it.
        if operation["phase"] in ("versioned", "published") and actual == expected:
            if operation["phase"] != "published":
                self.mark(path, operation, "published")
            return
        if not temporary.is_file() or digest_file(temporary, operation["algorithm"]) != expected:
            if actual != old:
                raise RuntimeError("Operação interrompida com destino inesperado; dados preservados.")
            if temporary.exists():
                temporary.chmod(temporary.stat().st_mode | stat.S_IWRITE)
                temporary.unlink()
            self.mark(path, operation, "aborted")
            return
        if actual != old:
            raise RuntimeError("Destino alterado durante o backup; dados preservados.")
        if archive and actual is not None:
            archive.parent.mkdir(parents=True, exist_ok=True)
            if archive.exists():
                if digest_file(archive, operation["algorithm"]) != old:
                    raise RuntimeError("Versão anterior já existe com conteúdo diferente; preservada.")
            else:
                archive_temp = archive.with_name(archive.name + ".partial")
                if archive_temp.exists():
                    archive_temp.chmod(archive_temp.stat().st_mode | stat.S_IWRITE)
                shutil.copy2(target, archive_temp)
                durable_file(archive_temp)
                if digest_file(archive_temp, operation["algorithm"]) != old:
                    raise RuntimeError("Falha ao conferir a versão anterior.")
                archive_temp.replace(archive)
        self.mark(path, operation, "versioned")
        if target.is_file() and digest_file(target, operation["algorithm"]) != old:
            raise RuntimeError("Destino alterado antes da publicação; arquivos preservados.")
        replace_file(temporary, target)
        self.mark(path, operation, "published")

    def apply(self, source, relative, expected, previous, execution, copy):
        target = self.dest / relative
        if target.is_symlink() or not target.resolve().is_relative_to(self.dest):
            raise ValueError("Destino do arquivo aponta para fora do backup.")
        target.parent.mkdir(parents=True, exist_ok=True)
        before = signature(source)
        old = digest_file(target, self.algo) if target.is_file() else None
        token = uuid.uuid4().hex
        archive = None
        if old is not None:
            area = "versoes" if previous and old == previous else "quarentena"
            archive = self.tb / area / execution / relative
            if archive.exists():
                archive = self.tb / area / f"{execution}-{token}" / relative
        temporary = target.with_name(f".thor-backup-{token}.partial")
        operation = {"relative": relative, "expected": expected, "old_actual": old,
                     "source": str(source), "previous": previous,
                     "archive": str(archive) if archive else None, "temporary": str(temporary),
                     "algorithm": self.algo, "execution": execution, "phase": "prepared"}
        path = self.directory / f"{token}.json"
        self.mark(path, operation, "prepared")
        copy(source, temporary)
        durable_file(temporary)
        self.mark(path, operation, "copied")
        if digest_file(temporary, self.algo) != expected or signature(source) != before:
            raise RuntimeError(f"Hash divergente ou origem alterada após cópia: {relative}")
        self.mark(path, operation, "verified")
        self.install(path, operation)
        return path, operation

    def commit(self, path, operation):
        self.mark(path, operation, "committed")

    def recover(self):
        recovered, pending, manifests = [], [], {}
        for path in sorted(self.directory.glob("*.json")):
            operation = read_json(path)
            if operation.get("phase") == "committed":
                recovered.append(operation)
                continue
            if operation.get("phase") == "aborted":
                continue
            self.validate(operation)
            self.install(path, operation)
            if operation["phase"] == "published":
                algorithm = operation["algorithm"]
                if algorithm not in manifests:
                    manifests[algorithm] = read_source_manifests(self.dest, algorithm)
                manifests[algorithm][operation["relative"]] = operation["expected"]
                pending.append((path, operation))
                recovered.append(operation)
        # O diario continua publicado ate TODOS os manifestos estarem duraveis.
        # Interrupcao entre manifestos ou commits pode repetir esta agregacao.
        for algorithm, current in manifests.items():
            names = {op["relative"].split("/", 1)[0] for _, op in pending if op["algorithm"] == algorithm}
            selected = {key: value for key, value in current.items() if key.split("/", 1)[0] in names}
            write_source_manifests(self.tb / "manifests", selected, algorithm, names)
        for path, operation in pending:
            self.commit(path, operation)
        return recovered
