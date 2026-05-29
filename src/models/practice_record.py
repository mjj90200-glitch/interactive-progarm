# src/models/practice_record.py
from dataclasses import dataclass, field
from datetime import datetime
from typing import List

from src.models.formula import Formula


@dataclass
class AnswerEntry:
    """Single answer record within a practice session."""

    index: int
    formula: Formula
    student_answer: int
    correct_answer: int = 0
    is_correct: bool = False

    def to_csv_row(self) -> str:
        return (
            f"{self.index},{self.formula.operand_a},"
            f"{self.formula.operator},{self.formula.operand_b},"
            f"{self.student_answer},"
            f"{self.correct_answer if self.correct_answer else ''},"
            f"{'✓' if self.is_correct else '✗' if self.correct_answer else ''}"
        )

    @classmethod
    def from_csv_row(cls, row: dict) -> "AnswerEntry":
        formula = Formula(
            operand_a=int(row.get("operand_a", "0").strip()),
            operand_b=int(row.get("operand_b", "0").strip()),
            operator=row.get("operator", "+").strip(),
        )
        student_answer = int(row.get("student_answer", "0").strip())
        correct_str = row.get("correct_answer", "").strip()
        correct_answer = int(correct_str) if correct_str else 0
        is_correct = row.get("is_correct", "").strip() == "✓"
        return cls(
            index=int(row.get("index", "0").strip()),
            formula=formula,
            student_answer=student_answer,
            correct_answer=correct_answer,
            is_correct=is_correct,
        )


class PracticeRecord:
    """A practice session record - can be pending or graded."""

    def __init__(self, student_name: str = "", exercise_name: str = "") -> None:
        self.student_name: str = student_name
        self.exercise_name: str = exercise_name
        self.timestamp: datetime = datetime.now()
        self.status: str = "pending"     # "pending" | "graded"
        self._entries: List[AnswerEntry] = []

    def add_entry(self, entry: AnswerEntry) -> None:
        self._entries.append(entry)

    def add_entries(self, entries: List[AnswerEntry]) -> None:
        self._entries.extend(entries)

    def add_entry_from_answer(
        self, index: int, formula: Formula, student_answer: int,
    ) -> None:
        """Convenience method - create an entry from an answer (ungraded)."""
        self.add_entry(AnswerEntry(
            index=index, formula=formula,
            student_answer=student_answer,
            correct_answer=0, is_correct=False,
        ))

    def __iter__(self):
        return iter(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def total_count(self) -> int:
        return len(self._entries)

    @property
    def answers(self) -> List[int]:
        return [e.student_answer for e in self._entries]

    def get_entries(self) -> List[AnswerEntry]:
        return list(self._entries)


@dataclass
class GradedResult:
    """Result of grading a practice session."""

    total: int = 0
    correct: int = 0
    wrong_entries: List[AnswerEntry] = field(default_factory=list)

    @property
    def wrong(self) -> int:
        return self.total - self.correct

    @property
    def score_percent(self) -> float:
        if self.total == 0:
            return 0.0
        return (self.correct / self.total) * 100
