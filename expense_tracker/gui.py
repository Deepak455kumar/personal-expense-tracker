"""Responsive navy Tk/ttk dashboard and Canvas insights."""
from collections import defaultdict
from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .core import CURRENCIES, EXPENSE_CATEGORIES, INCOME_CATEGORIES, money
from .export import export_csv
from .storage import Repository, StorageError

ROOT = Path(__file__).resolve().parent.parent
BG, PANEL, FG, MUTED = "#090e1a", "#151f32", "#f8fafc", "#94a3b8"
BLUE, TEAL, PURPLE, GREEN = "#4f7cff", "#38bdf8", "#8b5cf6", "#34d399"
EXPENSE, BORDER, SIDEBAR = "#fb7185", "#293750", "#101827"
CATEGORY_COLORS = dict(zip(EXPENSE_CATEGORIES, (GREEN, "#fbbf24", TEAL, BLUE, "#e879f9", EXPENSE, PURPLE, MUTED)))


class App:
    def __init__(self, root, repository):
        self.root, self.repo = root, repository
        self.currency = self.repo.currency()
        self.page, self.rows = "Overview", []
        root.title("Deepak • Personal Expense Tracker")
        root.geometry(f"{min(1320, root.winfo_screenwidth() - 60)}x{min(820, root.winfo_screenheight() - 100)}")
        root.minsize(1000, 640)
        root.configure(bg=BG)
        self.style()
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.sidebar = tk.Frame(root, bg=SIDEBAR, width=204, highlightbackground=BORDER, highlightthickness=1)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.label(self.sidebar, "◈  Deepak", 24, FG).pack(anchor="w", padx=20, pady=(28, 3))
        self.label(self.sidebar, "Personal Expense Tracker", 9, MUTED).pack(anchor="w", padx=22, pady=(0, 34))
        self.nav = {}
        for icon, title in (("⌂", "Overview"), ("▤", "Transactions"), ("▥", "Insights"), ("⚙", "Settings / About")):
            button = tk.Button(self.sidebar, text=f"{icon}   {title}", anchor="w", command=lambda p=title: self.show(p),
                               bg=SIDEBAR, fg=MUTED, activebackground="#21304b", activeforeground=FG,
                               relief="flat", bd=0, padx=14, pady=13, font=("Segoe UI", 11), cursor="hand2",
                               highlightthickness=1, highlightbackground=SIDEBAR, highlightcolor=TEAL)
            button.pack(fill="x", padx=10, pady=3)
            self.nav[title] = button
            button.bind("<Enter>", lambda event, p=title, b=button: b.configure(bg=BLUE if self.page == p else "#1c2940", fg=FG))
            button.bind("<Leave>", lambda event, p=title, b=button: b.configure(bg=BLUE if self.page == p else SIDEBAR, fg=FG if self.page == p else MUTED))
        self.label(self.sidebar, "Track • Manage • Save\n\nStored on your computer", 10, MUTED).pack(side="bottom", padx=20, pady=28)
        workspace = tk.Frame(root, bg=BG)
        workspace.pack(side="left", fill="both", expand=True)
        self.viewport = tk.Canvas(workspace, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(workspace, orient="vertical", command=self.viewport.yview)
        self.viewport.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.viewport.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(self.viewport, bg=BG, padx=22, pady=20)
        self.content_window = self.viewport.create_window(0, 0, window=self.content, anchor="nw")
        self.content.bind("<Configure>", lambda event: self.viewport.configure(scrollregion=self.viewport.bbox("all")))
        self.viewport.bind("<Configure>", lambda event: self.viewport.itemconfigure(self.content_window, width=event.width))
        root.bind_all("<MouseWheel>", self.scroll_page, add="+")
        self.show("Overview")

    def style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=PANEL, foreground=FG, font=("Segoe UI", 10))
        style.configure("TButton", background="#22324c", padding=(14, 10), borderwidth=1, bordercolor=BORDER, focusthickness=2, focuscolor=TEAL)
        style.map("TButton", background=[("disabled", "#192338"), ("pressed", "#344a6a"), ("active", "#2d4262")], foreground=[("disabled", "#63738b"), ("!disabled", FG)])
        for name, color, hover in (("Primary", BLUE, "#668eff"), ("Income", "#155541", "#1a7055"), ("Expense", "#5c293e", "#7a344f")):
            style.configure(f"{name}.TButton", background=color, bordercolor=color)
            style.map(f"{name}.TButton", background=[("disabled", "#192338"), ("active", hover)], foreground=[("disabled", "#63738b"), ("!disabled", FG)])
        style.configure("TEntry", fieldbackground="#1d304d", foreground=FG, insertcolor=FG, padding=7)
        style.configure("TCombobox", fieldbackground="#1d304d", foreground=FG, padding=6, arrowcolor=FG)
        style.map("TCombobox", fieldbackground=[("readonly", "#1d304d")], foreground=[("readonly", FG)])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=38, borderwidth=0)
        style.configure("Treeview.Heading", background="#1d2b43", foreground=MUTED, padding=10, relief="flat")
        style.map("Treeview", background=[("selected", "#305688")])
        self.root.option_add("*TCombobox*Listbox.background", PANEL)
        self.root.option_add("*TCombobox*Listbox.foreground", FG)

    def scroll_page(self, event):
        # Let tables and drop-downs handle their own wheel events.
        if event.widget.winfo_toplevel() == self.root and not isinstance(event.widget, (ttk.Treeview, ttk.Combobox)):
            self.viewport.yview_scroll(-int(event.delta / 120), "units")

    def panel(self, parent, **kwargs):
        return tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, **kwargs)

    def label(self, parent, text, size=11, color=FG, bg=None):
        return tk.Label(parent, text=text, bg=bg or parent.cget("bg"), fg=color,
                        font=("Segoe UI", size), justify="left", anchor="w")

    def run(self, action):
        try:
            return action()
        except (StorageError, ValueError, OSError, UnicodeError) as error:
            messagebox.showerror("Unable to complete action", str(error), parent=self.root)

    def show(self, page):
        self.run(lambda: self._show(page))

    def _show(self, page):
        # Read before replacing the current view so failed reads preserve the UI.
        self.all_rows = self.repo.list()
        self.page = page
        for child in self.content.winfo_children():
            child.destroy()
        for title, button in self.nav.items():
            button.configure(bg=BLUE if title == page else SIDEBAR, fg=FG if title == page else MUTED)
        self.viewport.yview_moveto(0)
        head = tk.Frame(self.content, bg=BG)
        head.pack(fill="x", pady=(0, 18))
        titles = tk.Frame(head, bg=BG)
        titles.pack(side="left")
        self.label(titles, "Deepak" if page == "Overview" else page, 25).pack(anchor="w")
        self.label(titles, "Your finances, beautifully organized." if page == "Overview" else "Your personal ledger • stored locally", 10, MUTED).pack(anchor="w", pady=(2, 0))
        ttk.Button(head, text=f"{self.currency}  ·  Currency settings", command=lambda: self.show("Settings / About")).pack(side="right", pady=8)
        if page == "Overview":
            self.overview()
        elif page == "Transactions":
            self.transactions()
        elif page == "Insights":
            self.label(self.content, "All stored records • monthly chart shows the latest 6 recorded months", 10, MUTED).pack(anchor="w", pady=(0, 14))
            self.charts(self.content)
        else:
            self.settings()

    def cards(self, parent, rows):
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="x", pady=(0, 16))
        summary = self.repo.summary(rows)
        for index, (title, key, color, icon) in enumerate((("Total Income", "income", GREEN, "↙"), ("Total Expenses", "expenses", EXPENSE, "↗"),
                                                    ("Current Balance", "balance", TEAL, "≋"), ("Transactions", "count", PURPLE, "▤"))):
            wrap.columnconfigure(index, weight=1, uniform="cards")
            card = tk.Canvas(wrap, bg=BG, highlightthickness=0, height=118, width=180)
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 12 if index < 3 else 0))
            value = str(summary[key]) if key == "count" else money(summary[key])
            def draw(event, c=card, label=title, value=value, accent=color, symbol=icon, key=key):
                c.delete("all")
                w = event.width
                c.create_rectangle(1, 1, w - 1, 117, fill=PANEL, outline=BORDER)
                c.create_line(1, 2, w - 1, 2, fill=accent, width=2)
                c.create_oval(14, 16, 44, 46, fill="#213149", outline="")
                c.create_text(29, 30, text=symbol, fill=accent, font=("Segoe UI", 17))
                c.create_text(54, 31, text=label, fill=MUTED, anchor="w", font=("Segoe UI", 10))
                font = ("Segoe UI", max(11, min(21, int((w - 28) / max(1, len(value)) / 0.7))), "bold")
                c.create_text(14, 67, text=value, fill=FG, anchor="w", font=font)
                c.create_text(14, 98, text="All stored records" if key == "count" else f"{self.currency} • All records", fill=accent, anchor="w", font=("Segoe UI", 9))
            card.bind("<Configure>", draw)

    def overview(self):
        self.cards(self.content, self.all_rows)
        self.charts(self.content)
        bottom = tk.Frame(self.content, bg=BG)
        bottom.pack(fill="x", pady=(16, 0))
        bottom.columnconfigure(0, weight=3)
        bottom.columnconfigure(1, weight=2)
        recent = self.panel(bottom, padx=14, pady=12)
        recent.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        heading = tk.Frame(recent, bg=PANEL)
        heading.pack(fill="x", pady=(0, 10))
        self.label(heading, "Recent transactions", 14).pack(side="left")
        ttk.Button(heading, text="View all →", command=lambda: self.show("Transactions")).pack(side="right")
        preview = ttk.Treeview(recent, columns=("date", "description", "amount"), show="headings", height=4, selectmode="none")
        for key, label, width in (("date", "Date", 92), ("description", "Description", 150), ("amount", f"Amount ({self.currency})", 120)):
            preview.heading(key, text=label)
            preview.column(key, width=width, minwidth=60, stretch=True, anchor="e" if key == "amount" else "w")
        preview.pack(fill="x")
        preview.tag_configure("Income", foreground=GREEN)
        preview.tag_configure("Expense", foreground=EXPENSE)
        for r in self.all_rows[:4]:
            preview.insert("", "end", values=(r["date"], r["description"] or r["category"], ("+ " if r["type"] == "Income" else "− ") + money(r["amount_minor"])), tags=(r["type"],))
        if not self.all_rows:
            preview.insert("", "end", values=("", "Your ledger starts here", ""))
        quick = self.panel(bottom, padx=14, pady=12)
        quick.grid(row=0, column=1, sticky="nsew")
        def arrange_bottom(event):
            compact = event.width < 920
            recent.grid_configure(columnspan=2 if compact else 1, padx=(0, 0 if compact else 14))
            quick.grid_configure(row=1 if compact else 0, column=0 if compact else 1,
                                 columnspan=2 if compact else 1, pady=(14, 0) if compact else 0)
        bottom.bind("<Configure>", arrange_bottom)
        self.label(quick, "Quick actions", 14).pack(anchor="w", pady=(0, 14))
        actions = tk.Frame(quick, bg=PANEL)
        actions.pack(fill="both", expand=True)
        for i, (label, style, action) in enumerate((("+  Add income", "Income.TButton", lambda: self.editor(kind="Income")),
                ("+  Add expense", "Expense.TButton", lambda: self.editor(kind="Expense")),
                ("↓  Export all CSV", "TButton", lambda: self.export(self.all_rows)),
                ("▥  View insights", "TButton", lambda: self.show("Insights")))):
            actions.columnconfigure(i % 2, weight=1, uniform="actions")
            actions.rowconfigure(i // 2, weight=1)
            ttk.Button(actions, text=label, style=style, command=action).grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)

    def transactions(self):
        filters = self.panel(self.content, padx=12, pady=12)
        filters.pack(fill="x", pady=(0, 12))
        self.filters = {}
        specs = (("start", "From YYYY-MM-DD", None), ("end", "To YYYY-MM-DD", None),
                 ("kind", "Type", ("All", "Income", "Expense")),
                 ("category", "Category", ("All", *dict.fromkeys((*EXPENSE_CATEGORIES, *INCOME_CATEGORIES)))))
        for col, (key, label, values) in enumerate(specs):
            filters.columnconfigure(col, weight=1)
            self.label(filters, label, 9, MUTED).grid(row=0, column=col, sticky="w", padx=4)
            variable = tk.StringVar(value="All" if values else "")
            self.filters[key] = variable
            control = ttk.Combobox(filters, textvariable=variable, values=values, state="readonly", width=15) if values else ttk.Entry(filters, textvariable=variable, width=15)
            control.grid(row=1, column=col, sticky="ew", padx=4, pady=(4, 8))
        self.label(filters, "Description contains", 9, MUTED).grid(row=2, column=0, sticky="w", padx=4)
        self.filters["search"] = tk.StringVar()
        search = ttk.Entry(filters, textvariable=self.filters["search"])
        search.grid(row=3, column=0, columnspan=2, sticky="ew", padx=4)
        search.bind("<Return>", lambda event: self.apply_filters())
        ttk.Button(filters, text="Apply filters", command=self.apply_filters).grid(row=3, column=2, sticky="ew", padx=4)
        ttk.Button(filters, text="Reset", command=lambda: self.show("Transactions")).grid(row=3, column=3, sticky="ew", padx=4)
        self.filtered_label = self.label(self.content, "", 10, TEAL)
        self.filtered_label.pack(fill="x", pady=(0, 12))
        self.filtered_label.bind("<Configure>", lambda event: self.filtered_label.configure(wraplength=event.width))
        toolbar = tk.Frame(self.content, bg=BG)
        toolbar.pack(fill="x", pady=(0, 10))
        self.selection_buttons = []
        for text, action, style in (("+ Add transaction", self.editor, "Primary.TButton"), ("Edit selected", self.edit_selected, "TButton"),
                             ("Delete selected", self.delete_selected, "Expense.TButton"), ("Export shown CSV", self.export, "TButton")):
            button = ttk.Button(toolbar, text=text, command=action, style=style)
            button.pack(side="left", padx=(0, 8))
            if text in ("Edit selected", "Delete selected"):
                button.state(["disabled"])
                self.selection_buttons.append(button)
        self.table(self.content)
        self.apply_filters()

    def table(self, parent):
        frame = tk.Frame(parent, bg=PANEL)
        frame.pack(fill="both", expand=True)
        columns = ("id", "date", "type", "category", "description", "amount")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse", height=10)
        for key, width in zip(columns, (45, 105, 85, 105, 230, 125)):
            self.tree.heading(key, text=f"Amount ({self.currency})" if key == "amount" else key.title())
            self.tree.column(key, width=width, minwidth=width if key != "description" else 120, stretch=key == "description", anchor="e" if key == "amount" else "w")
        vertical = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree.tag_configure("Income", foreground=GREEN)
        self.tree.tag_configure("Expense", foreground=EXPENSE)
        self.tree.tag_configure("even", background=PANEL)
        self.tree.tag_configure("odd", background="#19263c")
        self.tree.bind("<<TreeviewSelect>>", lambda event: self.update_selection())
        self.tree.bind("<Double-1>", lambda event: self.edit_selected())

    def update_selection(self):
        for button in self.selection_buttons:
            button.state(["!disabled"] if self.tree.selection() else ["disabled"])

    def apply_filters(self):
        def apply():
            rows = self.repo.list(**{key: value.get().strip() for key, value in self.filters.items()})
            self.tree.delete(*self.tree.get_children())
            self.rows = rows
            for index, r in enumerate(rows):
                self.tree.insert("", "end", iid=str(r["id"]), values=(r["id"], r["date"], r["type"], r["category"], r["description"], ("+ " if r["type"] == "Income" else "− ") + money(r["amount_minor"])), tags=(r["type"], "odd" if index % 2 else "even"))
            self.update_selection()
            s = self.repo.summary(rows)
            self.filtered_label.config(text=f"Shown records: {s['count']}  •  Income {money(s['income'])}  •  Expenses {money(s['expenses'])}  •  Balance {money(s['balance'])} {self.currency}" + ("  •  No matching records" if not rows else ""))
        self.run(apply)

    def selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Select a transaction", "Select a row first.", parent=self.root)
            return None
        return next((r for r in self.rows if r["id"] == int(selection[0])), None)

    def edit_selected(self):
        record = self.selected()
        if record:
            self.editor(record)

    def delete_selected(self):
        record = self.selected()
        if record and messagebox.askyesno("Delete transaction?", f"Permanently delete transaction #{record['id']}?", parent=self.root):
            def remove():
                self.repo.delete(record["id"])
                self.apply_filters()
            self.run(remove)

    def editor(self, record=None, kind="Expense"):
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit transaction" if record else "Add transaction")
        dialog.configure(bg=PANEL)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        form = tk.Frame(dialog, bg=PANEL, padx=26, pady=22)
        form.pack(fill="both", expand=True)
        self.label(form, "Edit transaction" if record else "New transaction", 20).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 18))
        values = {"date": date.today().isoformat(), "type": kind, "category": "Food" if kind == "Expense" else "Salary", "description": "", "amount": ""}
        if record:
            values.update(record)
            values["amount"] = money(record["amount_minor"]).replace(",", "")
        variables = {key: tk.StringVar(value=values[key]) for key in ("date", "type", "category", "description", "amount")}
        category_box = None
        def update_categories(*_):
            categories = INCOME_CATEGORIES if variables["type"].get() == "Income" else EXPENSE_CATEGORIES
            category_box.configure(values=categories)
            if variables["category"].get() not in categories:
                variables["category"].set(categories[0])
        for row, (key, label) in enumerate((("date", "Date (YYYY-MM-DD)"), ("type", "Type"), ("category", "Category"), ("description", "Description (optional)"), ("amount", f"Amount ({self.currency})")), 1):
            self.label(form, label, 10, MUTED).grid(row=row * 2, column=0, sticky="w", pady=(8, 4))
            if key in ("type", "category"):
                widget = ttk.Combobox(form, textvariable=variables[key], state="readonly", width=41,
                                      values=("Income", "Expense") if key == "type" else ())
                if key == "category":
                    category_box = widget
            else:
                widget = ttk.Entry(form, textvariable=variables[key], width=44)
            widget.grid(row=row * 2 + 1, column=0, columnspan=2, sticky="ew")
        update_categories()
        variables["type"].trace_add("write", update_categories)
        def save():
            try:
                args = [variables[key].get() for key in ("date", "type", "category", "description", "amount")]
                if record:
                    self.repo.edit(record["id"], *args)
                else:
                    self.repo.add(*args)
            except (ValueError, StorageError) as error:
                messagebox.showerror("Transaction not saved", str(error), parent=dialog)
                return
            dialog.destroy()
            if self.page == "Transactions":
                self.apply_filters()
            else:
                self.show(self.page)
        ttk.Button(form, text="Save transaction", command=save).grid(row=13, column=0, sticky="w", pady=(22, 0))
        ttk.Button(form, text="Cancel", command=dialog.destroy).grid(row=13, column=1, sticky="e", pady=(22, 0))
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        # Keep dialog state accessible for keyboard focus and integration checks.
        dialog.fields = variables
        dialog.save = save
        dialog.update_idletasks()
        dialog.geometry(f"+{self.root.winfo_rootx() + max(0, (self.root.winfo_width() - dialog.winfo_reqwidth()) // 2)}+{self.root.winfo_rooty() + 35}")
        dialog.lift()
        dialog.focus_set()

    def export(self, records=None):
        records = self.rows if records is None else records
        path = filedialog.asksaveasfilename(parent=self.root, title="Export shown records to a NEW CSV file", defaultextension=".csv", filetypes=[("CSV files", "*.csv")], initialfile=f"transactions-{date.today()}.csv", confirmoverwrite=False)
        if path:
            def write():
                try:
                    export_csv(path, records, self.currency)
                except FileExistsError:
                    raise ValueError("That file already exists. Choose a new filename; exports never overwrite files.") from None
                messagebox.showinfo("Export complete", f"Exported {len(records)} records. Amounts are integer minor units (100 = 1 {self.currency}).", parent=self.root)
            self.run(write)

    def charts(self, parent):
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1, uniform="chart")
        frame.columnconfigure(1, weight=1, uniform="chart")
        frame.rowconfigure(0, weight=1)
        for column, chart in enumerate(("category", "monthly")):
            canvas = tk.Canvas(frame, bg=PANEL, highlightthickness=1, highlightbackground=BORDER, height=280 if self.page == "Overview" else 420, width=300)
            canvas.grid(row=0, column=column, sticky="nsew", padx=(0, 10 if column == 0 else 0))
            canvas.bind("<Configure>", lambda event, c=canvas, mode=chart: self.draw_chart(c, mode))

    def draw_chart(self, canvas, mode):
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        def text(x, y, value, color=FG, size=10, anchor="w"):
            canvas.create_text(x, y, text=value, fill=color, font=("Segoe UI", size), anchor=anchor)
        text(18, 28, "Spending by category" if mode == "category" else "Monthly cash flow", size=14)
        text(18, 51, f"All records • {self.currency}", MUTED, 9)
        if mode == "category":
            totals = defaultdict(int)
            for r in self.all_rows:
                if r["type"] == "Expense":
                    totals[r["category"]] += r["amount_minor"]
            if not totals:
                text(width / 2, height / 2, "No expenses yet", MUTED, anchor="center")
                return
            ordered = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
            step = min(43, (height - 80) / len(ordered))
            for i, (category, amount) in enumerate(ordered):
                y = 83 + i * step
                text(18, y, category, MUTED, 9)
                text(width - 18, y, money(amount), FG, 9, "e")
                canvas.create_rectangle(18, y + 12, width - 18, y + 18, fill="#23314a", outline="")
                canvas.create_rectangle(18, y + 12, 18 + (width - 36) * amount / max(totals.values()), y + 18, fill=CATEGORY_COLORS.get(category, MUTED), outline="")
        else:
            months = defaultdict(lambda: {"Income": 0, "Expense": 0})
            for r in self.all_rows:
                months[r["date"][:7]][r["type"]] += r["amount_minor"]
            if not months:
                text(width / 2, height / 2, "Add a transaction to see cash flow", MUTED, anchor="center")
                return
            keys = sorted(months)[-6:]
            maximum = max(max(months[m].values()) for m in keys)
            text(18, 75, "● Income", GREEN, 9)
            text(110, 75, "● Expenses", EXPENSE, 9)
            baseline = height - 36
            area = max(20, height - 142)
            # Full monetary ticks are exact; only pixel positions use division.
            tick_labels = [money(maximum * i // 4) for i in range(5)]
            left = max(65, max(len(label) for label in tick_labels) * 7 + 20)
            slot = max(10, width - left - 20) / len(keys)
            bar = min(24, slot * 0.3)
            for i, label in enumerate(tick_labels):
                y = baseline - area * i / 4
                canvas.create_line(left, y, width - 18, y, fill=BORDER)
                text(left - 10, y, label, MUTED, 8, "e")
            for i, month in enumerate(keys):
                x = left + slot * (i + 0.5)
                for kind, offset, color in (("Income", -bar - 2, GREEN), ("Expense", 2, EXPENSE)):
                    top = baseline - area * months[month][kind] / maximum
                    canvas.create_rectangle(x + offset, top, x + offset + bar, baseline, fill=color, outline="")
                text(x, baseline + 18, month, MUTED, 8, "center")

    def settings(self):
        panel = self.panel(self.content, padx=24, pady=24)
        panel.pack(fill="x")
        self.label(panel, "Currency & local data", 19).pack(anchor="w")
        self.label(panel, "Currency labels every record. Changing it does not convert amounts.", 11, MUTED).pack(anchor="w", pady=(12, 18))
        variable = tk.StringVar(value=self.currency)
        ttk.Combobox(panel, textvariable=variable, values=CURRENCIES, state="readonly", width=16).pack(anchor="w")
        def save():
            def update():
                self.repo.set_currency(variable.get())
                self.currency = variable.get()
                self.show("Settings / About")
            if variable.get() == self.currency or messagebox.askyesno("Change currency label?", "All existing records will use the new label. Amounts will not be converted. Continue?", parent=self.root):
                self.run(update)
        ttk.Button(panel, text="Save currency", command=save).pack(anchor="w", pady=14)
        body = ("LEDGER • Project #003\n\n"
                "A lightweight personal expense tracker built with Python, Tkinter and SQLite.\n"
                "All records stay on this computer. No bank connections or uploads.\n\n"
                f"Database: {ROOT / 'data' / 'expenses.sqlite3'}\n\n"
                "Amounts use exact integer minor units, with two decimal places.\n"
                "CSV exports contain the shown records and never overwrite existing files.\n"
                "Back up the data folder while the application is closed.\n\n"
                "Single-user local application. No encryption, currency conversion or bank sync.")
        label = self.label(panel, body, 11, MUTED)
        label.pack(anchor="w", fill="x", pady=(12, 0))
        panel.bind("<Configure>", lambda event: label.configure(wraplength=max(300, event.width - 48)))

    def close(self):
        self.run(self.repo.close)
        self.root.destroy()


def main():
    root = tk.Tk()
    root.withdraw()
    repository = None
    try:
        data = ROOT / "data"
        data.mkdir(exist_ok=True)
        repository = Repository(data / "expenses.sqlite3")
        App(root, repository)
    except (StorageError, OSError, ValueError) as error:
        messagebox.showerror("Unable to start Ledger", str(error), parent=root)
        if repository:
            repository.close()
        root.destroy()
        return
    root.deiconify()
    root.mainloop()
