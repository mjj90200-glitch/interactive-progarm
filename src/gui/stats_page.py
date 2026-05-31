"""StatsPage -- viewing statistics and generating error review."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class StatsPage(BasePage):
    """Page for viewing student stats and generating error review sets.

    UI: student filter + stats cards + error review generation.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._all_records = []

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="统计 & 错题",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", padx=24, pady=4)

        self._refresh_btn = ctk.CTkButton(
            toolbar, text="刷新数据", width=100,
            command=self._on_refresh,
        )
        self._refresh_btn.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            toolbar, text="筛选学生:", font=ctk.CTkFont(size=13),
        ).pack(side="left", padx=(12, 6))

        self._student_var = ctk.StringVar(value="全部学生")
        self._student_menu = ctk.CTkOptionMenu(
            toolbar, values=["全部学生"], variable=self._student_var,
            command=self._on_student_filter, width=140,
        )
        self._student_menu.pack(side="left", padx=(0, 8))

        self._export_btn = ctk.CTkButton(
            toolbar, text="📝 导出错题集", height=32,
            command=self._on_export_wrong,
        )
        self._export_btn.pack(side="right")

        # Content: stats cards + wrong list
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=2, column=0, sticky="nsew", padx=24, pady=8)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)

        # Stats cards row
        self._stats_row = ctk.CTkFrame(content, fg_color="transparent")
        self._stats_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self._stats_cards = {}

        # Wrong list
        self._wrong_frame = ctk.CTkScrollableFrame(content)
        self._wrong_frame.grid(row=1, column=0, sticky="nsew")
        self._wrong_frame.grid_columnconfigure(0, weight=1)

    def on_enter(self) -> None:
        self._on_refresh()

    def _on_refresh(self) -> None:
        all_files = self.controller.list_practice_records(status="graded")
        self._all_records = []
        for fname in all_files:
            try:
                r = self.controller.load_practice_record(fname)
                self._all_records.append(r)
            except Exception:
                continue

        # Update student filter
        students = sorted(set(
            r.student_name for r in self._all_records if r.student_name
        ))
        self._student_menu.configure(values=["全部学生"] + students)

        self._display_stats()

    def _display_stats(self) -> None:
        # Filter records
        selected = self._student_var.get()
        records = self._all_records
        if selected != "全部学生":
            records = [r for r in records if r.student_name == selected]

        # Clear stats cards
        for card in self._stats_cards.values():
            card.destroy()
        self._stats_cards.clear()

        if not records:
            ctk.CTkLabel(
                self._stats_row, text="暂无批改完成的记录",
                text_color=("gray50", "gray60"),
                font=ctk.CTkFont(size=14),
            ).pack(pady=20)
            return

        # Compute stats
        stats = self.controller.get_student_stats(records)

        labels_data = {
            "总练习次数": sum(s.total_exercises for s in stats.values()),
            "平均分": f"{sum(s.avg_score for s in stats.values()) / max(len(stats), 1):.1f}%",
            "总错题数": sum(s.total_wrong for s in stats.values()),
            "学生数": len(stats),
        }

        for i, (label, value) in enumerate(labels_data.items()):
            card = ctk.CTkFrame(self._stats_row)
            card.pack(side="left", padx=(0 if i == 0 else 12, 0), ipadx=16, ipady=12)
            ctk.CTkLabel(
                card, text=label, font=ctk.CTkFont(size=11),
                text_color=("gray50", "gray60"),
            ).pack(pady=(8, 0))
            ctk.CTkLabel(
                card, text=str(value), font=ctk.CTkFont(size=20, weight="bold"),
            ).pack(pady=(0, 8))
            self._stats_cards[label] = card

        self._populate_wrong_list(records, stats)

    def _populate_wrong_list(self, records, stats) -> None:
        for child in self._wrong_frame.winfo_children():
            child.destroy()

        ctk.CTkLabel(
            self._wrong_frame, text="学生成绩明细",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", pady=(4, 8))

        row_idx = 1
        for name, stat in stats.items():
            header = ctk.CTkFrame(self._wrong_frame, fg_color="transparent")
            header.grid(row=row_idx, column=0, sticky="ew", pady=(4, 2))
            ctk.CTkLabel(
                header, text=name, font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side="left", padx=(4, 12))
            ctk.CTkLabel(
                header,
                text=f"平均: {stat.avg_score:.1f}% | 最高: {stat.max_score:.1f}% | 最低: {stat.min_score:.1f}% | 错题: {stat.total_wrong}",
                font=ctk.CTkFont(size=12),
                text_color=("gray50", "gray60"),
            ).pack(side="left")
            row_idx += 1

            if stat.all_wrong_entries:
                wrong_text = "错题: "
                seen = set()
                unique_wrong = []
                for e in stat.all_wrong_entries:
                    key = str(e.formula)
                    if key not in seen:
                        seen.add(key)
                        unique_wrong.append(
                            f"{e.formula}(正确答案: {e.correct_answer})",
                        )
                wrong_text += ", ".join(unique_wrong[:15])
                if len(unique_wrong) > 15:
                    wrong_text += f" ... 等{len(unique_wrong)}题"

                ctk.CTkLabel(
                    self._wrong_frame, text=wrong_text,
                    font=ctk.CTkFont(size=11),
                    text_color=("gray40", "gray60"),
                    wraplength=700,
                ).grid(row=row_idx, column=0, sticky="w", padx=(20, 0), pady=(0, 4))
                row_idx += 1

    def _on_student_filter(self, choice: str) -> None:
        self._display_stats()

    def _on_export_wrong(self) -> None:
        selected = self._student_var.get()
        try:
            if selected != "全部学生":
                book = self.controller.generate_error_review_from_records(
                    self._all_records, student_name=selected,
                )
            else:
                book = self.controller.generate_error_review_from_records(
                    self._all_records,
                )

            if book.is_empty():
                self.show_info("提示", "所选学生没有错题")
                return

            filepath = self.controller._storage.save_exercise_book(book)
            self.show_info(
                "导出成功",
                f"错题集已保存至:\n{filepath}\n\n共 {len(book)} 道错题",
            )
        except Exception as e:
            self.show_error("导出失败", str(e))
