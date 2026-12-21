"""Validacao de escopo e leitura da origem sem escrita. AGPL-3.0-or-later."""
from __future__ import annotations

import ctypes
import fnmatch
import json
import ntpath
import os
from pathlib import Path
import stat


def io_path(path: str | Path) -> str:
    value = os.fspath(path)
    if os.name == "nt" and not value.startswith("\\\\?\\"):
        value = os.path.abspath(value)
        return "\\\\?\\UNC\\" + value[2:] if value.startswith("\\\\") else "\\\\?\\" + value
    return value


def local_database(path: str | Path) -> Path:
    value = Path(path).expanduser().resolve()
    if os.name == "nt":
        drive = value.drive + "\\"
        if str(value).startswith("\\\\") or ctypes.windll.kernel32.GetDriveTypeW(drive) == 4:
            raise ValueError("Use banco SQLite em disco local; SMB/NFS nao e suportado.")
    elif Path("/proc/mounts").exists():
        selected = (0, "")
        for line in Path("/proc/mounts").read_text().splitlines():
            fields = line.split()
            if len(fields) >= 3:
                mount = fields[1].replace("\\040", " ")
                if str(value) == mount or str(value).startswith(mount.rstrip("/") + "/"):
                    selected = max(selected, (len(mount), fields[2]))
        if selected[1] in ("nfs", "nfs4", "cifs", "smbfs", "sshfs", "fuse.sshfs"):
            raise ValueError("Use banco SQLite em disco local; SMB/NFS nao e suportado.")
    return value


def outside_roots(output: str | Path, roots) -> Path:
    """Nao consulta o sistema de arquivos das raizes (inclusive em consulta offline)."""
    target = Path(os.path.abspath(os.path.expanduser(os.fspath(output))))
    roots = tuple(roots)
    for resolve in (False, True):
        if resolve:
            target = target.resolve()
        for root in roots:
            source = root["caminho_raiz"]
            module = ntpath if root["plataforma_origem"] == "Windows" else os.path
            try:
                a, b = module.normcase(str(target)), module.normcase(source)
                if module.commonpath([a, b]) == b:
                    raise ValueError("Banco, auxiliares e saidas devem ficar fora das raizes inventariadas.")
            except ValueError as exc:
                if "fora das raizes" in str(exc):
                    raise
    return target


def metadata(info: os.stat_result) -> dict:
    return {
        "tamanho_bytes": info.st_size, "mtime_ns": info.st_mtime_ns,
        "ctime_ns": info.st_ctime_ns, "data_criacao_ns": getattr(info, "st_birthtime_ns", None),
        "id_dispositivo": str(info.st_dev) if info.st_dev else None,
        "id_arquivo_origem": str(info.st_ino) if info.st_ino else None,
        "quantidade_links": getattr(info, "st_nlink", None),
    }


def signature(data: dict) -> list:
    # Python/Windows pode fornecer ctime de criacao em stat e ChangeTime em
    # fstat. Birthtime + identidade + mtime sao os campos comparaveis ali.
    keys = ("tamanho_bytes", "mtime_ns", "data_criacao_ns", "id_dispositivo", "id_arquivo_origem")
    if os.name != "nt":
        keys += ("ctime_ns",)
    return [data.get(key) for key in keys]


def reusable(before: dict | None, after: dict) -> bool:
    return bool(before and before.get("status") == "presente" and before.get("sha256")
                and after.get("id_dispositivo") and after.get("id_arquivo_origem")
                and signature(before) == signature(after))


def is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 1024)


def root_identity(path: Path) -> list:
    info = os.stat(io_path(path), follow_symlinks=False)
    if is_link(info) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("A raiz deve ser um diretorio real, nao um link ou ponto de reanalise.")
    return [str(info.st_dev), str(info.st_ino)]


def key_for(relative: str, policy: dict) -> str:
    # Nomes Linux podem conter barra invertida literal.
    if relative.startswith("/") or any(part in ("", ".", "..") for part in relative.split("/")):
        raise ValueError("Caminho relativo invalido.")
    return relative if policy.get("case_sensitive", True) else relative.casefold()


def policy_options(policy: dict | None = None) -> dict:
    policy = dict(policy or {})
    allowed = {"case_sensitive", "ignore_hidden", "exclude", "exclude_extensions"}
    if policy.keys() - allowed:
        raise ValueError("Politica de selecao desconhecida.")
    result = {"case_sensitive": os.name != "nt", "ignore_hidden": False,
              "exclude": [], "exclude_extensions": []}
    result.update(policy)
    if not isinstance(result["case_sensitive"], bool) or not isinstance(result["ignore_hidden"], bool):
        raise ValueError("Flags de politica devem ser booleanas.")
    for name in ("exclude", "exclude_extensions"):
        if not isinstance(result[name], list) or not all(isinstance(item, str) for item in result[name]):
            raise ValueError("Exclusoes devem ser listas de textos.")
    return result


def excluded(relative: str, name: str, info: os.stat_result, policy: dict) -> bool:
    if policy["ignore_hidden"] and (name.startswith(".") or getattr(info, "st_file_attributes", 0) & 2):
        return True
    path, base = relative, name
    patterns = policy["exclude"]
    extensions = policy["exclude_extensions"]
    if not policy["case_sensitive"]:
        path, base = path.casefold(), base.casefold()
        patterns, extensions = [p.casefold() for p in patterns], [p.casefold() for p in extensions]
    return any(fnmatch.fnmatchcase(path, pattern) or fnmatch.fnmatchcase(base, pattern)
               or (pattern.endswith("/**") and path == pattern[:-3]) for pattern in patterns) or (
                   Path(base).suffix.lstrip(".") in [ext.lstrip(".") for ext in extensions])


def open_source(root: Path, relative: str, expected: dict):
    """Abre somente leitura e rejeita escapes por troca de links/identidade."""
    if os.name != "nt" and os.open in os.supports_dir_fd:
        current = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            parts = relative.split("/")
            for part in parts[:-1]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current)
                os.close(current)
                current = child
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=current)
        finally:
            os.close(current)
    else:
        fd = os.open(io_path(root / relative), os.O_RDONLY | getattr(os, "O_BINARY", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or signature(metadata(info)) != signature(expected):
            raise OSError("Identidade do arquivo aberto mudou.")
        if os.name == "nt":
            import msvcrt
            from ctypes import wintypes
            function = ctypes.windll.kernel32.GetFinalPathNameByHandleW
            function.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
            function.restype = wintypes.DWORD
            buffer = ctypes.create_unicode_buffer(32768)
            length = function(msvcrt.get_osfhandle(fd), buffer, len(buffer), 0)
            if not length or length >= len(buffer):
                raise OSError("Nao foi possivel confirmar o caminho do arquivo aberto.")
            opened = buffer.value
            declared = io_path(root / relative)
            if ntpath.normcase(opened) != ntpath.normcase(declared):
                raise OSError("Arquivo aberto fora do caminho autorizado.")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
