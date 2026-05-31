"""GeneratePage -- batch generate exercise books."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class GeneratePage(BasePage):
    """Page for batch generating arithmetic exercise books.

    UI: type dropdown + count entry + generate button + status label.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 16))

        ctk.CTkLabel(
            title_frame, text="批量生成练习题",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="选择题型与数量，一键生成练习题集并自动保存为 CSV 文件",
            font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        ).pack(anchor="w")

        # Options card
        card = ctk.CTkFrame(self)
        card.grid(row=1, column=0, sticky="ew", padx=24, pady=8)
        card.grid_columnconfigure(1, weight=1)

        # Problem type
        ctk.CTkLabel(
            card, text="题目类型", font=ctk.CTkFont(size=14),
        ).grid(row=0, column=0, sticky="w", padx=(16, 8), pady=(16, 4))

        type_labels = self.controller.get_type_labels()
        self._type_var = ctk.StringVar(value="加法练习题")
        self._type_menu = ctk.CTkOptionMenu(
            card,
            values=[type_labels["addition"], type_labels["subtraction"], type_labels["mixed"]],
            variable=self._type_var,
            width=200,
        )
        self._type_menu.grid(row=0, column=1, sticky="w", padx=(8, 16), pady=(16, 4))

        # Count
        ctk.CTkLabel(
            card, text="题目数量", font=ctk.CTkFont(size=14),
        ).grid(row=1, column=0, sticky="w", padx=(16, 8), pady=(4, 4))

        count_frame = ctk.CTkFrame(card, fg_color="transparent")
        count_frame.grid(row=1, column=1, sticky="w", padx=(8, 16), pady=(4, 4))

        self._count_var = ctk.StringVar(value="50")

        self._count_entry = ctk.CTkEntry(
            count_frame,
            width=100,
            textvariable=self._count_var,
        )
        self._count_entry.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            count_frame, text="(1-200)", font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).pack(side="left")

        # Generate button
        self._generate_btn = ctk.CTkButton(
            card,
            text="⚡ 生成练习题集",
            height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_generate,
        )
        self._generate_btn.grid(row=2, column=0, columnspan=2, sticky="ew",
                                padx=16, pady=(16, 20))

        # Status area
        self._status_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        )
        self._status_label.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 8))

    # -- Event handlers --

    def _on_generate(self) -> None:
        try:
            count = int(self._count_var.get())
        except ValueError:
            self.show_error("输入错误", "题目数量必须是整数")
            return

        if count < 1 or count > 200:
            self.show_error("输入错误", "题目数量必须在 1-200 之间")
            return

        type_label = self._type_var.get()
        # Map display label back to type key
        type_labels = self.controller.get_type_labels()
        problem_type = "addition"
        for key, label in type_labels.items():
            if label == type_label:
                problem_type = key
                break

        self._generate_btn.configure(state="disabled", text="生成中...")
        self._status_label.configure(text="正在生成...")
        self.update_idletasks()

        try:
            filepath = self.controller.on_generate_and_save(
                count=count, problem_type=problem_type,
            )
            book = self.controller.load_exercise_book(
                filepath.split("/")[-1],
            )
            self._status_label.configure(
                text=f"✅ 成功！已生成 {len(book)} 道题目 → {filepath}",
                text_color=("green", "lightgreen"),
            )
        except Exception as e:
            self._status_label.configure(
                text=f"❌ 生成失败: {e}",
                text_color=("red", "lightcoral"),
            )
            self.show_error("生成失败", str(e))
        finally:
            self._generate_btn.configure(state="normal", text="⚡ 生成练习题集")
