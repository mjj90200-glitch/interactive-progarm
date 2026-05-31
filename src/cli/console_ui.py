# src/cli/console_ui.py
from src.interfaces.console import IConsole

_SEPARATOR = "-" * 56
_BANNER_LINE = "=" * 56


class ConsoleUI(IConsole):
    """Terminal-based console I/O implementation."""

    def print(self, text: str = "") -> None:
        print(text)

    def input(self, prompt: str = "") -> str:
        return input(prompt)

    def show_banner(self) -> None:
        self.print()
        self.print(_BANNER_LINE)
        self.print("        口算练习软件 - 交互式算术题生成与答题工具")
        self.print("    生成 -> 选择 -> 录入 -> 批改 -> 统计 -> 重练")
        self.print(_BANNER_LINE)

    def show_separator(self) -> None:
        self.print()
        self.print(_SEPARATOR)
