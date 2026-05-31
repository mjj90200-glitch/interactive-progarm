"""MainWindow -- application shell with sidebar navigation and page container."""

from typing import Dict, Optional

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController
from src.gui.generate_page import GeneratePage
from src.gui.browse_page import BrowsePage
from src.gui.answer_entry_page import AnswerEntryPage
from src.gui.grade_page import GradePage
from src.gui.practice_page import PracticePage
from src.gui.stats_page import StatsPage

NAV_ITEMS = [
    ("generate",      "① 生成练习题",   "⚡", GeneratePage),
    ("browse",        "② 浏览习题集",   "📋", BrowsePage),
    ("answer_entry",  "③ 录入答案",     "✏️", AnswerEntryPage),
    ("grade",         "④ 批改操练",     "✓",  GradePage),
    ("practice",      "⑤ 交互练习",     "🎮", PracticePage),
    ("stats",         "⑥ 统计 & 错题",  "📊", StatsPage),
]

SIDEBAR_WIDTH = 200
APP_TITLE = "口算练习软件"
APP_GEOMETRY = "1100x700"


class MainWindow(ctk.CTk):
    """Top-level application window with sidebar + content area."""

    def __init__(
        self,
        controller: Optional[GUIController] = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)

        self.title(APP_TITLE)
        self.geometry(APP_GEOMETRY)
        self.minsize(900, 600)

        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")

        self._controller = controller or GUIController()
        self._pages: Dict[str, BasePage] = {}
        self._active_page_key: Optional[str] = None
        self._nav_buttons: Dict[str, ctk.CTkButton] = {}

        self._build_sidebar()
        self._build_content_area()
        self._show_page("generate")

    # -- Sidebar --

    def _build_sidebar(self) -> None:
        self._sidebar = ctk.CTkFrame(self, width=SIDEBAR_WIDTH, corner_radius=0)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        # Logo area
        logo_frame = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=12, pady=(20, 16))

        ctk.CTkLabel(
            logo_frame, text="口算练习",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=("gray10", "gray90"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            logo_frame, text="小学数学口算工具",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).pack(anchor="w")

        # Separator
        ctk.CTkFrame(
            self._sidebar, height=1, fg_color=("gray75", "gray25"),
        ).pack(fill="x", padx=16, pady=(0, 8))

        # Nav buttons
        for key, label, icon, _ in NAV_ITEMS:
            btn = ctk.CTkButton(
                self._sidebar,
                text=f"  {icon}  {label}",
                anchor="w",
                height=40,
                corner_radius=6,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray75", "gray30"),
                font=ctk.CTkFont(size=13),
                command=lambda k=key: self._show_page(k),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._nav_buttons[key] = btn

        # Bottom spacer
        ctk.CTkFrame(
            self._sidebar, fg_color="transparent",
        ).pack(fill="both", expand=True)

    # -- Content area --

    def _build_content_area(self) -> None:
        self._content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self._content_frame.pack(side="right", fill="both", expand=True)

    # -- Page management --

    def _show_page(self, key: str) -> None:
        # Deactivate previous
        if self._active_page_key and self._active_page_key in self._pages:
            self._pages[self._active_page_key].on_leave()
            self._pages[self._active_page_key].pack_forget()

        # Highlight active nav button
        for btn_key, btn in self._nav_buttons.items():
            if btn_key == key:
                btn.configure(
                    fg_color=("gray75", "gray30"),
                    text_color=("gray10", "gray90"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=("gray10", "gray90"),
                )

        # Lazy-load page
        if key not in self._pages:
            page_class = None
            for item_key, _, _, cls in NAV_ITEMS:
                if item_key == key:
                    page_class = cls
                    break
            if page_class is None:
                return

            page = page_class(self._content_frame, self._controller)
            page.build_ui()
            self._pages[key] = page

        self._pages[key].pack(fill="both", expand=True)
        self._pages[key].on_enter()
        self._active_page_key = key

    # -- Public API --

    def navigate_to(self, key: str) -> None:
        """Navigate to a specific page by key."""
        self._show_page(key)

    def get_controller(self) -> GUIController:
        return self._controller

    def run(self) -> None:
        """Start the Tkinter main loop."""
        self.mainloop()
