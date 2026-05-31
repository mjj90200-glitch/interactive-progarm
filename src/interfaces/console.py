# src/interfaces/console.py
from abc import ABC, abstractmethod


class IConsole(ABC):
    """Abstract interface for console/user-interface I/O."""

    @abstractmethod
    def print(self, text: str = "") -> None:
        """Output text to the user."""

    @abstractmethod
    def input(self, prompt: str = "") -> str:
        """Read a line of text from the user."""

    @abstractmethod
    def show_banner(self) -> None:
        """Display application banner."""

    @abstractmethod
    def show_separator(self) -> None:
        """Display a visual separator line."""
