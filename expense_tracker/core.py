"""Validation and exact money conversion shared by storage and UI."""
from datetime import date
from decimal import Decimal, InvalidOperation
import re

EXPENSE_CATEGORIES = ("Food", "Travel", "Shopping", "Bills", "Entertainment", "Health", "Education", "Other")
INCOME_CATEGORIES = ("Salary", "Freelance", "Business", "Investments", "Gift", "Other")
CURRENCIES = ("INR", "USD", "EUR", "GBP")
MAX_MINOR = 100_000_000_000_000


def parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Use dates in YYYY-MM-DD format.")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError("Enter a valid calendar date.") from None


def to_minor(value):
    """Accept plain decimal text; reject rounding, floats, signs and exponents."""
    if not isinstance(value, str) or not re.fullmatch(r"\d+(?:\.\d{1,2})?", value.strip()):
        raise ValueError("Amount must be positive, with at most two decimal places.")
    try:
        amount = Decimal(value.strip()) * 100
        if not 0 < amount <= MAX_MINOR:
            raise ValueError("Amount must be greater than zero and at most 1 trillion.")
        return int(amount)
    except InvalidOperation:
        raise ValueError("Invalid amount.") from None


def money(minor):
    sign = "-" if minor < 0 else ""
    whole, fraction = divmod(abs(minor), 100)
    return f"{sign}{whole:,}.{fraction:02d}"


def validate(day, kind, category, description, amount):
    day = parse_date(day)
    if kind not in ("Income", "Expense"):
        raise ValueError("Choose Income or Expense.")
    categories = INCOME_CATEGORIES if kind == "Income" else EXPENSE_CATEGORIES
    if category not in categories:
        raise ValueError("Choose a category suitable for the transaction type.")
    if not isinstance(description, str) or len(description) > 500:
        raise ValueError("Description must contain at most 500 characters.")
    return day, kind, category, description.strip(), to_minor(amount)
