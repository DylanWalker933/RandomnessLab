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
from .model import decision
from .report import export, fmt, note, tr


BG = "#eef3f5"
DARK = "#102d41"
TEAL = "#087d6d"
INK = "#173647"
MUTED = "#456372"
FORMATS = {"自动识别": "auto", "原始二进制": "raw", "01 文本": "bits", "十六进制文本": "hex"}


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("随机数随机性检测平台")
        self.root.geometry("1220x830")
        self.root.minsize(970, 690)
        self.root.configure(background=BG)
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
        self.root.after(90, self.poll)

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

    def layout(self):
        masthead = tk.Frame(self.root, bg=DARK, padx=24, pady=16)
        masthead.pack(fill="x")
        tk.Label(masthead, text="随机数随机性检测平台", bg=DARK, fg="white",
                 font=("Microsoft YaHei UI", 22, "bold")).pack(side="left")
        tk.Label(masthead, text=f"阶段一  /  v{VERSION}", bg=DARK, fg="#a9dcd4",
                 font=("Microsoft YaHei UI", 10)).pack(side="right", pady=6)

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
        self.start_button = ttk.Button(toolbar, text="开始检测", command=self.start, style="Primary.TButton")
        self.start_button.pack(side="left")
        self.pause_button = ttk.Button(toolbar, text="暂停", command=self.pause, state="disabled")
        self.pause_button.pack(side="left", padx=(7, 0))
        self.cancel_button = ttk.Button(toolbar, text="结束任务", command=self.cancel, state="disabled")
        self.cancel_button.pack(side="left", padx=(7, 12))
        self.progress = ttk.Progressbar(toolbar, mode="determinate", maximum=1)
        self.progress.pack(side="left", fill="x", expand=True)
        self.clock = ttk.Label(toolbar, text="0 / 0", width=29, anchor="e")
        self.clock.pack(side="right")

        result = ttk.Frame(body, style="Card.TFrame", padding=(13, 10))
        result.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.result_panel(result)
        self.status = tk.StringVar(value="选择文件和检测项以开始。")
        ttk.Label(body, textvariable=self.status, anchor="w").grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

    def source_panel(self, outer):
        title = ttk.Frame(outer, style="Card.TFrame")
        title.pack(fill="x")
        ttk.Label(title, text="样本与切分", style="Section.TLabel").pack(side="left")
        add = ttk.Button(title, text="导入文件", command=self.add_files)
        add.pack(side="right")
        remove = ttk.Button(title, text="移除选中", command=self.remove_files)
        remove.pack(side="right", padx=(0, 5))

        list_frame = ttk.Frame(outer, style="Card.TFrame")
        list_frame.pack(fill="x", pady=(8, 7))
        self.file_list = tk.Listbox(list_frame, height=4, selectmode="extended", relief="flat",
                                    bg="#f1f6f8", fg=INK, highlightthickness=0,
                                    selectbackground="#cceae2", selectforeground=INK,
                                    font=("Microsoft YaHei UI", 10))
        scrolling = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=scrolling.set)
        self.file_list.pack(side="left", fill="x", expand=True)
        scrolling.pack(side="right", fill="y")

        settings = ttk.Frame(outer, style="Card.TFrame")
        settings.pack(fill="x")
        self.mode = tk.StringVar(value="自动识别")
        formats = ttk.Combobox(settings, textvariable=self.mode, values=list(FORMATS), width=13, state="readonly")
        ttk.Label(settings, text="输入格式", style="Card.TLabel").grid(row=0, column=0, sticky="w")
        formats.grid(row=0, column=1, sticky="w", padx=(7, 15))
        ttk.Label(settings, text="每段比特数", style="Card.TLabel").grid(row=0, column=2, sticky="w")
        self.length = tk.StringVar(value="1000000")
        length = ttk.Entry(settings, textvariable=self.length, width=11)
        length.grid(row=0, column=3, padx=(7, 0), sticky="w")

        ttk.Label(settings, text="NIST / Coron α", style="Card.TLabel").grid(row=1, column=0, pady=6, sticky="w")
        self.alpha = tk.StringVar(value="0.01")
        alpha = ttk.Entry(settings, textvariable=self.alpha, width=10)
        alpha.grid(row=1, column=1, padx=(7, 15), sticky="w")
        ttk.Label(settings, text="并行进程", style="Card.TLabel").grid(row=1, column=2, sticky="w")
        self.workers = tk.StringVar(value=str(min(6, os.cpu_count() or 1)))
        workers = ttk.Spinbox(settings, from_=1, to=16, textvariable=self.workers, width=5)
        workers.grid(row=1, column=3, padx=(7, 0), sticky="w")

        options = ttk.Frame(outer, style="Card.TFrame")
        options.pack(fill="x")
        self.keep_tail = tk.BooleanVar()
        self.preview = tk.BooleanVar()
        tail = ttk.Checkbutton(options, text="保留不足一段的尾部", variable=self.keep_tail, style="Card.TCheckbutton")
        preview = ttk.Checkbutton(options, text="仅预检前 10 个样本", variable=self.preview, style="Card.TCheckbutton")
        tail.pack(side="left")
        preview.pack(side="left", padx=(10, 0))
        self.inputs.extend((add, remove, self.file_list, formats, length, alpha, workers, tail, preview))

    def standard_panel(self, frame):
        title = ttk.Frame(frame, style="Card.TFrame")
        title.pack(fill="x")
        ttk.Label(title, text="检测标准与项目", style="Section.TLabel").pack(side="left")
        self.selection = ttk.Label(title, style="Card.TLabel")
        self.selection.pack(side="right")
        notebook = ttk.Notebook(frame)
        notebook.pack(fill="both", expand=True, pady=(8, 0))
        for family, standard in STANDARDS.items():
            tab = ttk.Frame(notebook, style="Card.TFrame", padding=(6, 4))
            notebook.add(tab, text={"nist": "NIST", "gm": "国密", "bsi": "德国 BSI"}[family])
            header = ttk.Frame(tab, style="Card.TFrame")
            header.grid(row=0, column=0, columnspan=3, sticky="ew")
            ttk.Label(header, text=standard.title, style="Card.TLabel").pack(side="left")
            for text, value in (("清空", False), ("全选", True)):
                button = ttk.Button(header, text=text, width=5,
                                    command=lambda f=family, v=value: self.select_family(f, v))
                button.pack(side="right", padx=(3, 0))
                self.inputs.append(button)
            for i, test in enumerate(standard.tests):
                variable = tk.BooleanVar(value=family == "nist")
                self.checks[f"{family}.{test.id}"] = variable
                check = ttk.Checkbutton(tab, text=test.names[0], variable=variable,
                                        style="Card.TCheckbutton", command=self.update_selection)
                columns = 1 if family == "bsi" else 3
                check.grid(row=1 + i // columns, column=i % columns, sticky="w")
                self.inputs.append(check)
        self.update_selection()

    def update_selection(self):
        self.selection.configure(text=f"已选 {sum(var.get() for var in self.checks.values())} / {len(TESTS)} 项")

    def select_family(self, family, value):
        for key, variable in self.checks.items():
            if key.startswith(family + "."):
                variable.set(value)
        self.update_selection()

    def result_panel(self, frame):
        header = ttk.Frame(frame, style="Card.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="检测结果", style="Section.TLabel").pack(side="left")
        self.totals = ttk.Label(header, text="等待运行", style="Card.TLabel")
        self.totals.pack(side="left", padx=15)
        self.report_language = tk.StringVar(value="中文")
        self.export_button = ttk.Button(header, text="导出报告", command=self.export, state="disabled")
        self.export_button.pack(side="right")
        ttk.Combobox(header, textvariable=self.report_language, state="readonly", width=9,
                     values=("中文", "English", "Français")).pack(side="right", padx=6)
        notebook = ttk.Notebook(frame)
        notebook.pack(fill="both", expand=True, pady=(8, 0))
        aggregate = ttk.Frame(notebook, style="Card.TFrame")
        detail = ttk.Frame(notebook, style="Card.TFrame")
        notebook.add(aggregate, text="批量汇总")
        notebook.add(detail, text="逐样本明细")
        self.batch = self.table(aggregate, (
            ("标准", 100), ("检测项", 166), ("子项", 116), ("比特数", 86),
            ("通过 / 有效", 96), ("不可判定", 86), ("通过率", 76), ("下限", 76),
            ("均匀性 P 值", 100), ("批量判定", 84)))
        selector = ttk.Frame(detail, style="Card.TFrame", padding=(2, 5))
        selector.pack(fill="x")
        ttk.Label(selector, text="样本", style="Card.TLabel").pack(side="left", padx=5)
        self.sample_var = tk.StringVar()
        self.sample_box = ttk.Combobox(selector, textvariable=self.sample_var, state="readonly", width=12)
        self.sample_box.pack(side="left")
        self.sample_box.bind("<<ComboboxSelected>>", self.show_sample)
        self.sample_meta = ttk.Label(selector, style="Card.TLabel")
        self.sample_meta.pack(side="left", padx=10)
        self.detail = self.table(detail, (
            ("标准", 95), ("检测项", 171), ("子项", 115), ("统计量", 90), ("P 值", 91),
            ("判定", 74), ("参数及说明", 385)))

    @staticmethod
    def table(parent, columns):
        area = ttk.Frame(parent, style="Card.TFrame")
        area.pack(fill="both", expand=True)
        keys = [key for key, _ in columns]
        table = ttk.Treeview(area, columns=keys, show="headings", height=5)
        for key, width in columns:
            table.heading(key, text=key, anchor="w")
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
        return table

    def add_files(self):
        for filename in filedialog.askopenfilenames(
                title="导入一个或多个样本文件",
                filetypes=[("样本文件", "*.bin *.dat *.txt *.bits *.hex *.raw"), ("所有文件", "*.*")]):
            if filename not in self.files:
                self.files.append(filename)
                self.file_list.insert("end", Path(filename).name + "  ·  " + str(Path(filename).parent))

    def remove_files(self):
        for index in reversed(self.file_list.curselection()):
            self.files.pop(index)
            self.file_list.delete(index)

    def start(self):
        selected = [key for key, variable in self.checks.items() if variable.get()]
        try:
            if not self.files or not selected:
                raise ValueError("请至少导入一个文件并勾选一项检测。")
            length, alpha, workers = int(self.length.get()), float(self.alpha.get()), int(self.workers.get())
            if not 1 <= length <= 20_000_000 or not 0 < alpha < 1 or not 1 <= workers <= 16:
                raise ValueError("每段比特数应为 1–20,000,000，α 应在 0 与 1 之间，并行进程数应为 1–16。")
        except ValueError as error:
            messagebox.showerror("请检查输入", str(error) if "。" in str(error) else "请输入有效的检测参数。")
            return
        self.run = Run([(filename, FORMATS[self.mode.get()]) for filename in self.files],
                       selected, length, self.keep_tail.get(), alpha, workers, self.preview.get())
        self.result = None
        self.batch.delete(*self.batch.get_children())
        self.detail.delete(*self.detail.get_children())
        self.sample_box.configure(values=())
        self.sample_var.set("")
        self.sample_meta.configure(text="")
        self.totals.configure(text="检测中")
        self.progress.configure(value=0, maximum=1)
        self.total = self.done = self.cached = 0
        self.started = time.monotonic()
        self.active = True
        self.status.set("正在准备样本")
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
            self.pause_button.configure(text="暂停")
            self.status.set("继续检测")
        else:
            self.run.paused.set()
            self.pause_button.configure(text="继续")
            self.status.set("已暂停派发，正在运行的样本会执行完毕。")

    def cancel(self):
        self.run.cancelled.set()
        self.pause_button.state(["disabled"])
        self.cancel_button.state(["disabled"])
        self.status.set("正在结束任务并保存已完成的结果。")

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
                    self.status.set(value)
            elif event == "prepared":
                self.total = value
                self.progress.configure(maximum=value)
            elif event == "test" and not (self.run.cancelled.is_set() or self.run.paused.is_set()):
                sample, key = value
                self.status.set(f"样本 {sample}  ·  {TESTS[key].names[0]}")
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
                    self.status.set("报告已保存")
                    messagebox.showinfo("导出完成", "\n".join(str(path) for path in value))
                else:
                    messagebox.showerror("导出失败", value)
        if self.active:
            elapsed = int(time.monotonic() - self.started)
            self.clock.configure(text=f"{self.done:,} / {self.total:,} 项  ·  {elapsed // 60:02}:{elapsed % 60:02}")
        self.root.after(90, self.poll)

    def finish(self, event, value):
        self.active = False
        self.start_button.state(["!disabled"])
        self.pause_button.configure(text="暂停", state="disabled")
        self.cancel_button.state(["disabled"])
        for widget in self.inputs:
            widget.configure(state="readonly" if isinstance(widget, ttk.Combobox) else "normal")
        if event == "fatal":
            self.totals.configure(text="执行失败")
            messagebox.showerror("检测失败", value)
            return
        status, meta = value
        self.result = status, meta, self.run.id
        self.status.set(f'{tr(status)}  ·  样本 {meta["completed"]:,} / {meta["total"]:,}'
                        f'  ·  缓存命中 {meta["cached"]:,} 项')
        if status == "error":
            messagebox.showerror("检测失败", meta.get("error", "未知错误"))
        if meta["completed"]:
            self.export_button.state(["!disabled"])
            self.render_results(meta, self.run.id)
        else:
            self.totals.configure(text=tr(status))

    def render_results(self, meta, run_id):
        with closing(connect(DB)) as connection:
            totals, summary = summarize(rows(connection, run_id), meta)
            ids = [str(row[0]) for row in connection.execute(
                "SELECT sample FROM samples WHERE run=? ORDER BY sample", (run_id,))]
        passed, failed, missing = (totals.get(key, 0) for key in ("pass", "fail", "na"))
        rate = f"  ·  通过率 {passed / (passed + failed):.2%}" if passed + failed else ""
        self.totals.configure(text=f"子项通过 {passed:,}  ·  未通过 {failed:,}  ·  不可判定 {missing:,}" + rate)
        verdict = "fail" if any(row["state"] == "fail" for row in summary) else "na"
        if self.result[0] == "finished" and summary and all(row["state"] == "pass" for row in summary):
            verdict = "pass"
        self.status.set(self.status.get() + f"  ·  批量判定 {tr(verdict)}")
        for index, row in enumerate(summary):
            test = row["test"]
            family = test.split(".", 1)[0]
            vals = (family.upper(), TESTS[test].names[0],
                    tr("all_parts") if row["part"] == "ALL" else row["part"], row["length"],
                    f'{row["passed"]} / {row["n"]}', row["missing"],
                    f'{row["passed"] / row["n"]:.2%}' if row["n"] else "—",
                    f'{row["minimum"]:.2%}' if row["minimum"] is not None else "—",
                    fmt(row["uniformity"]), tr(row["state"]))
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
        self.sample_meta.configure(text=f'{filename}  ·  偏移 {sample["offset"]:,} bit  ·  {sample["length"]:,} bit')
        self.detail.delete(*self.detail.get_children())
        idx = 0
        for key, outcome in tests.items():
            family = key.split(".", 1)[0]
            alpha = 0.01 if family == "gm" else meta["alpha"]
            for metric in outcome["metrics"]:
                status = decision(metric, alpha)
                parameters = json.dumps(outcome["parameters"], ensure_ascii=False)
                reason = note(metric["reason"])
                values = (family.upper(), TESTS[key].names[0], metric["key"],
                          fmt(metric["statistic"]), fmt(metric["p"]), tr(status),
                          "  ".join(text for text in (reason, parameters) if text))
                self.insert(self.detail, idx, status, values)
                idx += 1

    def export(self):
        lang = ("中文", "English", "Français").index(self.report_language.get())
        filename = filedialog.asksaveasfilename(
            title="导出报告", initialfile="Randomness-Report", defaultextension=".html",
            filetypes=[("可打印报告（HTML）", "*.html"), ("Word 摘要 + CSV 明细", "*.docx")])
        if filename:
            status, meta, run_id = self.result
            self.exporting = True
            self.export_button.state(["disabled"])
            self.start_button.state(["disabled"])
            self.status.set("正在生成报告")
            Thread(target=self.write_report, args=(filename, run_id, status, meta, lang), daemon=True).start()

    def write_report(self, filename, run_id, status, meta, lang):
        try:
            self.emit("exported", export(filename, DB, run_id, status, meta, lang))
        except Exception as error:
            self.emit("export_error", str(error))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()
