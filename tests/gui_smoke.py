"""Optional display-required smoke check: python -m tests.gui_smoke."""
from pathlib import Path
import tempfile
import tkinter as tk

from expense_tracker.gui import App, ROOT
from expense_tracker.storage import Repository


def main():
    with tempfile.TemporaryDirectory(prefix=".test-smoke-", dir=ROOT) as directory:
        repo = Repository(Path(directory) / "smoke.sqlite3")
        root = tk.Tk()
        try:
            app = App(root, repo)
            root.geometry("1366x768")
            root.update()
            for page in ("Overview", "Transactions", "Insights", "Settings / About"):
                app._show(page)
                root.update()
            repo.add("2026-11-26", "Income", "Salary", "Sample income", "1000")
            repo.add("2026-11-26", "Expense", "Food", "Sample expense", "125.50")
            for page in ("Overview", "Insights", "Transactions"):
                app._show(page)
                root.update()
            assert len(app.tree.get_children()) == 2
            app.filters["kind"].set("Expense")
            app.apply_filters()
            root.update()
            assert len(app.tree.get_children()) == 1
            app.editor(app.rows[0])
            root.update()
            for child in root.winfo_children():
                if isinstance(child, tk.Toplevel):
                    child.destroy()
            root.geometry("1000x640")
            root.update()
            print("GUI smoke passed: empty/populated pages, charts, filters, editor, 1366x768 and 1000x640 layouts.")
        finally:
            root.destroy()
            repo.close()


if __name__ == "__main__":
    main()
