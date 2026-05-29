from __future__ import annotations

import queue
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk
import tkinter as tk

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cutpdf.pdf_splitter import collect_pdf_inputs, split_pdf_by_page_count


APP_TITLE = "CutPDF PDF 拆分工具"


class CutPdfApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("760x560")
        self.minsize(680, 500)

        self.input_mode = tk.StringVar(value="file")
        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.pages_per_file = tk.StringVar(value="10")
        self.overwrite = tk.BooleanVar(value=False)
        self.status_text = tk.StringVar(value="请选择 PDF 文件或文件夹")
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.worker: threading.Thread | None = None

        self._build_ui()
        self.after(100, self._drain_events)

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)

        padding = {"padx": 16, "pady": 8}

        source_frame = ttk.LabelFrame(self, text="输入")
        source_frame.grid(row=0, column=0, sticky="ew", **padding)
        source_frame.columnconfigure(1, weight=1)

        ttk.Radiobutton(
            source_frame,
            text="单个 PDF",
            value="file",
            variable=self.input_mode,
            command=self._clear_input,
        ).grid(row=0, column=0, sticky="w", padx=10, pady=8)
        ttk.Radiobutton(
            source_frame,
            text="文件夹 PDF",
            value="folder",
            variable=self.input_mode,
            command=self._clear_input,
        ).grid(row=0, column=1, sticky="w", padx=10, pady=8)

        ttk.Label(source_frame, text="路径").grid(row=1, column=0, sticky="w", padx=10, pady=8)
        ttk.Entry(source_frame, textvariable=self.input_path).grid(row=1, column=1, sticky="ew", pady=8)
        ttk.Button(source_frame, text="选择", command=self._browse_input).grid(row=1, column=2, padx=10, pady=8)

        output_frame = ttk.LabelFrame(self, text="输出")
        output_frame.grid(row=1, column=0, sticky="ew", **padding)
        output_frame.columnconfigure(1, weight=1)

        ttk.Label(output_frame, text="输出目录").grid(row=0, column=0, sticky="w", padx=10, pady=8)
        ttk.Entry(output_frame, textvariable=self.output_dir).grid(row=0, column=1, sticky="ew", pady=8)
        ttk.Button(output_frame, text="选择", command=self._browse_output).grid(row=0, column=2, padx=10, pady=8)

        options_frame = ttk.LabelFrame(self, text="拆分设置")
        options_frame.grid(row=2, column=0, sticky="ew", **padding)
        options_frame.columnconfigure(3, weight=1)

        ttk.Label(options_frame, text="每份页数").grid(row=0, column=0, sticky="w", padx=10, pady=8)
        ttk.Spinbox(
            options_frame,
            from_=1,
            to=9999,
            textvariable=self.pages_per_file,
            width=10,
        ).grid(row=0, column=1, sticky="w", pady=8)
        ttk.Checkbutton(
            options_frame,
            text="覆盖同名输出文件",
            variable=self.overwrite,
        ).grid(row=0, column=2, sticky="w", padx=20, pady=8)

        action_frame = ttk.Frame(self)
        action_frame.grid(row=3, column=0, sticky="ew", **padding)
        action_frame.columnconfigure(0, weight=1)

        self.progress = ttk.Progressbar(action_frame, mode="determinate")
        self.progress.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.start_button = ttk.Button(action_frame, text="开始拆分", command=self._start_split)
        self.start_button.grid(row=0, column=1)

        ttk.Label(self, textvariable=self.status_text).grid(row=4, column=0, sticky="ew", padx=16)

        log_frame = ttk.LabelFrame(self, text="日志")
        log_frame.grid(row=5, column=0, sticky="nsew", **padding)
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, state="disabled", wrap="word")
        self.log_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

    def _clear_input(self) -> None:
        self.input_path.set("")
        self.status_text.set("请选择 PDF 文件或文件夹")

    def _browse_input(self) -> None:
        if self.input_mode.get() == "file":
            selected = filedialog.askopenfilename(
                title="选择 PDF 文件",
                filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")],
            )
        else:
            selected = filedialog.askdirectory(title="选择包含 PDF 的文件夹")

        if selected:
            self.input_path.set(selected)
            if not self.output_dir.get():
                default_output = Path(selected)
                if default_output.is_file():
                    default_output = default_output.parent
                self.output_dir.set(str(default_output / "output"))

    def _browse_output(self) -> None:
        selected = filedialog.askdirectory(title="选择输出目录")
        if selected:
            self.output_dir.set(selected)

    def _start_split(self) -> None:
        if self.worker and self.worker.is_alive():
            return

        try:
            input_path, output_dir, pages = self._validate_form()
            inputs = collect_pdf_inputs(input_path)
        except Exception as error:
            messagebox.showerror(APP_TITLE, str(error))
            return

        if not inputs:
            messagebox.showwarning(APP_TITLE, "未找到当前层 PDF 文件")
            return

        self.progress.configure(maximum=len(inputs), value=0)
        self.start_button.configure(state="disabled")
        self._clear_log()
        self.status_text.set(f"准备处理 {len(inputs)} 个 PDF")

        args = (inputs, output_dir, pages, self.overwrite.get())
        self.worker = threading.Thread(target=self._run_split_worker, args=args, daemon=True)
        self.worker.start()

    def _validate_form(self) -> tuple[Path, Path, int]:
        raw_input = self.input_path.get().strip()
        raw_output = self.output_dir.get().strip()
        if not raw_input:
            raise ValueError("请选择输入 PDF 或文件夹")
        if not raw_output:
            raise ValueError("请选择输出目录")

        input_path = Path(raw_input)
        output_dir = Path(raw_output)

        try:
            pages = int(self.pages_per_file.get())
        except ValueError as error:
            raise ValueError("每份页数必须是整数") from error
        if pages < 1:
            raise ValueError("每份页数必须大于 0")
        return input_path, output_dir, pages

    def _run_split_worker(
        self,
        inputs: list[Path],
        output_dir: Path,
        pages_per_file: int,
        overwrite: bool,
    ) -> None:
        success_count = 0
        failure_count = 0
        for index, source in enumerate(inputs, start=1):
            self.events.put(("log", f"[{index}/{len(inputs)}] 处理：{source.name}"))
            try:
                outputs = split_pdf_by_page_count(
                    source,
                    output_dir,
                    pages_per_file,
                    overwrite=overwrite,
                )
            except Exception as error:
                failure_count += 1
                self.events.put(("log", f"  失败：{error}"))
            else:
                success_count += 1
                self.events.put(("log", f"  完成：生成 {len(outputs)} 个文件"))
            self.events.put(("progress", index))

        self.events.put(("done", (success_count, failure_count, output_dir)))

    def _drain_events(self) -> None:
        while True:
            try:
                event, payload = self.events.get_nowait()
            except queue.Empty:
                break

            if event == "log":
                self._append_log(str(payload))
            elif event == "progress":
                self.progress.configure(value=int(payload))
            elif event == "done":
                success_count, failure_count, output_dir = payload
                self.start_button.configure(state="normal")
                self.status_text.set(f"完成：成功 {success_count} 个，失败 {failure_count} 个")
                messagebox.showinfo(
                    APP_TITLE,
                    f"处理完成\n成功：{success_count}\n失败：{failure_count}\n输出目录：{output_dir}",
                )

        self.after(100, self._drain_events)

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")


def main() -> None:
    app = CutPdfApp()
    app.mainloop()


if __name__ == "__main__":
    main()
