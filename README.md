# Ledger — Personal Expense Tracker

Project #003 of a daily GitHub portfolio challenge. A lightweight, local desktop application for tracking personal income and expenses, with a dark navy dashboard and no external Python dependencies.

## Features

- Add income and expenses; edit records; delete with confirmation.
- Unique transaction IDs, ISO dates, suitable categories, optional descriptions, and exact monetary amounts.
- Overview cards for income, expenses, balance, and transaction count, calculated from all stored records.
- Transaction history with combined inclusive date range, type, category, and description filters. Totals above the table explicitly summarize the shown records.
- Canvas charts for spending by category and monthly income versus expenses. Charts summarize all records; the monthly chart shows the latest six months that contain records. Empty states are supported.
- Expense categories: Food, Travel, Shopping, Bills, Entertainment, Health, Education, Other.
- Income categories: Salary, Freelance, Business, Investments, Gift, Other.
- Settings / About page with a persistent currency label, defaulting to INR.
- CSV export of the currently shown transactions, with spreadsheet formula protection and no overwrites.
- Resizable interface, table scrollbars, and functional sidebar navigation.

## Technologies

Python 3.11+, Tkinter / ttk, SQLite3, datetime, decimal, csv, and unittest. Everything is from Python's standard library. No pip installation or virtual environment is required.

## Installation and launch

1. Install Python 3.11 or newer with Tcl/Tk support. The standard Windows Python installer includes it. On systems where Tk is packaged separately, install the operating system's Tk support package.
2. Download or clone this project into one directory.
3. Open a terminal in the project directory and run:

```powershell
python main.py
```

For this workspace:

```powershell
Set-Location 'E:\github daily projects\26 nov\personal expense tracker'
python main.py
```

Use `py -3 main.py` on Windows if your Python launcher is available instead of `python`. To check Tk support, run `python -m tkinter`.

## Using the application

Open **Overview** for the all-record snapshot and quick add buttons. Use **Transactions** to add, select and edit (or double-click), delete, filter, or export records. Blank date endpoints mean no bound. Dates must use `YYYY-MM-DD`; date bounds are inclusive. Click **Apply filters** after changing filters; **Reset** clears them. Description search is a literal, case-insensitive substring search for basic Latin text, so `%` and `_` do not act as wildcards.

Enter positive amounts such as `125`, `125.5`, or `125.50`. Zero, negative values, more than two decimal places, exponent notation, and thousands separators are rejected. Descriptions are optional and limited to 500 characters. IDs are stable and are not reused after deletion.

In **Settings / About**, select INR, USD, EUR, or GBP. This is a single currency label for the whole database: changing it requires confirmation and relabels existing records without converting amounts. Use one actual currency per database.

## Data storage and safety

The application creates `data/expenses.sqlite3` relative to the source directory, regardless of the terminal's current directory. It starts with an empty database. Settings are stored in the same database. The demo and tests never seed this application database.

Money is stored as positive integer minor units: `12345` means `123.45` INR (paise), or the equivalent minor units for the selected currency. No binary floating-point arithmetic is used for monetary calculations. Canvas pixel positioning uses proportional coordinates only. The maximum individual amount is 1,000,000,000,000.00 currency units.

SQLite writes use transactions and parameterized SQL. Invalid edits preserve the original record. Database and file failures are shown as user-facing messages without logging transaction descriptions. No bank connections, banking credentials, telemetry, cloud services, or financial uploads are used.

To back up, close the app and copy the entire `data` folder to a safe location. To restore, close the app before replacing that folder with a trusted backup. Database files and sidecars, CSV files, local data, logs, Python caches, and temporary or backup files are excluded by `.gitignore`. Review screenshots before publishing because they can reveal records.

## CSV export

1. Open **Transactions** and apply the desired filters.
2. Click **Export shown CSV**.
3. Choose a new filename. Existing files are refused, even if selected in the dialog.

Exports use UTF-8 with BOM, standard CSV quoting, and columns `ID`, `Date`, `Type`, `Category`, `Description`, `Amount (minor units)`, and `Currency`. Dates use `YYYY-MM-DD`. Amounts are integers: divide by 100 to obtain major currency units. An empty result exports the header only.

User-controlled text beginning with spreadsheet formula markers (`=`, `+`, `-`, `@`, including after leading whitespace), tabs, carriage returns, or newlines is prefixed with an apostrophe. This intentionally changes dangerous exported text so spreadsheet applications treat it as text. Failed exports attempt to remove their partial output file. Exports are not a database backup and CSV import is not supported.

## Tests

Run the automated suite:

```powershell
python -m unittest discover -v
```

The suite covers adding income and expenses, editing, deleting, invalid amounts and dates, exact calculations, negative balances, persistence, combined filtering, SQL injection resistance, CSV quoting and monetary units, formula injection protection, overwrite refusal, failed export cleanup, empty data, invalid currency settings, corrupt/unavailable databases, safe database errors, and failed-write preservation.

Every test uses a unique temporary directory inside the project workspace and cleans up afterward. Tests never open `data/expenses.sqlite3`.

Optional display-required GUI smoke check:

```powershell
python -m tests.gui_smoke
```

This opens temporary windows, checks all four pages with empty and populated records, renders charts, applies a filter, opens the editor, and resizes to 1366×768 and 1000×640. It exits automatically and uses isolated temporary data.

Validation on November 26, 2026, using Python 3.14.7 on Windows: **24 tests passed, 0 failures, 0 errors**. The GUI smoke check also passed. The overview and transaction pages were visually inspected with fictional data.

## Screenshots

No screenshot links are included until real image files are added. To create portfolio screenshots without exposing personal data:

```powershell
python -m tests.gui_preview
```

This shows clearly fictional records in an isolated temporary database. Navigate to Overview, Transactions, or Insights, then capture the application window with your operating system's screenshot tool. Save images inside a `screenshots` directory in this project. Close the preview normally to remove its temporary data. Add relative README image links only after the corresponding files exist. The normal app remains empty until you add your own records.

## Architecture

```text
main.py                    Application entry point
expense_tracker/
    core.py                Date, amount, and category validation
    storage.py             SQLite repository, summaries, settings, filters
    export.py              Exclusive, spreadsheet-safe CSV export
    gui.py                 Tkinter navigation, dialogs, tables, Canvas charts
tests/
    test_tracker.py        Isolated automated unittest suite
    gui_smoke.py           Optional real-Tk smoke check
    gui_preview.py         Fictional-data screenshot preview
```

## Limitations

- Intended for one local user and modest personal datasets. History is loaded into memory; there is no pagination.
- The database is not encrypted or password protected. Access follows your operating system's file permissions.
- Single currency label with two decimal places; no exchange rates, mixed currencies, or automatic conversion.
- No recurring payments, budgets, accounts, CSV import, undo, bank synchronization, or automatic backups.
- Monthly charts skip months with no records and show at most six recorded months. Category charts show all recorded expenses.
- Tk appearance and scaling depend on the operating system and display settings. A desktop display with Tk support is required. Designed for 1366×768 at normal scaling; smaller usable areas or unusually large system fonts may require resizing or table scrolling.
- SQLite's built-in case folding is primarily ASCII; description search is not full Unicode linguistic search.

This project does not automatically commit, push, deploy, or publish anything.
