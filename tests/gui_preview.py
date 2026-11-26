"""Show fictional demo data without touching the real database. Close to clean up."""
from pathlib import Path
import tempfile
import tkinter as tk

from expense_tracker.gui import App, ROOT
from expense_tracker.storage import Repository


def main():
    with tempfile.TemporaryDirectory(prefix=".test-preview-", dir=ROOT) as directory:
        repo = Repository(Path(directory) / "demo.sqlite3")
        for month in range(6, 12):
            repo.add(f"2026-{month:02d}-01", "Income", "Salary", "Fictional salary", "48000")
            for category, amount in (("Food", "4200"), ("Travel", "1800"), ("Shopping", "2100"),
                                     ("Bills", "8500"), ("Entertainment", "1200"), ("Health", "900")):
                repo.add(f"2026-{month:02d}-15", "Expense", category, "Fictional demo expense", amount)
        root = tk.Tk()
        App(root, repo)
        root.title("Ledger • Preview with fictional data")
        root.geometry("1240x720")
        root.mainloop()


if __name__ == "__main__":
    main()
