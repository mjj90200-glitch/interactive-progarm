# src/models/exercise_book.py
from collections.abc import Iterator
from datetime import datetime
from typing import List

from src.models.formula import Formula


class ExerciseBook:
    """Collection of Formula problems with metadata and iteration support."""

    def __init__(self, name: str = "", problem_type: str = "mixed") -> None:
        self.name: str = name
        self.problem_type: str = problem_type
        self.created_at: datetime = datetime.now()
        self._formulas: List[Formula] = []

    def add(self, formula: Formula) -> None:
        self._formulas.append(formula)

    def add_batch(self, formulas: List[Formula]) -> None:
        self._formulas.extend(formulas)

    def __iter__(self) -> Iterator[Formula]:
        return iter(self._formulas)

    def __len__(self) -> int:
        return len(self._formulas)

    def __getitem__(self, index: int) -> Formula:
        return self._formulas[index]

    def get_formulas(self) -> List[Formula]:
        return list(self._formulas)

    def is_empty(self) -> bool:
        return len(self._formulas) == 0

    def count_by_operator(self) -> dict:
        counts = {}
        for f in self._formulas:
            counts[f.operator] = counts.get(f.operator, 0) + 1
        return counts
