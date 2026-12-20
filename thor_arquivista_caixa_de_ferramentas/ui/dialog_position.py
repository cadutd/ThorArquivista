"""Posicionamento de popups Tk e diálogos nativos no monitor da janela dona."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from functools import lru_cache
import sys


class _WindowsDialogs:
    def __init__(self):
        import ctypes
        from ctypes import wintypes

        self.ctypes = ctypes
        self.types = wintypes
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.hook_proc = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

        class MonitorInfo(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("monitor", wintypes.RECT),
                        ("work", wintypes.RECT), ("flags", wintypes.DWORD)]

        self.monitor_info = MonitorInfo
        signatures = {
            "GetAncestor": ([wintypes.HWND, wintypes.UINT], wintypes.HWND),
            "MonitorFromWindow": ([wintypes.HWND, wintypes.DWORD], wintypes.HANDLE),
            "GetMonitorInfoW": ([wintypes.HANDLE, ctypes.POINTER(MonitorInfo)], wintypes.BOOL),
            "GetWindowRect": ([wintypes.HWND, ctypes.POINTER(wintypes.RECT)], wintypes.BOOL),
            "SetWindowPos": ([wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                              ctypes.c_int, ctypes.c_int, wintypes.UINT], wintypes.BOOL),
            "GetClassNameW": ([wintypes.HWND, wintypes.LPWSTR, ctypes.c_int], ctypes.c_int),
            "SetWindowsHookExW": ([ctypes.c_int, self.hook_proc, wintypes.HINSTANCE, wintypes.DWORD], wintypes.HANDLE),
            "CallNextHookEx": ([wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM], ctypes.c_ssize_t),
            "UnhookWindowsHookEx": ([wintypes.HANDLE], wintypes.BOOL),
        }
        for name, (args, result) in signatures.items():
            function = getattr(self.user32, name)
            function.argtypes, function.restype = args, result
        self.kernel32.GetCurrentThreadId.argtypes = []
        self.kernel32.GetCurrentThreadId.restype = wintypes.DWORD

    def hwnd(self, window):
        return self.user32.GetAncestor(window.winfo_toplevel().winfo_id(), 2)

    def work_area(self, parent):
        monitor = self.user32.MonitorFromWindow(self.hwnd(parent), 2)
        info = self.monitor_info()
        info.size = self.ctypes.sizeof(info)
        if not self.user32.GetMonitorInfoW(monitor, self.ctypes.byref(info)):
            raise OSError("Não foi possível consultar o monitor da janela.")
        return info.work.left, info.work.top, info.work.right, info.work.bottom

    def center(self, hwnd, area):
        rect = self.types.RECT()
        if not self.user32.GetWindowRect(hwnd, self.ctypes.byref(rect)):
            return
        x, y = centered_position(area, rect.right - rect.left, rect.bottom - rect.top)
        # Não redimensiona, não muda a ordem das janelas nem rouba a ativação.
        self.user32.SetWindowPos(hwnd, None, x, y, 0, 0, 0x0001 | 0x0004 | 0x0010)

    @contextmanager
    def native_dialogs(self, parent):
        area = self.work_area(parent)
        hook = None

        @self.hook_proc
        def activated(code, hwnd, data):
            if code == 5:  # HCBT_ACTIVATE
                try:
                    name = self.ctypes.create_unicode_buffer(256)
                    self.user32.GetClassNameW(hwnd, name, len(name))
                    if name.value == "#32770":
                        self.center(hwnd, area)
                except Exception:
                    # Uma falha de posicionamento não pode impedir a abertura.
                    pass
            return self.user32.CallNextHookEx(hook, code, hwnd, data)

        hook = self.user32.SetWindowsHookExW(5, activated, None, self.kernel32.GetCurrentThreadId())
        try:
            yield
        finally:
            if hook:
                self.user32.UnhookWindowsHookEx(hook)


@lru_cache(maxsize=1)
def _windows_api():
    return _WindowsDialogs() if sys.platform == "win32" else None


def centered_position(area, width, height):
    left, top, right, bottom = area
    return left + max(0, (right - left - width) // 2), top + max(0, (bottom - top - height) // 2)


def center_window(window, parent=None):
    """Centraliza uma janela Tk, incluindo monitores com coordenadas negativas."""
    window.update_idletasks()
    api = _windows_api()
    if api is not None:
        try:
            api.center(api.hwnd(window), api.work_area(parent or window))
            return
        except OSError:
            pass
    area = (0, 0, window.winfo_screenwidth(), window.winfo_screenheight())
    x, y = centered_position(area, window.winfo_width(), window.winfo_height())
    window.geometry(f"+{x}+{y}")


def centered_dialog(dialog, *args, parent=None, **kwargs):
    """Mantém a janela dona e centraliza diálogos nativos apenas durante a chamada."""
    api = _windows_api()
    with ExitStack() as stack:
        if parent is not None and api is not None:
            try:
                parent.update_idletasks()
                stack.enter_context(api.native_dialogs(parent))
            except OSError:
                pass
        return dialog(*args, parent=parent, **kwargs)
