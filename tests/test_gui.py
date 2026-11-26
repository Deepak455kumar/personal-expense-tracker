"""Real Tk callback integration checks; skip only when no display is available."""
import csv
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from expense_tracker.gui import App, ROOT
from expense_tracker.storage import Repository


class GuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk display unavailable: {error}")
        self.root.withdraw()
        self.temp = tempfile.TemporaryDirectory(prefix=".test-gui-", dir=ROOT)
        self.repo = Repository(Path(self.temp.name) / "gui.sqlite3")
        self.app = App(self.root, self.repo)
        self.errors = patch("expense_tracker.gui.messagebox.showerror")
        self.error_dialog = self.errors.start()

    def tearDown(self):
        self.errors.stop()
        self.root.destroy()
        self.repo.close()
        self.temp.cleanup()

    def dialog(self):
        return next(child for child in self.root.winfo_children() if isinstance(child, tk.Toplevel))

    def add_from_editor(self):
        self.app.editor(kind="Income")
        dialog = self.dialog()
        dialog.fields["amount"].set("100.25")
        dialog.fields["description"].set("Test salary")
        dialog.save()
        self.error_dialog.assert_not_called()
        return self.repo.list()[0]

    def test_editor_create_edit_and_dashboard(self):
        record = self.add_from_editor()
        self.assertEqual(self.app.repo.summary(self.app.all_rows)["balance"], 10025)
        self.app._show("Transactions")
        self.app.tree.selection_set(str(record["id"]))
        self.app.edit_selected()
        dialog = self.dialog()
        dialog.fields["amount"].set("200.50")
        dialog.save()
        self.assertEqual(self.app.rows[0]["amount_minor"], 20050)
        self.app._show("Overview")
        self.assertEqual(self.app.repo.summary(self.app.all_rows)["balance"], 20050)
        self.error_dialog.assert_not_called()

    def test_delete_confirmation_and_selection_controls(self):
        record = self.add_from_editor()
        self.app._show("Transactions")
        self.assertTrue(self.app.selection_buttons[0].instate(["disabled"]))
        self.app.tree.selection_set(str(record["id"]))
        self.app.update_selection()
        self.assertTrue(self.app.selection_buttons[0].instate(["!disabled"]))
        with patch("expense_tracker.gui.messagebox.askyesno", return_value=False) as confirm:
            self.app.delete_selected()
            confirm.assert_called_once()
        self.assertEqual(len(self.repo.list()), 1)
        with patch("expense_tracker.gui.messagebox.askyesno", return_value=True):
            self.app.delete_selected()
        self.assertEqual(self.repo.list(), [])
        self.assertTrue(self.app.selection_buttons[0].instate(["disabled"]))

    def test_invalid_editor_preserves_data(self):
        record = self.add_from_editor()
        self.app.editor(record)
        self.dialog().fields["amount"].set("-1")
        self.dialog().save()
        self.error_dialog.assert_called_once()
        self.assertEqual(self.repo.list()[0]["amount_minor"], 10025)

    def test_export_overview_and_filtered_transactions(self):
        self.add_from_editor()
        self.repo.add("2026-11-26", "Expense", "Food", "Test food", "20")
        self.app._show("Overview")
        target = Path(self.temp.name) / "all.csv"
        with patch("expense_tracker.gui.filedialog.asksaveasfilename", return_value=str(target)), patch("expense_tracker.gui.messagebox.showinfo"):
            self.app.export(self.app.all_rows)
        with target.open(encoding="utf-8-sig", newline="") as stream:
            self.assertEqual(len(list(csv.reader(stream))), 3)
        self.app._show("Transactions")
        self.app.filters["kind"].set("Expense")
        self.app.apply_filters()
        target = Path(self.temp.name) / "filtered.csv"
        with patch("expense_tracker.gui.filedialog.asksaveasfilename", return_value=str(target)), patch("expense_tracker.gui.messagebox.showinfo"):
            self.app.export()
        with target.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][2], "Expense")
        self.error_dialog.assert_not_called()

    def test_navigation_charts_and_resize(self):
        self.add_from_editor()
        for category in ("Food", "Travel", "Shopping", "Bills", "Entertainment", "Health", "Education", "Other"):
            self.repo.add("2026-11-26", "Expense", category, "Sample", "20")
        self.root.deiconify()
        for geometry in ("1366x768", "1000x640"):
            self.root.geometry(geometry)
            for page in self.app.nav:
                self.app._show(page)
                self.root.update()
                self.assertEqual(self.app.page, page)
                self.assertGreater(self.app.content.winfo_width(), 600)
                self.assertIsNotNone(self.app.viewport.bbox("all"))
        self.error_dialog.assert_not_called()


if __name__ == "__main__":
    unittest.main()
