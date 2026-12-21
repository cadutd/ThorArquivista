"""Construção retomável em área de trabalho, com publicação e movimentação seguras."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import uuid

try:
    from .manifest_checkpoint import ManifestCheckpoint, signature
except ImportError:
    from manifest_checkpoint import ManifestCheckpoint, signature


def identity(path):
    stat = path.stat()
    return [stat.st_dev, stat.st_ino]


def validate_paths(src, dst):
    if src == dst or src in dst.parents or dst in src.parents:
        raise ValueError("Origem e destino não podem se sobrepor.")
    if dst.is_symlink():
        raise ValueError("O destino do pacote não pode ser um link simbólico.")


class BagSession:
    def __init__(self, src, dst, configuration, *, resume, restart, select, digest, checkpoint_enabled=True):
        if resume and not checkpoint_enabled:
            raise ValueError("Construcao sem checkpoint: use --restart em vez de --resume.")
        self.checkpoint_enabled = checkpoint_enabled
        self.records = {}
        self.src, self.dst, self.config = src, dst, configuration
        self.resume, self.restart = resume, restart
        self.select, self.digest = select, digest
        self.store = ManifestCheckpoint(Path(str(dst) + ".bagit"), {"operation": "BUILD_BAG"}, resume=True, enabled=checkpoint_enabled)

    def __enter__(self):
        try:
            self.store.__enter__()
            self.db = self.store.connection
            previous = None
            if self.checkpoint_enabled:
                self.db.execute("CREATE TABLE IF NOT EXISTS bag_state (value TEXT)")
                self.db.execute("CREATE TABLE IF NOT EXISTS bag_files (path TEXT PRIMARY KEY, value TEXT)")
                previous = self.db.execute("SELECT value FROM bag_state").fetchone()
                previous = json.loads(previous[0]) if previous else None
            if previous:
                self._check_stage(previous)
                if previous["phase"] == "publishing":
                    self.state = previous
                    self._recover_publication()
                    previous = self.state
            if self.resume and previous:
                if previous["src"] != str(self.src) or previous["config"] != self.config:
                    raise ValueError("Configuração diferente do checkpoint. Use Reiniciar.")
                self.state = previous
                self.work = Path(previous["stage"]) if previous["phase"] == "building" else self.dst
                if not self.work.is_dir():
                    raise RuntimeError("Área do checkpoint indisponível; os dados não foram removidos.")
                if previous["phase"] != "building" and identity(self.dst) != previous["published_identity"]:
                    raise RuntimeError("O destino foi substituído fora desta execução.")
                if previous["phase"] == "building":
                    selected = set(self.select())
                    old = set(previous["inventory"])
                    missing = old - selected - set(previous["fallback"])
                    if missing:
                        raise RuntimeError("Arquivos da origem foram removidos. Use Reiniciar para refazer a seleção.")
                    self.state["inventory"] = sorted(old | selected)
                    self.save()
            else:
                if previous and not self.restart:
                    raise RuntimeError("Existe um checkpoint. Use --resume ou --restart.")
                base_identity = None
                if self.dst.exists():
                    if not self.dst.is_dir() or self.dst.is_symlink():
                        raise RuntimeError("Destino inválido para o pacote.")
                    if any(self.dst.iterdir()):
                        known = previous and previous["src"] == str(self.src) and identity(self.dst) in (
                            previous.get("published_identity"), previous.get("base_identity"))
                        if not known:
                            if not self.checkpoint_enabled:
                                raise RuntimeError("Sem checkpoint: o destino deve estar vazio. Escolha outro nome; o pacote existente foi preservado.")
                            raise RuntimeError("Destino não vazio não pertence a este checkpoint; preservado.")
                    base_identity = identity(self.dst)
                fallback = {}
                if previous and previous["src"] == str(self.src) and previous["config"]["mode"] == "move":
                    fallback.update(previous.get("fallback", {}))
                    if previous["phase"] in ("published", "complete"):
                        for relative in previous["inventory"]:
                            record = self.record(relative)
                            if record and not (self.src / relative).exists():
                                fallback[relative] = {"path": str(self.dst / "data" / relative), "digest": record["digest"]}
                if self.config["mode"] != "move" and fallback:
                    raise RuntimeError("Retome a movimentação original antes de alterar o modo.")
                inventory = sorted(set(self.select()) | set(fallback))
                if not inventory:
                    raise RuntimeError("Nenhum arquivo elegível encontrado na pasta fonte.")
                self.work = self.dst.parent / f".{self.dst.name}.bagit-work-{uuid.uuid4().hex}"
                self.work.mkdir()
                self.state = {"version": 1, "src": str(self.src), "dst": str(self.dst),
                              "config": self.config, "stage": str(self.work), "stage_identity": identity(self.work),
                              "phase": "building", "inventory": inventory, "fallback": fallback,
                              "base_identity": base_identity}
                if self.checkpoint_enabled:
                    self.db.execute("DELETE FROM bag_files")
                self.save()
            return self
        except BaseException:
            self.store.__exit__(None, None, None)
            raise

    def _check_stage(self, state):
        stage = Path(state["stage"])
        if (state["dst"] != str(self.dst) or stage.parent != self.dst.parent
                or not stage.name.startswith(f".{self.dst.name}.bagit-work-") or stage.is_symlink()):
            raise RuntimeError("Checkpoint incompatível com o destino; dados preservados.")
        if stage.exists() and identity(stage) != state["stage_identity"]:
            raise RuntimeError("Área de trabalho substituída; dados preservados.")
        for relative in state["inventory"]:
            if (relative.startswith(("/", "\\")) or ":" in relative
                    or ".." in Path(relative).parts or Path(relative).is_absolute()):
                raise RuntimeError("Caminho inválido no checkpoint; dados preservados.")

    def save(self):
        if not self.checkpoint_enabled:
            return
        self.db.execute("DELETE FROM bag_state")
        self.db.execute("INSERT INTO bag_state VALUES (?)", (json.dumps(self.state, ensure_ascii=False),))
        self.db.commit()

    def record(self, relative):
        if not self.checkpoint_enabled:
            return self.records.get(relative)
        row = self.db.execute("SELECT value FROM bag_files WHERE path=?", (relative,)).fetchone()
        return json.loads(row[0]) if row else None

    def source(self, relative):
        original = self.src / relative
        if original.exists():
            return original
        fallback = self.state["fallback"].get(relative)
        if fallback:
            return Path(fallback["path"])
        raise FileNotFoundError(f"Arquivo da origem indisponível: {original}")

    def transfer(self, relative, *, force=False):
        source = self.source(relative)
        target = self.work / "data" / relative
        before = signature(source)
        record = self.record(relative)
        if (not force and record and record["source_signature"] == before
                and target.is_file() and signature(target) == record["data_signature"]):
            return target, True
        expected = self.digest(source, self.config["algo"])
        if signature(source) != before:
            raise RuntimeError(f"Origem alterada durante a leitura: {source}")
        fallback = self.state["fallback"].get(relative)
        if fallback and source != self.src / relative and expected != fallback["digest"]:
            raise RuntimeError(f"Cópia de recuperação alterada: {source}")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary_dir = Path(str(self.work) + ".transfers")
        temporary_dir.mkdir(exist_ok=True)
        temporary = temporary_dir / uuid.uuid4().hex
        linked = False
        if self.config["mode"] == "link":
            try:
                os.link(source, temporary)
                linked = True
            except OSError:
                pass
        if not linked:
            shutil.copyfile(source, temporary)
            with temporary.open("r+b") as stream:
                os.fsync(stream.fileno())
            shutil.copystat(source, temporary)
        actual = self.digest(temporary, self.config["algo"])
        after = signature(source)
        stable = (before == after or (self.config["mode"] == "link" and before[:2] + before[3:] == after[:2] + after[3:]))
        if actual != expected or not stable:
            raise RuntimeError(f"Falha de integridade na transferência: {source}")
        temporary.replace(target)
        record = {"source_signature": after, "data_signature": signature(target),
                  "digest": actual, "size": target.stat().st_size,
                  "original_signature": after if source == self.src / relative else None}
        if self.checkpoint_enabled:
            self.db.execute("INSERT OR REPLACE INTO bag_files VALUES (?, ?)", (relative, json.dumps(record)))
            self.db.commit()
        else:
            self.records[relative] = record
        return target, False

    def check_stable(self):
        selected = set(self.select()) | set(self.state["fallback"])
        if selected != set(self.state["inventory"]):
            raise RuntimeError("A seleção da origem mudou; retome ou reinicie a construção.")
        for relative in self.state["inventory"]:
            record = self.record(relative)
            source = self.source(relative)
            target = self.work / "data" / relative
            source_now, target_now = signature(source), signature(target)
            if source_now != record["source_signature"] or target_now != record["data_signature"]:
                def same_except_ctime(before, after):
                    return before[:2] + before[3:] == after[:2] + after[3:]
                # Creating another hardlink changes ctime for every path to that inode.
                if (self.config["mode"] == "link"
                        and same_except_ctime(record["source_signature"], source_now)
                        and same_except_ctime(record["data_signature"], target_now)
                        and self.digest(source, self.config["algo"]) == record["digest"]
                        and self.digest(target, self.config["algo"]) == record["digest"]):
                    continue
                action = "Retome" if self.checkpoint_enabled else "Reinicie"
                raise RuntimeError(f"Arquivo alterado durante a construção: {relative}. {action} para atualizar.")

    def _recover_publication(self):
        stage = Path(self.state["stage"])
        if self.dst.exists() and not stage.exists():
            if identity(self.dst) != self.state["stage_identity"]:
                raise RuntimeError("Destino alterado durante a publicação; dados preservados.")
            self.state["phase"] = "published"
            self.state["published_identity"] = identity(self.dst)
            self.save()
        elif stage.exists():
            backup = Path(self.state["backup"])
            if backup.exists() and not self.dst.exists():
                for fallback in self.state["fallback"].values():
                    try:
                        relative = Path(fallback["path"]).relative_to(self.dst)
                    except ValueError:
                        continue
                    fallback["path"] = str(backup / relative)
            self.state["phase"] = "building"
            self.save()

    def publish(self):
        self.check_stable()
        self.state["phase"] = "publishing"
        backup = Path(self.state.get("backup") or str(self.dst) + f".bagit-previous-{uuid.uuid4().hex}")
        self.state["backup"] = str(backup)
        self.save()
        if self.dst.exists():
            if identity(self.dst) != self.state["base_identity"] or backup.exists():
                raise RuntimeError("Destino alterado por outra execução; dados preservados.")
            self.dst.rename(backup)
        self.work.rename(self.dst)
        self.state["phase"] = "published"
        self.state["published_identity"] = identity(self.dst)
        self.work = self.dst
        self.save()

    def finish(self, validate):
        if not validate(self.dst).is_valid:
            raise RuntimeError("Pacote publicado não passou na validação; origem preservada.")
        if self.config["mode"] == "move":
            for relative in self.state["inventory"]:
                original = self.src / relative
                record = self.record(relative)
                if original.exists():
                    if signature(original) != record["original_signature"]:
                        raise RuntimeError(f"Origem mudou após a publicação; arquivo preservado: {original}")
                    original.unlink()
        self.state["phase"] = "complete"
        self.save()

    def __exit__(self, *exc):
        self.store.__exit__(*exc)
