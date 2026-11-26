"""CSV export with exclusive creation and spreadsheet-safe text."""
import csv
from pathlib import Path


def safe_cell(value):
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text


def export_csv(path, records, currency):
    """Never overwrite a file; monetary amounts are integer minor units."""
    target = Path(path)
    created = False
    try:
        with target.open("x", newline="", encoding="utf-8-sig") as stream:
            created = True
            writer = csv.writer(stream)
            writer.writerow(("ID", "Date", "Type", "Category", "Description", "Amount (minor units)", "Currency"))
            for record in records:
                writer.writerow((record["id"], record["date"], safe_cell(record["type"]),
                                 safe_cell(record["category"]), safe_cell(record["description"]),
                                 record["amount_minor"], safe_cell(currency)))
    except Exception:
        if created:
            try:
                target.unlink()
            except OSError:
                pass
        raise
