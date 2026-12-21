"""Controle de processos do worker, sem cooperação dos scripts executados."""
from __future__ import annotations

import os
import signal
import subprocess
from pathlib import Path


def process_identity(pid):
    """PID + nascimento do processo; None se terminou. Nao inicia processos."""
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return None
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        handle = kernel.OpenProcess(0x00101000, False, pid)  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
        if not handle:
            error = ctypes.get_last_error()
            if error == 87:  # PID inexistente
                return None
            raise ctypes.WinError(error)
        try:
            result = kernel.WaitForSingleObject(handle, 0)
            if result == 0:
                return None
            if result != 258:  # WAIT_TIMEOUT = processo ainda ativo
                raise ctypes.WinError(ctypes.get_last_error())
            created, exited, system, user = (wintypes.FILETIME() for _ in range(4))
            if not kernel.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited), ctypes.byref(system), ctypes.byref(user)):
                raise ctypes.WinError(ctypes.get_last_error())
            started = str((created.dwHighDateTime << 32) | created.dwLowDateTime)
            return {"pid": pid, "started": started}
        finally:
            kernel.CloseHandle(handle)
    if Path("/proc/sys/kernel/random/boot_id").exists():
        try:
            data = Path(f"/proc/{pid}/stat").read_text()
        except (FileNotFoundError, ProcessLookupError):
            return None
        fields = data.rsplit(") ", 1)[1].split()
        if fields[0] in ("Z", "X"):
            return None
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        return {"pid": pid, "started": boot + ":" + fields[19]}
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return None
    return {"pid": pid, "started": None}


def process_matches(identity):
    """True ativo, False ausente/reutilizado, None se a verificacao e inconclusiva."""
    if not isinstance(identity, dict) or not identity.get("pid"):
        return False
    try:
        current = process_identity(identity["pid"])
    except (OSError, ValueError, IndexError):
        return None
    if current is None:
        return False
    if not identity.get("started") or not current.get("started"):
        return None
    return current == identity


def execution_is_active(execution):
    if not isinstance(execution, dict):
        return False  # Registro antigo, sem identificacao de processo associado.
    if execution.get("process") is not None:
        return process_matches(execution["process"])
    # O Worker ainda pode estar preparando o comando, antes de criar o filho.
    return process_matches(execution.get("owner"))


class WorkerProcess:
    def __init__(self, command, **kwargs):
        self.process = subprocess.Popen(
            command, **kwargs, **({"start_new_session": True} if os.name != "nt" else {})
        )
        self._suspended = []

    def pause(self):
        if self.process.poll() is not None:
            return
        if os.name != "nt":
            os.killpg(self.process.pid, signal.SIGSTOP)
            return
        import ctypes
        from ctypes import wintypes

        class ProcessEntry(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD),
                        ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t),
                        ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                        ("parent", wintypes.DWORD), ("priority", wintypes.LONG),
                        ("flags", wintypes.DWORD), ("exe", wintypes.WCHAR * 260)]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
        kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
        native = ctypes.WinDLL("ntdll")
        native.NtSuspendProcess.argtypes = [wintypes.HANDLE]
        # Suspend the parent first, then discover and suspend its descendants.
        def suspend(pid):
            handle = kernel.OpenProcess(0x0800, False, pid)  # PROCESS_SUSPEND_RESUME
            if not handle:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                if native.NtSuspendProcess(handle) != 0:
                    raise OSError(f"Não foi possível pausar o processo {pid}")
            except BaseException:
                kernel.CloseHandle(handle)
                raise
            self._suspended.append((pid, handle))

        try:
            suspend(self.process.pid)
            snapshot = kernel.CreateToolhelp32Snapshot(2, 0)
            if snapshot == wintypes.HANDLE(-1).value:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                entry = ProcessEntry()
                entry.size = ctypes.sizeof(entry)
                parents = {}
                more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
                while more:
                    parents[entry.pid] = entry.parent
                    more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
                family = {self.process.pid}
                while True:
                    children = {pid for pid, parent in parents.items()
                                if parent in family and pid not in family}
                    if not children:
                        break
                    for pid in children:
                        suspend(pid)
                    family.update(children)
            finally:
                kernel.CloseHandle(snapshot)
        except BaseException:
            self.resume()
            raise

    def resume(self):
        if os.name != "nt":
            if self.process.poll() is None:
                os.killpg(self.process.pid, signal.SIGCONT)
            return
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32")
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        native = ctypes.WinDLL("ntdll")
        native.NtResumeProcess.argtypes = [wintypes.HANDLE]
        for pid, handle in reversed(self._suspended):
            native.NtResumeProcess(handle)
            kernel.CloseHandle(handle)
        self._suspended.clear()

    def stop(self):
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            if self.process.poll() is None:
                if not self._suspended:
                    self.pause()
                # Freeze the tree before terminating it, preventing new children.
                for pid, _ in reversed(self._suspended):
                    if pid == self.process.pid:
                        continue
                    handle = kernel.OpenProcess(0x0001, False, pid)
                    if not handle:
                        raise ctypes.WinError(ctypes.get_last_error())
                    try:
                        if not kernel.TerminateProcess(handle, 1):
                            raise ctypes.WinError(ctypes.get_last_error())
                    finally:
                        kernel.CloseHandle(handle)
                self.process.kill()
            self.resume()  # close retained suspension handles
        else:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        self.process.wait(timeout=5)
