"""AnswerEntryPage -- enter student answers for a selected exercise book."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController
from src.models.practice_record import PracticeRecord, AnswerEntry


class AnswerEntryPage(BasePage):
    """Page for entering student answers against a chosen exercise book.

    UI: book selector + student name + dynamic answer entry grid + save button.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._book = None
        self._answer_entries = []

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="录入答案",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # Top bar: book selector + name
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.grid(row=1, column=0, sticky="ew", padx=24, pady=4)
        top_bar.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            top_bar, text="选择习题集:", font=ctk.CTkFont(size=13),
        ).grid(row=0, column=0, sticky="w", padx=(0, 6))

        self._book_var = ctk.StringVar(value="请选择...")
        self._book_menu = ctk.CTkOptionMenu(
            top_bar, values=["请先刷新..."], variable=self._book_var,
            command=self._on_book_selected, width=220,
        )
        self._book_menu.grid(row=0, column=1, sticky="w", padx=(0, 12))

        self._refresh_books_btn = ctk.CTkButton(
            top_bar, text="刷新", width=60, command=self._on_refresh_books,
        )
        self._refresh_books_btn.grid(row=0, column=2, sticky="w", padx=(0, 16))

        ctk.CTkLabel(
            top_bar, text="学生姓名:", font=ctk.CTkFont(size=13),
        ).grid(row=0, column=3, sticky="e", padx=(0, 6))

        self._name_entry = ctk.CTkEntry(top_bar, width=140, placeholder_text="输入姓名")
        self._name_entry.grid(row=0, column=4, sticky="e")

        # Divider
        ctk.CTkFrame(
            self, height=1, fg_color=("gray80", "gray30"),
        ).grid(row=2, column=0, sticky="ew", padx=24, pady=(8, 4))

        # Scrollable answer area
        self._scroll_frame = ctk.CTkScrollableFrame(self, height=380)
        self._scroll_frame.grid(row=3, column=0, sticky="nsew", padx=24, pady=8)
        self._scroll_frame.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Bottom bar: save button
        bottom_bar = ctk.CTkFrame(self, fg_color="transparent")
        bottom_bar.grid(row=4, column=0, sticky="ew", padx=24, pady=(4, 16))

        self._save_btn = ctk.CTkButton(
            bottom_bar, text="💾 保存操练记录", height=38,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._on_save,
            state="disabled",
        )
        self._save_btn.pack(side="right")

        self._status_label = ctk.CTkLabel(
            bottom_bar, text="", font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        )
        self._status_label.pack(side="right", padx=(0, 16))

    def on_enter(self) -> None:
        self._on_refresh_books()

    def _on_refresh_books(self) -> None:
        files = self.controller.list_exercise_books()
        if not files:
            files = ["(无习题集)"]
        self._book_menu.configure(values=files)
        if files and files[0] != "(无习题集)":
            self._book_var.set(files[0])
            self._on_book_selected(files[0])

    def _on_book_selected(self, filename: str) -> None:
        if not filename or filename in ("请选择...", "(无习题集)"):
            return
        try:
            self._book = self.controller.load_exercise_book(filename)
            self._build_answer_grid()
            self._save_btn.configure(state="normal")
        except Exception as e:
            self.show_error("加载失败", str(e))

    def _build_answer_grid(self) -> None:
        for child in self._scroll_frame.winfo_children():
            child.destroy()
        self._answer_entries.clear()

        if not self._book:
            return

        header = ctk.CTkFrame(self._scroll_frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        header.grid_columnconfigure(2, weight=1)
        ctk.CTkLabel(header, text="#", width=30, font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0)
        ctk.CTkLabel(header, text="题目", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=1, padx=(8, 16))
        ctk.CTkLabel(header, text="你的答案", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=2)

        for i, formula in enumerate(self._book, start=1):
            row_frame = ctk.CTkFrame(self._scroll_frame, fg_color="transparent")
            row_frame.grid(row=i, column=0, sticky="ew", pady=1)

            ctk.CTkLabel(row_frame, text=str(i), width=30, font=ctk.CTkFont(size=13)).pack(side="left", padx=(4, 8))
            ctk.CTkLabel(row_frame, text=str(formula), font=ctk.CTkFont(size=14)).pack(side="left", padx=(0, 16))

            entry = ctk.CTkEntry(row_frame, width=100, placeholder_text="?")
            entry.pack(side="left")
            entry.bind("<Return>", lambda e, idx=i: self._focus_next(idx))
            self._answer_entries.append(entry)

    def _focus_next(self, current_idx: int) -> None:
        if current_idx < len(self._answer_entries):
            self._answer_entries[current_idx].focus()

    def _on_save(self) -> None:
        if not self._book:
            self.show_error("保存失败", "请先选择习题集")
            return

        student_name = self._name_entry.get().strip()
        if not student_name:
            self.show_error("保存失败", "请输入学生姓名")
            return

        record = PracticeRecord(student_name, self._book.name)
        has_empty = False

        for i, (formula, entry) in enumerate(
            zip(self._book, self._answer_entries), start=1,
        ):
            answer_str = entry.get().strip()
            if not answer_str:
                has_empty = True
                continue
            try:
                answer = int(answer_str)
            except ValueError:
                self.show_error("输入错误", f"第 {i} 题答案 '{answer_str}' 不是有效整数")
                return
            record.add_entry(AnswerEntry(
                index=i, formula=formula,
                student_answer=answer,
                correct_answer=0, is_correct=False,
            ))

        if record.total_count == 0:
            self.show_error("保存失败", "至少需要填写一道题的答案")
            return

        try:
            filepath = self.controller.save_record(record)
            msg = f"✅ 已保存！学生: {student_name}, 共 {record.total_count} 题"
            if has_empty:
                msg += f"\n⚠️ 有部分题目未作答"
            self._status_label.configure(
                text=msg,
                text_color=("green", "lightgreen"),
            )
        except Exception as e:
            self._status_label.configure(
                text=f"❌ 保存失败: {e}",
                text_color=("red", "lightcoral"),
            )
