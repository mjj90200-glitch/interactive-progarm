# src/cli/interactive_session.py
from src.interfaces.console import IConsole
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry


class InteractiveSession:
    """Encapsulates an interactive Q&A session for a student to answer problems."""

    def __init__(
        self, console: IConsole, book: ExerciseBook, student_name: str,
    ) -> None:
        self._console = console
        self._book = book
        self._student_name = student_name

    def run_session(self) -> PracticeRecord:
        """Run the full interactive Q&A loop and return a pending record."""
        self._console.print()
        self._console.print(
            f"  {self._student_name}，准备好了吗？"
            f"共 {len(self._book)} 道题目，开始答题!"
        )
        self._console.print(f"  题集: {self._book.name}")
        self._console.print()

        record = PracticeRecord(self._student_name, self._book.name)
        for i, formula in enumerate(self._book, start=1):
            answer = self._prompt_one_answer(i, formula)
            record.add_entry(AnswerEntry(
                index=i, formula=formula,
                student_answer=answer,
                correct_answer=0, is_correct=False,
            ))
        return record

    def _prompt_one_answer(self, index: int, formula: Formula) -> int:
        """Repeatedly prompt until a valid integer answer is given."""
        while True:
            raw = self._console.input(f"  第{index:2d}题: {formula}").strip()
            try:
                return int(raw)
            except ValueError:
                self._console.print(f"    [提示] 请输入整数数字哦~")
