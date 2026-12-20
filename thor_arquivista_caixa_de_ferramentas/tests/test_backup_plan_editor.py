from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ui.panels import backup_plan_editor as editor


class Var:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class Output:
    def __init__(self):
        self.text = ""

    def delete(self, *_):
        self.text = ""

    def insert(self, *args):
        self.text += str(args[-1])


class Tree:
    def __init__(self):
        self.rows = []

    def get_children(self):
        return list(range(len(self.rows)))

    def item(self, item, option=None, **kwargs):
        if "values" in kwargs:
            self.rows[item] = tuple(kwargs["values"])
            return None
        if option == "values":
            return self.rows[item]
        return {"values": self.rows[item]}

    def insert(self, _parent, _index, values):
        self.rows.append(tuple(values))
        return len(self.rows) - 1

    def delete(self, *items):
        if not items:
            return
        if len(items) == 1 and isinstance(items[0], (list, tuple)):
            items = tuple(items[0])
        for item in sorted(items, reverse=True):
            del self.rows[item]


class BackupPlanEditorTests(unittest.TestCase):
    def vars(self):
        return Var("plano"), Var("D:/Backup"), Var("sha256"), Var(1), Var(0), Tree(), Output(), Var("")

    def test_collect_plan_covers_screen_options(self):
        name, dest, algo, ignore_hidden, follow_symlinks, tree, _output, _status = self.vars()
        tree.insert("", "end", values=("docs", "D:/Acervo/Docs"))
        tree.insert("", "end", values=("imgs", "D:/Acervo/Imgs"))
        follow_symlinks.set(1)
        algo.set("sha512")

        plan = editor._collect_plan(name, dest, algo, ignore_hidden, follow_symlinks, tree)

        self.assertEqual(plan["name"], "plano")
        self.assertEqual(plan["destination"], "D:/Backup")
        self.assertEqual(plan["options"], {"algo": "sha512", "ignore_hidden": True, "follow_symlinks": True})
        self.assertEqual(plan["sources"], [{"name": "docs", "path": "D:/Acervo/Docs"}, {"name": "imgs", "path": "D:/Acervo/Imgs"}])

    def test_apply_plan_accepts_legacy_portuguese_keys(self):
        name, dest, algo, ignore_hidden, follow_symlinks, tree, _output, _status = self.vars()
        data = {
            "nome": "legado",
            "destino": "E:/Bag",
            "pastas": [{"nome": "origem", "raiz": "D:/Origem"}],
            "opcoes": {"algorithm": "sha512", "ignorar_ocultos": True, "seguir_symlinks": True},
        }

        editor._apply_plan(data, "legado.json", name, dest, algo, ignore_hidden, follow_symlinks, tree)

        self.assertEqual(name.get(), "legado")
        self.assertEqual(dest.get(), "E:/Bag")
        self.assertEqual(algo.get(), "sha512")
        self.assertEqual(ignore_hidden.get(), 1)
        self.assertEqual(follow_symlinks.get(), 1)
        self.assertEqual(tree.rows, [("origem", "D:/Origem")])

    def test_validate_editor_rejects_missing_required_fields(self):
        name, dest, algo, ignore_hidden, follow_symlinks, tree, output, status = self.vars()
        name.set("")
        dest.set("")

        with self.assertRaises(ValueError):
            editor._validate_editor(name, dest, algo, ignore_hidden, follow_symlinks, tree, output, status)

        self.assertIn("Informe o nome do backup", output.text)
        self.assertIn("Informe o destino do backup", output.text)
        self.assertIn("Adicione pelo menos uma pasta", output.text)

    def test_validate_editor_rejects_duplicate_source_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            name, dest, algo, ignore_hidden, follow_symlinks, tree, output, status = self.vars()
            tree.insert("", "end", values=("origem", tmp))
            tree.insert("", "end", values=("origem", tmp))

            with self.assertRaises(ValueError):
                editor._validate_editor(name, dest, algo, ignore_hidden, follow_symlinks, tree, output, status)

            self.assertIn("Nome de origem duplicado", output.text)

    def test_save_plan_writes_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            target = root / "plan.json"
            plan_path = Var(str(target))
            name, dest, algo, ignore_hidden, follow_symlinks, tree, output, status = self.vars()
            dest.set(str(root / "backup"))
            tree.insert("", "end", values=("origem", str(source)))

            with patch("ui.panels.backup_plan_editor.messagebox.showinfo"), patch("ui.panels.backup_plan_editor.messagebox.showerror"):
                ok = editor._save_plan(plan_path, name, dest, algo, ignore_hidden, follow_symlinks, tree, output, status, page=None, save_as=False)

            self.assertTrue(ok)
            data = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(data["name"], "plano")
            self.assertEqual(data["sources"], [{"name": "origem", "path": str(source)}])


