"""BasePage -- abstract base for all GUI pages."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import customtkinter as ctk

if TYPE_CHECKING:
    from src.gui.gui_controller import GUIController


class BasePage(ctk.CTkFrame, ABC):
    """Abstract base class for all application pages.

    Each page is a CTkFrame that fills the content area of MainWindow.
    Subclasses must implement build_ui().
    """

    def __init__(self, master, controller: "GUIController", **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.controller = controller
        self._observers_attached = False

    @abstractmethod
    def build_ui(self) -> None:
        """Build the page's widget tree. Called once during __init__."""

    def on_enter(self) -> None:
        """Called when this page becomes visible.

        Override in subclasses to refresh data, attach observers, etc.
        """

    def on_leave(self) -> None:
        """Called when this page is hidden.

        Override in subclasses to detach observers, cancel timers, etc.
        Subclasses must call super().on_leave().
        """
        self._observers_attached = False

    def show_error(self, title: str, message: str) -> None:
        """Show an error dialog."""
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("400x180")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        lbl = ctk.CTkLabel(dialog, text=message, wraplength=340,
                           font=ctk.CTkFont(size=13))
        lbl.pack(pady=(30, 10))

        btn = ctk.CTkButton(
            dialog, text="确定", width=100,
            command=dialog.destroy,
        )
        btn.pack(pady=10)

    def show_info(self, title: str, message: str) -> None:
        """Show an information dialog."""
        self.show_error(title, message)
