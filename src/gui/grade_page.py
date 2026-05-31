"""GradePage -- grade pending practice records."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class GradePage(BasePage):
    """Page for grading pending practice records.

    UI: pending records list + grade-one/grade-all buttons + result display.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._pending_files = []

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="批改操练",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # Action bar
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, sticky="ew", padx=24, pady=4)

        self._refresh_btn = ctk.CTkButton(
            action_bar, text="刷新列表", width=100,
            command=self._on_refresh,
        )
        self._refresh_btn.pack(side="left", padx=(0, 8))

        self._grade_all_btn = ctk.CTkButton(
            action_bar, text="⚡ 批量批改全部", height=34,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._on_grade_all,
        )
        self._grade_all_btn.pack(side="left")

        self._status_label = ctk.CTkLabel(
            action_bar, text="", font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        )
        self._status_label.pack(side="right")

        # Records list + Results split
        paned = ctk.CTkFrame(self, fg_color="transparent")
        paned.grid(row=2, column=0, sticky="nsew", padx=24, pady=8)
        paned.grid_columnconfigure(0, weight=0)
        paned.grid_columnconfigure(1, weight=1)
        paned.grid_rowconfigure(0, weight=1)

        # Left: pending records
        list_card = ctk.CTkFrame(paned)
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        list_card.grid_rowconfigure(0, weight=1)

        self._records_frame = ctk.CTkScrollableFrame(list_card, width=280)
        self._records_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        # Right: result
        result_card = ctk.CTkFrame(paned)
        result_card.grid(row=0, column=1, sticky="nsew")
        result_card.grid_rowconfigure(0, weight=1)

        self._result_text = ctk.CTkTextbox(result_card, font=ctk.CTkFont(size=13))
        self._result_text.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    def on_enter(self) -> None:
        self._on_refresh()

    def _on_refresh(self) -> None:
        self._pending_files = self.controller.list_practice_records(status="pending")
        for child in self._records_frame.winfo_children():
            child.destroy()

        if not self._pending_files:
            ctk.CTkLabel(
                self._records_frame, text="没有待批改的记录",
                text_color=("gray50", "gray60"),
            ).pack(pady=20)
            self._grade_all_btn.configure(state="disabled")
        else:
            self._grade_all_btn.configure(state="normal")
            for fname in self._pending_files:
                try:
                    r = self.controller.load_practice_record(fname)
                    label_text = f"{r.student_name} - {r.exercise_name} ({r.total_count}题)"
                except Exception:
                    label_text = fname

                row_frame = ctk.CTkFrame(self._records_frame, fg_color="transparent")
                row_frame.pack(fill="x", padx=4, pady=2)

                ctk.CTkLabel(row_frame, text=label_text, font=ctk.CTkFont(size=12)).pack(side="left", padx=4)

                btn = ctk.CTkButton(
                    row_frame, text="批改", width=50, height=26,
                    command=lambda f=fname: self._on_grade_one(f),
                )
                btn.pack(side="right", padx=4)

    def _on_grade_one(self, filename: str) -> None:
        try:
            record = self.controller.load_practice_record(filename)
        except Exception as e:
            self.show_error("加载失败", str(e))
            return

        # Find matching book
        book = self._find_book(record.exercise_name)
        if book is None:
            self.show_error("批改失败", f"找不到习题集 '{record.exercise_name}'")
            return

        try:
            result = self.controller.on_grade(record, book)
            self.controller.update_record(record, filename)
            self._show_result(record.student_name, record.exercise_name, result)
            self._on_refresh()
        except Exception as e:
            self.show_error("批改失败", str(e))

    def _on_grade_all(self) -> None:
        self._grade_all_btn.configure(state="disabled", text="批改中...")
        self.update_idletasks()

        graded_count = 0
        errors = []
        results_text = []

        for fname in self._pending_files:
            try:
                record = self.controller.load_practice_record(fname)
                book = self._find_book(record.exercise_name)
                if book is None:
                    errors.append(f"{fname}: 找不到习题集")
                    continue
                result = self.controller.on_grade(record, book)
                self.controller.update_record(record, fname)
                graded_count += 1
                results_text.append(
                    f"[{record.student_name}] {record.exercise_name}: "
                    f"{result.correct}/{result.total} ({result.score_percent:.0f}%)",
                )
            except Exception as e:
                errors.append(f"{fname}: {e}")

        self._result_text.delete("1.0", "end")
        self._result_text.insert("1.0", "=== 批量批改完成 ===\n\n")
        self._result_text.insert("end", f"成功批改: {graded_count} 条\n")
        for line in results_text:
            self._result_text.insert("end", f"  {line}\n")
        if errors:
            self._result_text.insert("end", f"\n失败: {len(errors)} 条\n")
            for err in errors:
                self._result_text.insert("end", f"  {err}\n")

        self._status_label.configure(
            text=f"✅ 批改完成: {graded_count} 条",
            text_color=("green", "lightgreen"),
        )
        self._grade_all_btn.configure(state="normal", text="⚡ 批量批改全部")
        self._on_refresh()

    def _show_result(self, student: str, exercise: str, result) -> None:
        self._result_text.delete("1.0", "end")
        lines = [
            "=== 批改结果 ===",
            f"学生: {student}",
            f"习题集: {exercise}",
            f"得分: {result.correct}/{result.total} ({result.score_percent:.0f}%)",
            f"正确: {result.correct} 题 | 错误: {result.wrong} 题",
            "",
        ]
        if result.wrong_entries:
            lines.append("--- 错题 ---")
            for e in result.wrong_entries:
                lines.append(
                    f"  第{e.index:2d}题: {e.formula}"
                    f"你的答案={e.student_answer}, 正确答案={e.correct_answer}",
                )
        self._result_text.insert("1.0", "\n".join(lines))

    def _find_book(self, name: str):
        for ef in self.controller.list_exercise_books():
            try:
                b = self.controller.load_exercise_book(ef)
                if b.name == name:
                    return b
            except Exception:
                continue
        return None