class BackupPlanEditorUiTests(unittest.TestCase):
    def setUp(self):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        self.addCleanup(gc.collect)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        try:
            self.window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(f"Interface gráfica indisponível: {exc}")
        self.window.withdraw()
        self.addCleanup(self.close_window)
        self.window.report_callback_exception = self.callback_error = Mock()
        self.window._main_nb = ttk.Notebook(self.window)
        self.page = editor.create_panel(self.window, None)
        widgets = list(self.descendants(self.page))
        self.entries = [w for w in widgets if w.winfo_class() == "TEntry"]
        self.tree = next(w for w in widgets if isinstance(w, ttk.Treeview))
        self.buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
        self.output = next(w for w in widgets if isinstance(w, tkinter.Text))
        self.error = self.patch(editor.messagebox, "showerror")
        self.info = self.patch(editor.messagebox, "showinfo")
        self.dialog = self.patch(editor.filedialog, "asksaveasfilename")

    def patch(self, obj, name):
        patcher = patch.object(obj, name)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def close_window(self):
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        self.window.update_idletasks()
        self.window.destroy()
        ttk.Style.instance = None
        Publisher.clear_subscribers()

    def descendants(self, widget):
        for child in widget.winfo_children():
            yield child
            yield from self.descendants(child)

    def fill_valid_plan(self):
        source = self.base / "origem"
        source.mkdir()
        self.entries[1].insert(0, "acervo com acentos")
        self.entries[2].insert(0, str(self.base / "backup"))
        self.tree.insert("", "end", values=("documentos", str(source)))

    def invoke(self, label):
        self.buttons[label].invoke()
        self.callback_error.assert_not_called()

    def test_save_buttons_explain_invalid_plan(self):
        for label in ("Salvar", "Salvar como..."):
            with self.subTest(button=label):
                self.error.reset_mock()
                self.invoke(label)
                self.error.assert_called_once()
                self.assertIn("Informe o nome do backup", self.error.call_args.args[1])
                self.assertIn("Pendências:", self.output.get("1.0", "end"))
        self.dialog.assert_not_called()
        self.info.assert_not_called()

    def test_save_new_plan_asks_for_path_and_writes_json(self):
        self.fill_valid_plan()
        target = self.base / "novo plano.json"
        self.dialog.return_value = str(target)
        self.invoke("Salvar")
        self.assertEqual(self.entries[0].get(), str(target))
        self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["name"], "acervo com acentos")
        self.assertIs(self.dialog.call_args.kwargs["parent"], self.page)
        self.info.assert_called_once()
        self.error.assert_not_called()

    def test_save_existing_plan_updates_same_file_without_dialog(self):
        self.fill_valid_plan()
        target = self.base / "existente.json"
        target.write_text("anterior", encoding="utf-8")
        self.entries[0].insert(0, str(target))
        self.invoke("Salvar")
        self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["sources"][0]["name"], "documentos")
        self.dialog.assert_not_called()
        self.info.assert_called_once()
        self.error.assert_not_called()

    def test_save_as_keeps_original_and_selects_new_file(self):
        self.fill_valid_plan()
        original = self.base / "original.json"
        original.write_text("anterior", encoding="utf-8")
        self.entries[0].insert(0, str(original))
        target = self.base / "copia.json"
        self.dialog.return_value = str(target)
        self.invoke("Salvar como...")
        self.assertEqual(original.read_text(encoding="utf-8"), "anterior")
        self.assertEqual(self.entries[0].get(), str(target))
        self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["name"], "acervo com acentos")
        self.assertIs(self.dialog.call_args.kwargs["parent"], self.page)
        self.info.assert_called_once()
        self.error.assert_not_called()

    def test_cancel_save_dialog_keeps_current_path_and_files(self):
        self.fill_valid_plan()
        self.dialog.return_value = ""
        self.invoke("Salvar")
        self.assertEqual(self.entries[0].get(), "")
        original = self.base / "original.json"
        original.write_text("anterior", encoding="utf-8")
        self.entries[0].insert(0, str(original))
        self.invoke("Salvar como...")
        self.assertEqual(self.entries[0].get(), str(original))
        self.assertEqual(original.read_text(encoding="utf-8"), "anterior")
        self.info.assert_not_called()
        self.error.assert_not_called()

    def test_failed_save_as_reports_error_and_keeps_original_path(self):
        self.fill_valid_plan()
        original = self.base / "original.json"
        original.write_text("anterior", encoding="utf-8")
        self.entries[0].insert(0, str(original))
        target = self.base / "sem-permissao.json"
        self.dialog.return_value = str(target)
        with patch.object(Path, "write_text", side_effect=PermissionError("sem permissão")):
            self.invoke("Salvar como...")
        self.assertEqual(self.entries[0].get(), str(original))
        self.assertEqual(original.read_text(encoding="utf-8"), "anterior")
        self.assertFalse(target.exists())
        self.error.assert_called_once()
        self.assertIn("sem permissão", self.error.call_args.args[1])
        self.info.assert_not_called()


