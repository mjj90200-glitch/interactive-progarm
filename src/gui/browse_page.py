"""BrowsePage -- view and inspect saved exercise books."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class BrowsePage(BasePage):
    """Page for browsing saved exercise books.

    UI: file list on left, preview/details on right.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="浏览习题集",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # File list + Preview split
        paned = ctk.CTkFrame(self, fg_color="transparent")
        paned.grid(row=1, column=0, rowspan=2, sticky="nsew", padx=24, pady=8)
        paned.grid_columnconfigure(0, weight=0)
        paned.grid_columnconfigure(1, weight=1)
        paned.grid_rowconfigure(0, weight=1)

        # Left: File list
        list_card = ctk.CTkFrame(paned)
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        list_card.grid_rowconfigure(1, weight=1)
        list_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            list_card, text="已保存的习题集",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))

        self._file_listbox = ctk.CTkScrollableFrame(list_card, width=280)
        self._file_listbox.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))

        self._refresh_btn = ctk.CTkButton(
            list_card, text="刷新列表", width=100,
            command=self._on_refresh,
        )
        self._refresh_btn.grid(row=2, column=0, pady=(0, 12))

        # Right: Preview
        preview_card = ctk.CTkFrame(paned)
        preview_card.grid(row=0, column=1, sticky="nsew")
        preview_card.grid_rowconfigure(1, weight=1)
        preview_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            preview_card, text="习题集详情",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))

        self._preview_text = ctk.CTkTextbox(preview_card, font=ctk.CTkFont(size=13))
        self._preview_text.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))

        self._selected_file: str = ""

    def on_enter(self) -> None:
        self._refresh_file_list()

    def _refresh_file_list(self) -> None:
        for child in self._file_listbox.winfo_children():
            child.destroy()

        files = self.controller.list_exercise_books()
        if not files:
            ctk.CTkLabel(
                self._file_listbox,
                text="暂无习题集\n请先生成",
                text_color=("gray50", "gray60"),
            ).pack(pady=20)
            return

        for fname in files:
            btn = ctk.CTkButton(
                self._file_listbox,
                text=fname,
                anchor="w",
                height=32,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray75", "gray30"),
                command=lambda f=fname: self._on_file_select(f),
            )
            btn.pack(fill="x", padx=4, pady=1)

    def _on_file_select(self, filename: str) -> None:
        self._selected_file = filename
        try:
            book = self.controller.load_exercise_book(filename)
            self._preview_text.delete("1.0", "end")
            lines = [
                f"文件名: {filename}",
                f"题型: {book.name}",
                f"问题类型: {book.problem_type}",
                f"题目数量: {len(book)}",
                f"创建时间: {book.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
                f"",
                f"题目分布: {book.count_by_operator()}",
                f"",
                f"{'─' * 50}",
                f"",
            ]
            for i, formula in enumerate(book, start=1):
                lines.append(
                    f"  {i:3d}. {str(formula)}(答案: {formula.get_answer()})",
                )
            self._preview_text.insert("1.0", "\n".join(lines))
        except Exception as e:
            self._preview_text.delete("1.0", "end")
            self._preview_text.insert("1.0", f"加载失败: {e}")

    def _on_refresh(self) -> None:
        self._preview_text.delete("1.0", "end")
        self._refresh_file_list()
