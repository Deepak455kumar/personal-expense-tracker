import csv
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from expense_tracker.core import money, parse_date, to_minor
from expense_tracker.export import export_csv, safe_cell
from expense_tracker.storage import Repository, StorageError


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix=".test-", dir=Path(__file__).resolve().parent.parent)
        self.path = Path(self.temp.name) / "test.sqlite3"
        self.repo = Repository(self.path)

    def tearDown(self):
        self.repo.close()
        self.temp.cleanup()

    def add(self, kind="Expense", amount="12.34", day="2026-11-26", category=None, description="Lunch"):
        return self.repo.add(day, kind, category or ("Food" if kind == "Expense" else "Salary"), description, amount)

    def test_add_income_and_expense(self):
        income = self.add("Income", "100.00")
        expense = self.add()
        rows = self.repo.list()
        self.assertNotEqual(income, expense)
        self.assertEqual([r["amount_minor"] for r in rows], [1234, 10000])

    def test_edit(self):
        identifier = self.add()
        self.repo.edit(identifier, "2026-10-01", "Income", "Freelance", "Work", "250.50")
        row = self.repo.list()[0]
        self.assertEqual((row["id"], row["type"], row["amount_minor"], row["date"]), (identifier, "Income", 25050, "2026-10-01"))

    def test_delete(self):
        identifier = self.add()
        self.repo.delete(identifier)
        self.assertEqual(self.repo.list(), [])
        with self.assertRaises(ValueError):
            self.repo.delete(identifier)

    def test_missing_edit(self):
        with self.assertRaises(ValueError):
            self.repo.edit(999, "2026-11-26", "Expense", "Food", "", "1")

    def test_invalid_amounts(self):
        for amount in ("-1", "0", "0.00", "1.001", "NaN", "Infinity", "1e2", "", ".5", "1,000", "1000000000000.01", 1.2, None):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.add(amount=amount)
        self.assertEqual(self.repo.list(), [])

    def test_exact_money(self):
        self.assertEqual(to_minor("0.29"), 29)
        self.assertEqual(to_minor(" 12.3 "), 1230)
        self.assertEqual(money(-123456), "-1,234.56")

    def test_persistence(self):
        self.add()
        self.repo.set_currency("USD")
        self.repo.close()
        self.repo = Repository(self.path)
        self.assertEqual(self.repo.list()[0]["amount_minor"], 1234)
        self.assertEqual(self.repo.currency(), "USD")

    def test_financial_calculations(self):
        self.add("Income", "100.10")
        self.add(amount="0.10")
        self.add(amount="0.20")
        self.assertEqual(self.repo.summary(self.repo.list()), {"income": 10010, "expenses": 30, "balance": 9980, "count": 3})

    def test_negative_balance(self):
        self.add(amount="10")
        self.assertEqual(self.repo.summary(self.repo.list())["balance"], -1000)

    def test_date_filter_inclusive(self):
        for day in ("2026-10-31", "2026-11-01", "2026-11-30", "2026-12-01"):
            self.add(day=day)
        rows = self.repo.list(start="2026-11-01", end="2026-11-30")
        self.assertEqual([r["date"] for r in rows], ["2026-11-30", "2026-11-01"])
        self.assertEqual(len(self.repo.list(start="2026-12-01")), 1)
        with self.assertRaises(ValueError):
            self.repo.list(start="2026-12-01", end="2026-11-01")

    def test_category_filter(self):
        self.add()
        self.add(category="Travel")
        self.assertEqual([r["category"] for r in self.repo.list(category="Travel")], ["Travel"])

    def test_combined_type_and_search_filters(self):
        self.add(description="Coffee 100%_", amount="5")
        self.add("Income", description="Coffee 100%_", amount="15")
        self.add(description="Other")
        rows = self.repo.list(kind="Expense", category="Food", search="COFFEE 100%_")
        self.assertEqual(len(rows), 1)
        self.assertEqual(self.repo.summary(rows)["expenses"], 500)

    def test_sql_injection_is_literal(self):
        text = "'; DROP TABLE transactions; --"
        self.add(description=text)
        self.assertEqual(len(self.repo.list(search=text)), 1)
        self.assertEqual(self.repo.list(category=text), [])

    def test_validation(self):
        for day in ("2026-02-30", "26-11-2026", "2026-1-01"):
            with self.subTest(day=day), self.assertRaises(ValueError):
                parse_date(day)
        for args in (("2026-11-26", "Invalid", "Food", "", "1"),
                     ("2026-11-26", "Income", "Food", "", "1"),
                     ("2026-11-26", "Expense", "Food", "x" * 501, "1")):
            with self.assertRaises(ValueError):
                self.repo.add(*args)

    def test_csv_export(self):
        self.add(description='Lunch, "special"\nCafé')
        path = Path(self.temp.name) / "records.csv"
        export_csv(path, self.repo.list(), "INR")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        self.assertEqual(rows[0][-2:], ["Amount (minor units)", "Currency"])
        self.assertEqual(rows[1][1], "2026-11-26")
        self.assertEqual(rows[1][4:], ['Lunch, "special"\nCafé', "1234", "INR"])

    def test_formula_injection_protection(self):
        for text in ("=SUM(A1)", "+123", "-123", "@SUM(A1)", "  =1+1", "\tcommand", "\rtest", "\ntest"):
            self.assertEqual(safe_cell(text), "'" + text)
        self.add(description="=HYPERLINK(\"evil\")")
        path = Path(self.temp.name) / "safe.csv"
        export_csv(path, self.repo.list(), "INR")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            self.assertTrue(list(csv.reader(stream))[1][4].startswith("'="))
        self.assertEqual(safe_cell("ordinary"), "ordinary")

    def test_export_never_overwrites(self):
        path = Path(self.temp.name) / "existing.csv"
        path.write_text("original", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            export_csv(path, [], "INR")
        self.assertEqual(path.read_text(), "original")

    def test_failed_export_removes_partial_file(self):
        path = Path(self.temp.name) / "broken.csv"
        with self.assertRaises(KeyError):
            export_csv(path, [{}], "INR")
        self.assertFalse(path.exists())

    def test_empty_database(self):
        self.assertEqual(self.repo.summary(self.repo.list()), {"income": 0, "expenses": 0, "balance": 0, "count": 0})
        self.assertEqual(self.repo.currency(), "INR")
        path = Path(self.temp.name) / "empty.csv"
        export_csv(path, [], "INR")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            self.assertEqual(len(list(csv.reader(stream))), 1)

    def test_database_open_error(self):
        with self.assertRaises(StorageError):
            Repository(Path(self.temp.name) / "missing" / "db.sqlite3")

    def test_corrupt_database(self):
        path = Path(self.temp.name) / "corrupt.sqlite3"
        path.write_bytes(b"not a sqlite database")
        with self.assertRaises(StorageError):
            Repository(path)

    def test_database_read_and_write_errors(self):
        with patch.object(self.repo, "connection") as connection:
            connection.execute.side_effect = sqlite3.OperationalError("private description")
            for action in (self.repo.list, self.add, lambda: self.repo.delete(1), lambda: self.repo.set_currency("USD")):
                with self.assertRaises(StorageError) as caught:
                    action()
                self.assertNotIn("private description", str(caught.exception))

    def test_write_failure_preserves_records(self):
        identifier = self.add()
        self.repo.connection.execute("PRAGMA query_only=ON")
        with self.assertRaises(StorageError):
            self.repo.delete(identifier)
        self.assertEqual(len(self.repo.list()), 1)

    def test_currency_validation(self):
        with self.assertRaises(ValueError):
            self.repo.set_currency("XYZ")
        self.assertEqual(self.repo.currency(), "INR")


if __name__ == "__main__":
    unittest.main()
