"""Parameterized SQLite repository. All writes are atomic."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3

from .core import CURRENCIES, parse_date, validate


class StorageError(Exception):
    """Safe user-facing storage failure without record contents."""


class Repository:
    def __init__(self, path):
        self.connection = None
        try:
            self.connection = sqlite3.connect(str(Path(path)), timeout=5)
            self.connection.row_factory = sqlite3.Row
            with self.connection:
                self.connection.execute("""CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    type TEXT NOT NULL CHECK(type IN ('Income','Expense')),
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    amount_minor INTEGER NOT NULL CHECK(typeof(amount_minor)='integer' AND amount_minor > 0)
                )""")
                self.connection.execute("CREATE INDEX IF NOT EXISTS idx_transaction_date ON transactions(date)")
                self.connection.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                self.connection.execute("INSERT OR IGNORE INTO settings VALUES ('currency', 'INR')")
        except (sqlite3.Error, OSError):
            if self.connection is not None:
                self.connection.close()
            raise StorageError("Cannot open the database. Check its location and permissions.") from None

    @contextmanager
    def _guard(self):
        try:
            yield
        except sqlite3.Error:
            raise StorageError("Database operation failed. Check access, disk space, and database health.") from None

    def close(self):
        with self._guard():
            self.connection.close()

    def add(self, day, kind, category, description, amount):
        values = validate(day, kind, category, description, amount)
        with self._guard(), self.connection:
            cursor = self.connection.execute(
                "INSERT INTO transactions(date,type,category,description,amount_minor) VALUES (?,?,?,?,?)", values)
            return cursor.lastrowid

    def edit(self, identifier, day, kind, category, description, amount):
        values = validate(day, kind, category, description, amount)
        with self._guard(), self.connection:
            cursor = self.connection.execute(
                "UPDATE transactions SET date=?,type=?,category=?,description=?,amount_minor=? WHERE id=?", (*values, identifier))
            if not cursor.rowcount:
                raise ValueError("Transaction no longer exists.")

    def delete(self, identifier):
        with self._guard(), self.connection:
            cursor = self.connection.execute("DELETE FROM transactions WHERE id=?", (identifier,))
            if not cursor.rowcount:
                raise ValueError("Transaction no longer exists.")

    def list(self, start="", end="", kind="All", category="All", search=""):
        clauses, args = [], []
        for value, operator in ((start, ">="), (end, "<=")):
            if value:
                clauses.append(f"date {operator} ?")
                args.append(parse_date(value))
        if start and end and start > end:
            raise ValueError("Start date must be on or before end date.")
        if kind != "All":
            if kind not in ("Income", "Expense"):
                raise ValueError("Invalid transaction type filter.")
            clauses.append("type = ?")
            args.append(kind)
        if category != "All":
            clauses.append("category = ?")
            args.append(category)
        if search:
            clauses.append("instr(lower(description), lower(?)) > 0")
            args.append(search)
        query = "SELECT * FROM transactions"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        with self._guard():
            return [dict(row) for row in self.connection.execute(query + " ORDER BY date DESC, id DESC", args)]

    @staticmethod
    def summary(records):
        income = sum(r["amount_minor"] for r in records if r["type"] == "Income")
        expenses = sum(r["amount_minor"] for r in records if r["type"] == "Expense")
        return {"income": income, "expenses": expenses, "balance": income - expenses, "count": len(records)}

    def currency(self):
        with self._guard():
            value = self.connection.execute("SELECT value FROM settings WHERE key='currency'").fetchone()[0]
            return value if value in CURRENCIES else "INR"

    def set_currency(self, currency):
        if currency not in CURRENCIES:
            raise ValueError("Unsupported currency.")
        with self._guard(), self.connection:
            self.connection.execute("UPDATE settings SET value=? WHERE key='currency'", (currency,))
