from contextlib import closing
import json
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Thread
import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .catalog import STANDARDS, TESTS, VERSION
from .engine import DB, Run, connect, rows, summarize
from .i18n import LANGUAGE_NAMES, localize_error, text
from .model import decision
from .report import export_report, fmt, note, tr
from .resources import resource_path


BG = "#eef3f5"
DARK = "#102d41"
TEAL = "#087d6d"
INK = "#173647"
MUTED = "#456372"
FORMATS = (("auto", "format_auto"), ("raw", "format_raw"),
           ("bits", "format_bits"), ("hex", "format_hex"))


class App:
    def __init__(self, root):
        self.root = root
        self.language = tk.StringVar(value=LANGUAGE_NAMES[0])
        self.translatable_widgets = []
        self.tables = []
        self.test_widgets = {}
        self.standard_tabs = []
        self.root.title(self.t("app_title"))
        self.root.geometry("1220x830")
        self.root.minsize(970, 690)
        self.root.configure(background=BG)
        self.window_icon = self.load_window_icon()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.events = SimpleQueue()
        self.files = []
        self.checks = {}
        self.inputs = []
        self.run = None
        self.active = False
        self.exporting = False
        self.closing = False
        self.result = None
        self.started = 0
        self.total = 0
        self.done = 0
        self.cached = 0
        self.configure_style()
        self.layout()
        self.retranslate()
        self.root.after(90, self.poll)

    @property
    def lang_index(self):
        return LANGUAGE_NAMES.index(self.language.get())

    def t(self, key):
        return text(key, self.lang_index)

    def register_text(self, widget, key):
        self.translatable_widgets.append((widget, key))
        widget.configure(text=self.t(key))
        return widget

    def format_name(self, code):
        key = next(key for item, key in FORMATS if item == code)
        return self.t(key)

    def format_values(self):
        return [self.t(key) for _, key in FORMATS]

    def current_format_code(self):
        current = self.mode.get()
        for code, key in FORMATS:
            if any(current == text(key, lang) for lang in range(len(LANGUAGE_NAMES))):
                return code
        return "auto"

    def change_language(self, _event=None):
        code = self.current_format_code()
        self.retranslate()
        self.format_box.configure(values=self.format_values())
        self.mode.set(self.format_name(code))

    def set_language(self, name):
        self.language.set(name)
        self.change_language()

    def refresh_language_buttons(self):
        for name, button in self.language_buttons.items():
            active = name == self.language.get()
            button.configure(
                background=TEAL if active else "#173b50",
                foreground="white" if active else "#c5dcda",
                activebackground="#056657" if active else "#24536a",
                activeforeground="white")

    def retranslate(self):
        self.root.title(self.t("app_title"))
        self.title_label.configure(text=self.t("app_title"))
        self.stage_label.configure(text=f"v{VERSION}")
        self.refresh_language_buttons()
        for widget, key in self.translatable_widgets:
            widget.configure(text=self.t(key))
        for notebook, tabs in self.standard_tabs:
            for tab, key in tabs:
                notebook.tab(tab, text=self.t(key))
        for key, widget in self.test_widgets.items():
            widget.configure(text=TESTS[key].names[self.lang_index])
        self.layout_test_widgets()
        for table, columns in self.tables:
            for key, _ in columns:
                table.heading(key, text=self.t(key))
                table.column(key, width=max(dict(columns)[key], len(self.t(key)) * 10 + 30))
        self.update_selection()
        if self.active:
            self.pause_button.configure(
                text=self.t("continue" if self.run and self.run.paused.is_set() else "pause"))
        elif self.result and self.result[1].get("completed"):
            self.render_results(self.result[1], self.result[2])
        elif self.result:
            self.status.set(self.t("status_summary").format(
                state=tr(self.result[0], self.lang_index),
                completed=self.result[1]["completed"], total=self.result[1]["total"],
                cached=self.result[1]["cached"]))
            self.totals.configure(text=tr(self.result[0], self.lang_index))
        else:
            self.status.set(self.t("status_ready"))
            self.totals.configure(text=self.t("waiting"))

    def load_window_icon(self):
        window_icon = None
        png_path = resource_path("icon.png")
        ico_path = resource_path("RandomnessLab.ico")
        try:
            if ico_path.is_file():
                self.root.iconbitmap(default=str(ico_path))
            if png_path.is_file():
                window_icon = tk.PhotoImage(file=str(png_path))
                self.root.iconphoto(True, window_icon)
        except tk.TclError:
            pass
        return window_icon

    def checkbutton(self, parent, text, variable, command=None):
        return tk.Checkbutton(
            parent, text=text, variable=variable, command=command,
            bg="white", fg=INK, activebackground="#edf7f4", activeforeground=INK,
            disabledforeground=MUTED, selectcolor="white", relief="flat", borderwidth=0,
            highlightthickness=0, anchor="w", justify="left", padx=2, pady=3,
            font=("Microsoft YaHei UI", 10))

    def configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 10), foreground=INK, background=BG)
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background="white")
        style.configure("Card.TLabel", background="white", foreground=INK)
        style.configure("Section.TLabel", background="white", foreground=INK,
                        font=("Microsoft YaHei UI", 13, "bold"))
        style.configure("Card.TCheckbutton", background="white", padding=(4, 4))
        style.map("Card.TCheckbutton", background=[("active", "#edf7f4")])
        style.configure("TButton", padding=(10, 6), background="#e3ecef", borderwidth=0)
        style.map("TButton", background=[("active", "#d1e4e8")])
        style.configure(
            "TCombobox", fieldbackground="white", background="white", foreground=INK,
            arrowcolor=TEAL, bordercolor="#c9dade", lightcolor="#c9dade",
            darkcolor="#c9dade", padding=(7, 4))
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "white"), ("disabled", "#eef3f5")],
            foreground=[("readonly", INK), ("disabled", MUTED)],
            selectbackground=[("readonly", "white")],
            selectforeground=[("readonly", INK)],
            background=[("active", "#e4f1ef"), ("pressed", "#d2e9e4")],
            arrowcolor=[("active", "#056657"), ("disabled", "#9bb0b8")])
        style.configure(
            "TEntry", fieldbackground="white", foreground=INK, bordercolor="#c9dade",
            lightcolor="#c9dade", darkcolor="#c9dade", padding=(6, 4))
        style.map(
            "TEntry",
            fieldbackground=[("disabled", "#eef3f5")],
            foreground=[("disabled", MUTED)])
        style.configure(
            "TSpinbox", fieldbackground="white", background="white", foreground=INK,
            arrowcolor=TEAL, bordercolor="#c9dade", lightcolor="#c9dade",
            darkcolor="#c9dade", padding=(6, 4))
        style.map(
            "TSpinbox",
            fieldbackground=[("disabled", "#eef3f5")],
            foreground=[("disabled", MUTED)],
            background=[("active", "#e4f1ef")])
        style.configure("Primary.TButton", background=TEAL, foreground="white")
        style.map("Primary.TButton", background=[("disabled", "#bacccc"), ("active", "#056657")])
        style.configure("TNotebook", background="white", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(13, 6), background="#e3ecef")
        style.map("TNotebook.Tab", background=[("selected", "#cceae2")])
        style.configure("Horizontal.TProgressbar", background=TEAL, troughcolor="#dfe9ec",
                        borderwidth=0, thickness=9)
        style.configure("Treeview", rowheight=27, fieldbackground="white", background="white", borderwidth=0)
        style.configure("Treeview.Heading", padding=(5, 6), background="#e3edf1", relief="flat")
        style.map("Treeview", background=[("selected", "#cceae2")], foreground=[("selected", INK)])
        self.root.option_add("*TCombobox*Listbox.background", "white")
        self.root.option_add("*TCombobox*Listbox.foreground", INK)
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#cceae2")
        self.root.option_add("*TCombobox*Listbox.selectForeground", INK)

    def layout(self):
        masthead = tk.Frame(self.root, bg=DARK, padx=24, pady=16)
        masthead.pack(fill="x")
        for column in range(3):
            masthead.columnconfigure(column, weight=1, uniform="masthead")
        self.language_selector = tk.Frame(
            masthead, bg="#173b50", padx=3, pady=3,
            highlightbackground="#2c6072", highlightthickness=1)
        self.language_selector.grid(row=0, column=0, sticky="w")
        self.language_buttons = {}
        for name in LANGUAGE_NAMES:
            button = tk.Button(
                self.language_selector, text=name, command=lambda value=name: self.set_language(value),
                relief="flat", borderwidth=0, padx=10, pady=4, cursor="hand2",
                font=("Microsoft YaHei UI", 9, "bold"))
            button.pack(side="left", padx=1)
            self.language_buttons[name] = button
        self.title_label = tk.Label(masthead, bg=DARK, fg="white",
                                    font=("Microsoft YaHei UI", 22, "bold"))
        self.title_label.grid(row=0, column=1)
        self.stage_label = tk.Label(masthead, bg=DARK, fg="#a9dcd4",
                                    font=("Microsoft YaHei UI", 10))
        self.stage_label.grid(row=0, column=2, sticky="e", pady=6)

        body = ttk.Frame(self.root, padding=(18, 14, 18, 12))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=9, uniform="panels")
        body.columnconfigure(1, weight=11, uniform="panels")
        body.rowconfigure(2, weight=1)
        source = ttk.Frame(body, style="Card.TFrame", padding=13)
        source.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        config = ttk.Frame(body, style="Card.TFrame", padding=13)
        config.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self.source_panel(source)
        self.standard_panel(config)

        toolbar = ttk.Frame(body, padding=(0, 9))
        toolbar.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.start_button = self.register_text(
            ttk.Button(toolbar, command=self.start, style="Primary.TButton"), "start_tests")
        self.start_button.pack(side="left")
        self.pause_button = self.register_text(
            ttk.Button(toolbar, command=self.pause, state="disabled"), "pause")
        self.pause_button.pack(side="left", padx=(7, 0))
        self.cancel_button = self.register_text(
            ttk.Button(toolbar, command=self.cancel, state="disabled"), "stop")
        self.cancel_button.pack(side="left", padx=(7, 12))
        self.progress = ttk.Progressbar(toolbar, mode="determinate", maximum=1)
        self.progress.pack(side="left", fill="x", expand=True)
        self.clock = ttk.Label(toolbar, text="0 / 0", width=29, anchor="e")
        self.clock.pack(side="right")

        result = ttk.Frame(body, style="Card.TFrame", padding=(13, 10))
        result.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.result_panel(result)
        self.status = tk.StringVar(value=self.t("status_ready"))
        ttk.Label(body, textvariable=self.status, anchor="w").grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

    def source_panel(self, outer):
        title = ttk.Frame(outer, style="Card.TFrame")
        title.pack(fill="x")
        self.register_text(
            ttk.Label(title, style="Section.TLabel"), "source_title").pack(side="left")
        add = self.register_text(ttk.Button(title, command=self.add_files), "add_files")
        add.pack(side="right")
        remove = self.register_text(
            ttk.Button(title, command=self.remove_files), "remove_selected")
        remove.pack(side="right", padx=(0, 5))

        list_frame = ttk.Frame(outer, style="Card.TFrame")
        list_frame.pack(fill="x", pady=(8, 7))
        self.file_list = tk.Listbox(list_frame, height=4, selectmode="extended", relief="flat",
                                    bg="#f1f6f8", fg=INK, highlightthickness=0,
                                    selectbackground="#cceae2", selectforeground=INK,
                                    font=("Microsoft YaHei UI", 10))
        scrolling = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=scrolling.set)
        self.file_list.bind("<MouseWheel>", self.listbox_mousewheel)
        self.file_list.pack(side="left", fill="x", expand=True)
        scrolling.pack(side="right", fill="y")

        settings = ttk.Frame(outer, style="Card.TFrame")
        settings.pack(fill="x")
        self.mode = tk.StringVar(value=self.format_name("auto"))
        self.format_box = ttk.Combobox(
            settings, textvariable=self.mode, values=self.format_values(),
            width=22, state="readonly")
        self.register_text(
            ttk.Label(settings, style="Card.TLabel"), "input_format").grid(
                row=0, column=0, sticky="w")
        self.format_box.grid(row=0, column=1, sticky="w", padx=(7, 15))
        self.register_text(
            ttk.Label(settings, style="Card.TLabel"), "bits_per_sample").grid(
                row=0, column=2, sticky="w")
        self.length = tk.StringVar(value="1000000")
        length = ttk.Entry(settings, textvariable=self.length, width=11)
        length.grid(row=0, column=3, padx=(7, 0), sticky="w")

        self.register_text(
            ttk.Label(settings, style="Card.TLabel"), "alpha").grid(
                row=1, column=0, pady=6, sticky="w")
        self.alpha = tk.StringVar(value="0.01")
        alpha = ttk.Entry(settings, textvariable=self.alpha, width=10)
        alpha.grid(row=1, column=1, padx=(7, 15), sticky="w")
        self.register_text(
            ttk.Label(settings, style="Card.TLabel"), "workers").grid(
                row=1, column=2, sticky="w")
        self.workers = tk.StringVar(value=str(min(6, os.cpu_count() or 1)))
        workers = ttk.Spinbox(settings, from_=1, to=16, textvariable=self.workers, width=5)
        workers.grid(row=1, column=3, padx=(7, 0), sticky="w")

        options = ttk.Frame(outer, style="Card.TFrame")
        options.pack(fill="x")
        self.keep_tail = tk.BooleanVar()
        self.preview = tk.BooleanVar()
        tail = self.register_text(
            self.checkbutton(options, "", self.keep_tail), "keep_tail")
        preview = self.register_text(
            self.checkbutton(options, "", self.preview), "preview")
        tail.grid(row=0, column=0, sticky="w")
        preview.grid(row=1, column=0, sticky="w")
        self.inputs.extend((add, remove, self.file_list, self.format_box, length, alpha, workers, tail, preview))

    def standard_panel(self, frame):
        title = ttk.Frame(frame, style="Card.TFrame")
        title.pack(fill="x")
        self.register_text(
            ttk.Label(title, style="Section.TLabel"), "standards_title").pack(side="left")
        self.selection = ttk.Label(title, style="Card.TLabel")
        self.selection.pack(side="right")
        notebook = ttk.Notebook(frame)
        notebook.pack(fill="both", expand=True, pady=(8, 0))
        for family, standard in STANDARDS.items():
            tab = ttk.Frame(notebook, style="Card.TFrame", padding=(6, 4))
            tab_key = {"nist": "tab_nist", "gm": "tab_gm", "bsi": "tab_bsi"}[family]
            notebook.add(tab, text=self.t(tab_key))
            self.standard_tabs.append((notebook, [(tab, tab_key)]))
            header = ttk.Frame(tab, style="Card.TFrame")
            header.grid(row=0, column=0, columnspan=3, sticky="ew")
            ttk.Label(header, text=standard.title, style="Card.TLabel").pack(side="left")
            for key, value in (("clear", False), ("select_all", True)):
                button = self.register_text(ttk.Button(
                    header, command=lambda f=family, v=value: self.select_family(f, v)), key)
                button.pack(side="right", padx=(3, 0))
                self.inputs.append(button)
            for i, test in enumerate(standard.tests):
                variable = tk.BooleanVar(value=family == "nist")
                test_key = f"{family}.{test.id}"
                self.checks[test_key] = variable
                check = self.checkbutton(
                    tab, test.names[self.lang_index], variable, self.update_selection)
                self.test_widgets[test_key] = check
                self.inputs.append(check)
        self.layout_test_widgets()
        self.update_selection()

    def layout_test_widgets(self):
        columns = 3 if self.lang_index == 0 else 2
        positions = {}
        for key, widget in self.test_widgets.items():
            family = key.split(".", 1)[0]
            family_columns = 1 if family == "bsi" else columns
            index = positions.get(family, 0)
            widget.grid(row=1 + index // family_columns, column=index % family_columns, sticky="w")
            positions[family] = index + 1

    def update_selection(self):
        self.selection.configure(text=self.t("selected").format(
            count=sum(var.get() for var in self.checks.values()), total=len(TESTS)))

    def select_family(self, family, value):
        for key, variable in self.checks.items():
            if key.startswith(family + "."):
                variable.set(value)
        self.update_selection()

    def result_panel(self, frame):
        header = ttk.Frame(frame, style="Card.TFrame")
        header.pack(fill="x")
        self.register_text(
            ttk.Label(header, style="Section.TLabel"), "results_title").pack(side="left")
        self.totals = ttk.Label(header, text=self.t("waiting"), style="Card.TLabel")
        self.totals.pack(side="left", padx=15)
        self.export_button = self.register_text(
            ttk.Button(header, command=self.export, state="disabled"), "export_report")
        self.export_button.pack(side="right")
        notebook = ttk.Notebook(frame)
        notebook.pack(fill="both", expand=True, pady=(8, 0))
        aggregate = ttk.Frame(notebook, style="Card.TFrame")
        detail = ttk.Frame(notebook, style="Card.TFrame")
        notebook.add(aggregate, text=self.t("batch_tab"))
        notebook.add(detail, text=self.t("detail_tab"))
        self.standard_tabs.append((notebook, [(aggregate, "batch_tab"), (detail, "detail_tab")]))
        self.batch = self.table(aggregate, (
            ("standard", 100), ("test", 166), ("subtest", 116), ("bits", 86),
            ("pass_valid", 96), ("unevaluable", 86), ("pass_rate", 76), ("minimum", 76),
            ("uniformity", 100), ("batch_decision", 84)))
        selector = ttk.Frame(detail, style="Card.TFrame", padding=(2, 5))
        selector.pack(fill="x")
        self.register_text(
            ttk.Label(selector, style="Card.TLabel"), "sample").pack(side="left", padx=5)
        self.sample_var = tk.StringVar()
        self.sample_box = ttk.Combobox(selector, textvariable=self.sample_var, state="readonly", width=12)
        self.sample_box.pack(side="left")
        self.sample_box.bind("<<ComboboxSelected>>", self.show_sample)
        self.sample_meta = ttk.Label(selector, style="Card.TLabel")
        self.sample_meta.pack(side="left", padx=10)
        self.detail = self.table(detail, (
            ("standard", 95), ("test", 171), ("subtest", 115), ("statistic", 90),
            ("p_value", 91), ("decision", 74), ("params_note", 385)))

    def table(self, parent, columns):
        area = ttk.Frame(parent, style="Card.TFrame")
        area.pack(fill="both", expand=True)
        keys = [key for key, _ in columns]
        table = ttk.Treeview(area, columns=keys, show="headings", height=5)
        for key, width in columns:
            table.heading(key, text=self.t(key), anchor="w")
            table.column(key, width=width, minwidth=64, stretch=True)
        ys = ttk.Scrollbar(area, orient="vertical", command=table.yview)
        xs = ttk.Scrollbar(area, orient="horizontal", command=table.xview)
        table.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        area.columnconfigure(0, weight=1)
        area.rowconfigure(0, weight=1)
        table.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        table.tag_configure("alternate", background="#f1f6f8")
        table.tag_configure("fail", foreground="#a52e36")
        table.tag_configure("na", foreground=MUTED)
        table.bind("<MouseWheel>", self.table_mousewheel)
        self.tables.append((table, columns))
        return table

    @staticmethod
    def wheel_amount(event):
        if not event.delta:
            return 0
        steps = max(1, abs(event.delta) // 120)
        return (-steps if event.delta > 0 else steps) * 3

    def table_mousewheel(self, event):
        amount = self.wheel_amount(event)
        if amount:
            if event.state & 0x0001:
                event.widget.xview_scroll(amount, "units")
            else:
                event.widget.yview_scroll(amount, "units")
        return "break"

    def listbox_mousewheel(self, event):
        amount = self.wheel_amount(event)
        if amount:
            event.widget.yview_scroll(amount, "units")
        return "break"

    def add_files(self):
        for filename in filedialog.askopenfilenames(
                title=self.t("import_dialog_title"),
                filetypes=[(self.t("sample_files"), "*.bin *.dat *.txt *.bits *.hex *.raw"),
                           (self.t("all_files"), "*.*")]):
            if filename not in self.files:
                self.files.append(filename)
                self.file_list.insert("end", Path(filename).name + "  ·  " + str(Path(filename).parent))

    def remove_files(self):
        for index in reversed(self.file_list.curselection()):
            self.files.pop(index)
            self.file_list.delete(index)

    def start(self):
        selected = [key for key, variable in self.checks.items() if variable.get()]
        if not self.files or not selected:
            messagebox.showerror(self.t("error_input_title"), self.t("error_need_input"))
            return
        try:
            length, alpha, workers = int(self.length.get()), float(self.alpha.get()), int(self.workers.get())
        except ValueError:
            messagebox.showerror(self.t("error_input_title"), self.t("error_valid_params"))
            return
        if not 1 <= length <= 20_000_000 or not 0 < alpha < 1 or not 1 <= workers <= 16:
            messagebox.showerror(self.t("error_input_title"), self.t("error_params"))
            return
        self.run = Run([(filename, self.current_format_code()) for filename in self.files],
                       selected, length, self.keep_tail.get(), alpha, workers, self.preview.get())
        self.result = None
        self.batch.delete(*self.batch.get_children())
        self.detail.delete(*self.detail.get_children())
        self.sample_box.configure(values=())
        self.sample_var.set("")
        self.sample_meta.configure(text="")
        self.totals.configure(text=self.t("status_testing"))
        self.progress.configure(value=0, maximum=1)
        self.total = self.done = self.cached = 0
        self.started = time.monotonic()
        self.active = True
        self.status.set(self.t("status_preparing"))
        self.start_button.state(["disabled"])
        self.export_button.state(["disabled"])
        self.pause_button.state(["!disabled"])
        self.cancel_button.state(["!disabled"])
        for widget in self.inputs:
            widget.configure(state="disabled")
        Thread(target=self.execute, args=(self.run,), daemon=True).start()

    def execute(self, run):
        try:
            run.execute(self.emit)
        except Exception as error:
            self.emit("fatal", str(error))

    def emit(self, event, value):
        self.events.put((event, value))

    def pause(self):
        if self.run.paused.is_set():
            self.run.paused.clear()
            self.pause_button.configure(text=self.t("pause"))
            self.status.set(self.t("status_resume"))
        else:
            self.run.paused.set()
            self.pause_button.configure(text=self.t("continue"))
            self.status.set(self.t("status_paused"))

    def cancel(self):
        self.run.cancelled.set()
        self.pause_button.state(["disabled"])
        self.cancel_button.state(["disabled"])
        self.status.set(self.t("status_stopping"))

    def close(self):
        if self.active:
            self.closing = True
            self.cancel()
        elif not self.exporting:
            self.root.destroy()

    def poll(self):
        while True:
            try:
                event, value = self.events.get_nowait()
            except Empty:
                break
            if event == "status":
                if not self.run.cancelled.is_set():
                    if value.startswith("正在读取 "):
                        self.status.set(self.t("reading_file").format(
                            filename=value.removeprefix("正在读取 ")))
                    else:
                        self.status.set(value)
            elif event == "prepared":
                self.total = value
                self.progress.configure(maximum=value)
            elif event == "test" and not (self.run.cancelled.is_set() or self.run.paused.is_set()):
                sample, key = value
                self.status.set(self.t("running_test").format(
                    sample=sample, test=TESTS[key].names[self.lang_index]))
            elif event == "progress":
                count, self.cached = value
                self.done = count * len(self.run.selected)
                self.progress.configure(value=self.done)
            elif event in ("finish", "fatal"):
                if self.closing:
                    self.root.destroy()
                    return
                self.finish(event, value)
            elif event in ("exported", "export_error"):
                self.exporting = False
                self.start_button.state(["!disabled"])
                self.export_button.state(["!disabled"])
                if event == "exported":
                    self.status.set(self.t("status_saved"))
                    messagebox.showinfo(self.t("export_done"), "\n".join(str(path) for path in value))
                else:
                    messagebox.showerror(self.t("error_export_title"), value)
        if self.active:
            elapsed = int(time.monotonic() - self.started)
            self.clock.configure(text=self.t("clock").format(
                done=self.done, total=self.total,
                minutes=elapsed // 60, seconds=elapsed % 60))
        self.root.after(90, self.poll)

    def finish(self, event, value):
        self.active = False
        self.start_button.state(["!disabled"])
        self.pause_button.configure(text=self.t("pause"), state="disabled")
        self.cancel_button.state(["disabled"])
        for widget in self.inputs:
            widget.configure(state="readonly" if isinstance(widget, ttk.Combobox) else "normal")
        if event == "fatal":
            self.totals.configure(text=tr("error", self.lang_index))
            messagebox.showerror(self.t("error_test_title"),
                                 localize_error(value, self.lang_index))
            return
        status, meta = value
        self.result = status, meta, self.run.id
        self.status.set(self.t("status_summary").format(
            state=tr(status, self.lang_index), completed=meta["completed"],
            total=meta["total"], cached=meta["cached"]))
        if status == "error":
            messagebox.showerror(self.t("error_test_title"),
                                 localize_error(meta.get("error", self.t("unknown_error")),
                                                self.lang_index))
        if meta["completed"]:
            self.export_button.state(["!disabled"])
            self.render_results(meta, self.run.id)
        else:
            self.totals.configure(text=tr(status, self.lang_index))

    def render_results(self, meta, run_id):
        self.batch.delete(*self.batch.get_children())
        self.detail.delete(*self.detail.get_children())
        with closing(connect(DB)) as connection:
            totals, summary = summarize(rows(connection, run_id), meta)
            ids = [str(row[0]) for row in connection.execute(
                "SELECT sample FROM samples WHERE run=? ORDER BY sample", (run_id,))]
        passed, failed, missing = (totals.get(key, 0) for key in ("pass", "fail", "na"))
        rate = self.t("rate_suffix").format(rate=f"{passed / (passed + failed):.2%}") if passed + failed else ""
        self.totals.configure(text=self.t("totals").format(
            passed=passed, failed=failed, missing=missing, rate=rate))
        verdict = "fail" if any(row["state"] == "fail" for row in summary) else "na"
        if self.result[0] == "finished" and summary and all(row["state"] == "pass" for row in summary):
            verdict = "pass"
        self.status.set(self.t("status_summary").format(
            state=tr(self.result[0], self.lang_index), completed=meta["completed"],
            total=meta["total"], cached=meta["cached"]))
        self.status.set(self.status.get() + self.t("batch_verdict").format(
            verdict=tr(verdict, self.lang_index)))
        for index, row in enumerate(summary):
            test = row["test"]
            family = test.split(".", 1)[0]
            vals = (family.upper(), TESTS[test].names[self.lang_index],
                    tr("all_parts", self.lang_index) if row["part"] == "ALL" else row["part"], row["length"],
                    f'{row["passed"]} / {row["n"]}', row["missing"],
                    f'{row["passed"] / row["n"]:.2%}' if row["n"] else "—",
                    f'{row["minimum"]:.2%}' if row["minimum"] is not None else "—",
                    fmt(row["uniformity"]), tr(row["state"], self.lang_index))
            self.insert(self.batch, index, row["state"], vals)
        self.sample_box.configure(values=ids)
        if ids:
            self.sample_box.current(0)
            self.show_sample()

    @staticmethod
    def insert(table, index, state, values):
        table.insert("", "end", values=values, tags=(state, "alternate" if index % 2 else ""))

    def show_sample(self, _event=None):
        sample_id = int(self.sample_var.get())
        _, meta, run_id = self.result
        with closing(connect(DB)) as connection:
            record, tests = connection.execute("SELECT meta,tests FROM samples WHERE run=? AND sample=?",
                                               (run_id, sample_id)).fetchone()
        sample, tests = json.loads(record), json.loads(tests)
        filename = Path(meta["sources"][sample["file_id"] - 1]["path"]).name
        self.sample_meta.configure(text=self.t("sample_meta").format(
            filename=filename, offset=sample["offset"], length=sample["length"]))
        self.detail.delete(*self.detail.get_children())
        idx = 0
        for key, outcome in tests.items():
            family = key.split(".", 1)[0]
            alpha = 0.01 if family == "gm" else meta["alpha"]
            for metric in outcome["metrics"]:
                status = decision(metric, alpha)
                parameters = json.dumps(outcome["parameters"], ensure_ascii=False)
                reason = note(metric["reason"], self.lang_index)
                values = (family.upper(), TESTS[key].names[self.lang_index], metric["key"],
                          fmt(metric["statistic"]), fmt(metric["p"]), tr(status, self.lang_index),
                          "  ".join(text for text in (reason, parameters) if text))
                self.insert(self.detail, idx, status, values)
                idx += 1

    def choose_report_languages(self):
        result = {"languages": None, "format": "html"}
        dialog = tk.Toplevel(self.root)
        dialog.title(self.t("export_language_title"))
        dialog.configure(background=BG)
        dialog.transient(self.root)
        dialog.resizable(False, False)

        card = ttk.Frame(dialog, style="Card.TFrame", padding=(20, 16))
        card.pack(fill="both", expand=True, padx=14, pady=14)
        ttk.Label(
            card, text=self.t("export_language_title"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            card, text=self.t("export_language_hint"), style="Card.TLabel",
            wraplength=480, justify="left").pack(anchor="w", pady=(8, 12))

        variables = []
        options = ttk.Frame(card, style="Card.TFrame")
        options.pack(fill="x")
        for index, name in enumerate(LANGUAGE_NAMES):
            variable = tk.BooleanVar(value=index == self.lang_index)
            check = self.checkbutton(options, name, variable)
            check.pack(side="left", padx=(0, 16))
            variables.append(variable)

        format_frame = ttk.Frame(card, style="Card.TFrame")
        format_frame.pack(fill="x", pady=(14, 0))
        ttk.Label(
            format_frame, text=self.t("output_format"), style="Card.TLabel").pack(
                side="left")
        format_options = (
            ("html", "output_html"),
            ("pdf", "output_pdf"),
            ("html_pdf", "output_html_pdf"),
            ("docx", "output_word"),
        )
        format_value = tk.StringVar(value=self.t("output_html"))
        format_box = ttk.Combobox(
            format_frame, textvariable=format_value, state="readonly", width=22,
            values=[self.t(key) for _, key in format_options])
        format_box.pack(side="left", padx=(10, 0))

        buttons = ttk.Frame(card, style="Card.TFrame")
        buttons.pack(fill="x", pady=(16, 0))

        def cancel():
            dialog.destroy()

        def submit():
            selected = [index for index, variable in enumerate(variables) if variable.get()]
            if not selected:
                messagebox.showerror(
                    self.t("export_language_title"), self.t("export_language_required"),
                    parent=dialog)
                return
            result["languages"] = selected
            result["format"] = next(
                code for code, key in format_options if self.t(key) == format_value.get())
            dialog.destroy()

        ttk.Button(buttons, text=self.t("cancel"), command=cancel).pack(side="right")
        ttk.Button(
            buttons, text=self.t("next"), command=submit,
            style="Primary.TButton").pack(side="right", padx=(0, 7))
        dialog.bind("<Escape>", lambda _event: cancel())
        dialog.bind("<Return>", lambda _event: submit())
        dialog.protocol("WM_DELETE_WINDOW", cancel)
        dialog.update_idletasks()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - dialog.winfo_reqwidth()) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - dialog.winfo_reqheight()) // 2)
        dialog.geometry(f"+{x}+{y}")
        dialog.grab_set()
        dialog.focus_set()
        self.root.wait_window(dialog)
        if result["languages"] is None:
            return None
        return result["languages"], result["format"]

    def export(self):
        options = self.choose_report_languages()
        if not options:
            return
        languages, output_format = options
        if output_format == "pdf":
            extension, filetypes = ".pdf", [("PDF", "*.pdf")]
        elif output_format == "docx":
            extension, filetypes = ".docx", [(self.t("word_report"), "*.docx")]
        else:
            extension, filetypes = ".html", [(self.t("html_report"), "*.html")]
        filename = filedialog.asksaveasfilename(
            title=self.t("export_dialog_title"), initialfile="Randomness-Report",
            defaultextension=extension, filetypes=filetypes)
        if filename:
            status, meta, run_id = self.result
            self.exporting = True
            self.export_button.state(["disabled"])
            self.start_button.state(["disabled"])
            self.status.set(self.t("status_generating"))
            Thread(target=self.write_report,
                   args=(filename, run_id, status, meta, languages, output_format),
                   daemon=True).start()

    def write_report(self, filename, run_id, status, meta, languages, output_format):
        try:
            self.emit("exported", export_report(
                filename, DB, run_id, status, meta, languages=languages,
                output_format=output_format))
        except Exception as error:
            self.emit("export_error", str(error))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()
