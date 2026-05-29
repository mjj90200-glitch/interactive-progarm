# src/services/problem_generator.py
import random
from typing import Callable, Dict, List

from src.interfaces.problem_generator import IProblemGenerator
from src.strategies.addition_strategy import AdditionStrategy
from src.strategies.subtraction_strategy import SubtractionStrategy
from src.models.exercise_book import ExerciseBook

# Table-driven dispatch: type name -> strategy factory
_STRATEGY_FACTORY: Dict[str, Callable[[], IProblemGenerator]] = {
    "addition":    AdditionStrategy,
    "subtraction": SubtractionStrategy,
}

# Type labels for display
_TYPE_LABELS: Dict[str, str] = {
    "addition":    "加法练习题",
    "subtraction": "减法练习题",
    "mixed":       "加减混合练习题",
}

_VALID_TYPES = frozenset(["addition", "subtraction", "mixed"])


class ProblemGenerator:
    """Problem generation service - orchestrates strategies to produce exercise books."""

    MAX_GENERATION_ATTEMPTS = 5000

    def generate_exercise_book(
        self, count: int, problem_type: str, ensure_unique: bool = True,
    ) -> ExerciseBook:
        # Preconditions (Design by Contract)
        assert count > 0, f"Require: count={count} must be > 0"
        assert problem_type in _VALID_TYPES, \
            f"Require: problem_type='{problem_type}' not in {_VALID_TYPES}"

        book = ExerciseBook(
            name=_TYPE_LABELS.get(problem_type, "习题集"),
            problem_type=problem_type,
        )

        if problem_type == "mixed":
            self._generate_mixed(book, count, ensure_unique)
        else:
            strategy = _STRATEGY_FACTORY[problem_type]()
            self._generate_with_strategy(book, count, strategy, ensure_unique)

        # Postconditions
        assert len(book) == count, \
            f"Ensure: expected {count} problems, got {len(book)}"
        for f in book:
            assert f.is_valid(), f"Ensure: invalid formula {f}"

        return book

    def _generate_with_strategy(
        self, book: ExerciseBook, count: int,
        strategy: IProblemGenerator, ensure_unique: bool,
    ) -> None:
        if ensure_unique:
            seen = set()
            attempts = 0
            while len(seen) < count:
                if attempts >= self.MAX_GENERATION_ATTEMPTS:
                    raise RuntimeError(
                        f"Cannot generate {count} unique problems "
                        f"within {self.MAX_GENERATION_ATTEMPTS} attempts"
                    )
                f = strategy.generate()
                key = str(f)
                if key not in seen:
                    seen.add(key)
                    book.add(f)
                attempts += 1
        else:
            for _ in range(count):
                book.add(strategy.generate())

    def _generate_mixed(
        self, book: ExerciseBook, count: int, ensure_unique: bool,
    ) -> None:
        strategies: List[IProblemGenerator] = [
            AdditionStrategy(), SubtractionStrategy(),
        ]
        if ensure_unique:
            seen = set()
            attempts = 0
            while len(seen) < count:
                if attempts >= self.MAX_GENERATION_ATTEMPTS:
                    raise RuntimeError(
                        f"Cannot generate {count} unique mixed problems "
                        f"within {self.MAX_GENERATION_ATTEMPTS} attempts"
                    )
                s = random.choice(strategies)
                f = s.generate()
                key = str(f)
                if key not in seen:
                    seen.add(key)
                    book.add(f)
                attempts += 1
        else:
            for _ in range(count):
                s = random.choice(strategies)
                book.add(s.generate())

    @staticmethod
    def get_supported_types() -> List[str]:
        return list(_VALID_TYPES)

    @staticmethod
    def get_type_label(problem_type: str) -> str:
        return _TYPE_LABELS.get(problem_type, problem_type)