class BackupPlanEditorPopupTests(unittest.TestCase):
    setUp = BackupPlanEditorUiTests.setUp
    patch = BackupPlanEditorUiTests.patch
    close_window = BackupPlanEditorUiTests.close_window
    descendants = BackupPlanEditorUiTests.descendants
    invoke = BackupPlanEditorUiTests.invoke

    def test_monitor_center_supports_negative_coordinates_and_large_popups(self):
        from ui.dialog_position import centered_position
        self.assertEqual(centered_position((-1920, 40, 0, 1080), 720, 150), (-1320, 485))
        self.assertEqual(centered_position((1920, -1080, 3840, 0), 720, 150), (2520, -615))
        self.assertEqual(centered_position((0, 0, 640, 480), 720, 600), (0, 0))

    @unittest.skipUnless(sys.platform == "win32", "Geometria nativa Windows")
    def test_add_and_edit_source_popups_are_centered_on_owner_monitor(self):
        from ui.dialog_position import _windows_api, centered_position
        self.window.deiconify()
        self.window.geometry("1000x700+20+20")
        self.window.update()
        api = _windows_api()
        item = self.tree.insert("", "end", values=("origem", str(self.base)))
        for selected in (None, item):
            with self.subTest(edit=selected is not None):
                popup = editor._open_source_dialog(self.page, self.tree, selected)
                try:
                    popup.update()
                    rect = api.types.RECT()
                    self.assertTrue(api.user32.GetWindowRect(api.hwnd(popup), api.ctypes.byref(rect)))
                    expected = centered_position(api.work_area(self.window), rect.right - rect.left, rect.bottom - rect.top)
                    self.assertAlmostEqual(rect.left, expected[0], delta=2)
                    self.assertAlmostEqual(rect.top, expected[1], delta=2)
                    self.assertEqual(popup.grab_current(), popup)
                finally:
                    popup.destroy()

    def test_folder_pickers_use_editor_and_source_popup_as_owners(self):
        import ttkbootstrap as ttk
        picker = self.patch(editor.filedialog, "askdirectory")
        picker.return_value = ""
        self.invoke("Selecionar...")
        self.assertIs(picker.call_args.kwargs["parent"], self.page)
        popup = editor._open_source_dialog(self.page, self.tree)
        try:
            button = next(w for w in self.descendants(popup) if isinstance(w, ttk.Button)
                          and str(w.cget("text")) == "Selecionar...")
            button.invoke()
            self.callback_error.assert_not_called()
            self.assertIs(picker.call_args.kwargs["parent"], popup)
        finally:
            popup.destroy()

    def test_open_plan_picker_has_editor_owner(self):
        picker = self.patch(editor.filedialog, "askopenfilename")
        picker.return_value = ""
        self.invoke("Abrir...")
        self.assertIs(picker.call_args.kwargs["parent"], self.tree)
        self.assertEqual(self.entries[0].get(), "")

    @unittest.skipUnless(sys.platform == "win32", "Diálogos nativos Windows")
    def test_real_windows_messages_and_file_pickers_are_centered(self):
        import subprocess
        import sys
        script = r'''
import ctypes, json, tkinter
from tkinter import filedialog, messagebox
from ui.dialog_position import _windows_api, centered_dialog, centered_position
root = tkinter.Tk()
root.geometry("900x600+20+20")
root.update()
api = _windows_api()
area = api.work_area(root)
post = api.user32.PostMessageW
post.argtypes = [api.types.HWND, api.types.UINT, api.types.WPARAM, api.types.LPARAM]
post.restype = api.types.BOOL
original = api.center
records = []
def center(hwnd, work):
    original(hwnd, work)
    rect = api.types.RECT()
    assert api.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    records.append((rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top))
    post(hwnd, 0x0010, 0, 0)
api.center = center
completed = []
try:
    for fn in (messagebox.showinfo, messagebox.showwarning, messagebox.showerror,
               filedialog.askopenfilename, filedialog.asksaveasfilename, filedialog.askdirectory):
        records.clear()
        if fn in (messagebox.showinfo, messagebox.showwarning, messagebox.showerror):
            centered_dialog(fn, "Teste de centralização", "Fechamento automático de teste.", parent=root)
        else:
            centered_dialog(fn, title="Teste de centralização", initialdir=".", parent=root)
        assert records, fn.__name__
        for x, y, width, height in records:
            assert (x, y) == centered_position(area, width, height), (fn.__name__, records, area)
        completed.append(fn.__name__)
    print(json.dumps(completed))
finally:
    root.destroy()
'''
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=Path(__file__).resolve().parents[1],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(json.loads(result.stdout)), 6)

    @unittest.skipUnless(sys.platform == "win32", "Hook nativo Windows")
    def test_native_hook_is_removed_when_dialog_raises(self):
        from ui.dialog_position import _windows_api, centered_dialog
        api = _windows_api()
        dialog = Mock(side_effect=RuntimeError("falha do diálogo"))
        with patch.object(api.user32, "UnhookWindowsHookEx", wraps=api.user32.UnhookWindowsHookEx) as unhook:
            with self.assertRaisesRegex(RuntimeError, "falha do diálogo"):
                centered_dialog(dialog, parent=self.page)
            unhook.assert_called_once()


if __name__ == "__main__":
    unittest.main()
