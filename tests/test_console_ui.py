# tests/test_console_ui.py
from src.interfaces.console import IConsole
from src.cli.console_ui import ConsoleUI


class TestConsoleUIImplementsInterface:
    def test_is_iconsole_subclass(self):
        assert issubclass(ConsoleUI, IConsole)

    def test_has_print_method(self):
        ui = ConsoleUI()
        assert callable(ui.print)

    def test_has_input_method(self):
        ui = ConsoleUI()
        assert callable(ui.input)

    def test_has_show_banner_method(self):
        ui = ConsoleUI()
        assert callable(ui.show_banner)

    def test_has_show_separator_method(self):
        ui = ConsoleUI()
        assert callable(ui.show_separator)
