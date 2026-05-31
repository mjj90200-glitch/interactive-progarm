# tests/test_interactive_session.py
from src.interfaces.console import IConsole
from src.cli.interactive_session import InteractiveSession
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula


class MockConsole(IConsole):
    """Test double that records output and returns canned input."""

    def __init__(self, inputs=None):
        self.inputs = list(inputs) if inputs else []
        self.outputs = []
        self._input_index = 0

    def print(self, text: str = "") -> None:
        self.outputs.append(text)

    def input(self, prompt: str = "") -> str:
        self.outputs.append(prompt)
        if self._input_index < len(self.inputs):
            val = self.inputs[self._input_index]
            self._input_index += 1
            return val
        return ""

    def show_banner(self) -> None:
        self.print("[BANNER]")

    def show_separator(self) -> None:
        self.print("[SEPARATOR]")


class TestInteractiveSession:
    def test_run_session_creates_record(self):
        book = ExerciseBook("测试题集", "addition")
        book.add(Formula(10, 5, "+"))
        book.add(Formula(20, 10, "-"))
        book.add(Formula(30, 20, "+"))

        console = MockConsole(inputs=["15", "10", "50"])
        session = InteractiveSession(console, book, "小明")
        record = session.run_session()

        assert record.student_name == "小明"
        assert record.exercise_name == "测试题集"
        assert len(record) == 3
        assert record.status == "pending"
        assert record.answers == [15, 10, 50]

    def test_session_handles_invalid_input(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 5, "+"))

        console = MockConsole(inputs=["abc", "not a number", "15"])
        session = InteractiveSession(console, book, "小明")
        record = session.run_session()

        assert len(record) == 1
        assert record.answers == [15]
        # Verify error prompts were shown
        error_messages = [
            o for o in console.outputs if "[提示]" in o
        ]
        assert len(error_messages) == 2

    def test_session_with_empty_book(self):
        book = ExerciseBook("空题集", "addition")
        console = MockConsole()
        session = InteractiveSession(console, book, "小明")
        record = session.run_session()

        assert len(record) == 0
        assert record.student_name == "小明"

    def test_session_outputs_banner_text(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 5, "+"))

        console = MockConsole(inputs=["15"])
        session = InteractiveSession(console, book, "小明")
        session.run_session()

        all_text = " ".join(console.outputs)
        assert "准备好了吗" in all_text
        assert "测试" in all_text
