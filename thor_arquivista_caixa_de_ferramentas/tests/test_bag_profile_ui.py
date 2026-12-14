"""Troca de profiles na tela aberta e correspondência com o job enfileirado."""
import gc
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import tkinter
import ttkbootstrap as ttk

from ui.panels import build_bag as panel


class BagProfileUiTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(gc.collect)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.first = self.profile("first", "first_value", "first default")
        self.second = self.profile("second", "second_value", "B", options=["A", "B"])
        self.available = [("first", self.first), ("second", self.second)]
        self.discovery = patch.object(panel, "_find_profiles", side_effect=lambda: list(self.available))
        self.discovery.start()
        self.addCleanup(self.discovery.stop)
        self.error = patch.object(panel.messagebox, "showerror").start()
        self.warning = patch.object(panel.messagebox, "showwarning").start()
        self.addCleanup(patch.stopall)
        try:
            self.window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(f"Interface gráfica indisponível: {exc}")
        self.addCleanup(self.close_window)
        self.window.withdraw()
        self.window._main_nb = ttk.Notebook(self.window)
        self.window.worker = SimpleNamespace(list_jobs=lambda: [])
        self.enqueue = Mock(return_value="job-id")
        self.page = panel.create_panel(self.window, self.enqueue)
        self.selector = next(w for w in self.widgets() if isinstance(w, ttk.Combobox)
                             and tuple(w.cget("values")) == ("first", "second"))
        self.dynamic = next(w for w in self.widgets() if isinstance(w, ttk.Labelframe)
                            and str(w.cget("text")) == "Parâmetros do Profile (placeholders)")
        entries = [w for w in self.widgets() if w.winfo_class() == "TEntry"]
        source = self.root / "source"
        source.mkdir()
        for entry, value in zip(entries, (source, "bag", self.root / "packages")):
            entry.insert(0, str(value))

    def close_window(self):
        self.window.update_idletasks()
        self.window.destroy()
        ttk.Style.instance = None
        from ttkbootstrap.publisher import Publisher
        Publisher.clear_subscribers()

    def profile(self, name, key, default, options=None, folder=None):
        folder = folder or self.root
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{name}-profileBagit.json"
        data = {"bag_info": {"Custom-Tag": "{" + key + "}"}, "ui_defaults": {key: default}}
        if options:
            data["ui_options"] = {key: options}
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def widgets(self, parent=None):
        for child in (parent or self.page).winfo_children():
            yield child
            yield from self.widgets(child)

    def button(self, label):
        return next(w for w in self.widgets() if isinstance(w, ttk.Button) and str(w.cget("text")) == label)

    def dynamic_fields(self):
        return [w for w in self.widgets(self.dynamic) if w.winfo_class() in ("TEntry", "TCombobox")]

    def select(self, label):
        self.selector.set(label)
        self.selector.event_generate("<<ComboboxSelected>>")
        self.window.update()

    def submit(self):
        self.button("Executar").invoke()
        self.error.assert_not_called()
        self.warning.assert_not_called()
        return self.enqueue.call_args.args[1]

    def test_switching_selection_immediately_rebuilds_fields_and_uses_new_profile(self):
        self.assertEqual(self.dynamic_fields()[0].get(), "first default")
        previous = self.dynamic_fields()[0]
        self.select("second")
        self.assertFalse(previous.winfo_exists())
        self.assertEqual(self.dynamic_fields()[0].get(), "B")
        payload = self.submit()
        self.assertEqual(payload["profile"], str(self.second))
        self.assertEqual(payload["profile_param"], ["second_value=B"])
        self.select("first")
        self.assertEqual(self.submit()["profile_param"], ["first_value=first default"])

    def test_manual_load_uses_selected_profile_instead_of_previous_path(self):
        self.selector.set("second")
        self.button("Carregar campos").invoke()
        self.assertEqual(self.dynamic_fields()[0].get(), "B")
        self.assertEqual(self.submit()["profile"], str(self.second))

    def test_external_profile_is_registered_and_can_switch_back_to_local(self):
        external = self.profile("external", "external_value", "external default")
        with patch.object(panel.filedialog, "askopenfilename", return_value=str(external)):
            self.button("Abrir JSON…").invoke()
        label = self.selector.get()
        self.assertIn(label, self.selector.cget("values"))
        self.assertEqual(self.submit()["profile_param"], ["external_value=external default"])
        self.select("second")
        self.assertEqual(self.submit()["profile"], str(self.second))
        self.button("Atualizar profiles").invoke()
        self.select(label)
        self.assertEqual(self.submit()["profile"], str(external))

    def test_new_profile_is_discovered_with_screen_open(self):
        third = self.profile("third", "third_value", "third default")
        self.available.append(("third", third))
        self.button("Atualizar profiles").invoke()
        self.assertIn("third", self.selector.cget("values"))
        self.select("third")
        self.assertEqual(self.submit()["profile"], str(third))

    def test_opening_dropdown_refreshes_profile_list(self):
        third = self.profile("third", "third_value", "third default")
        self.available.append(("third", third))
        self.window.tk.call(self.selector.cget("postcommand"))
        self.assertIn("third", self.selector.cget("values"))

    def test_invalid_external_profile_preserves_previous_selection_and_fields(self):
        invalid = self.root / "invalid.json"
        invalid.write_text('{"bag_info": {}, "ui_options": []}')
        with patch.object(panel.filedialog, "askopenfilename", return_value=str(invalid)):
            self.button("Abrir JSON…").invoke()
        self.error.assert_called_once()
        self.assertEqual(self.selector.get(), "first")
        self.assertEqual(self.dynamic_fields()[0].get(), "first default")

    def test_invalid_selected_profile_restores_previous_selection(self):
        self.second.write_text("invalid json")
        self.select("second")
        self.error.assert_called_once()
        self.assertEqual(self.selector.get(), "first")
        self.assertEqual(self.dynamic_fields()[0].get(), "first default")

    def test_profile_edited_on_disk_can_be_reloaded(self):
        self.profile("first", "updated_value", "new default")
        self.button("Carregar campos").invoke()
        self.assertEqual(self.submit()["profile_param"], ["updated_value=new default"])

    def test_external_profiles_with_same_filename_remain_distinct(self):
        paths = [self.profile("external", "value", value, folder=self.root / value) for value in ("one", "two")]
        labels = []
        for path in paths:
            with patch.object(panel.filedialog, "askopenfilename", return_value=str(path)):
                self.button("Abrir JSON…").invoke()
            labels.append(self.selector.get())
        self.assertNotEqual(labels[0], labels[1])
        self.select(labels[0])
        self.assertEqual(self.submit()["profile_param"], ["value=one"])
        self.select(labels[1])
        self.assertEqual(self.submit()["profile_param"], ["value=two"])


if __name__ == "__main__":
    unittest.main()
