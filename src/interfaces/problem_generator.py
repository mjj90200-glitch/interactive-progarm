# src/interfaces/problem_generator.py
from abc import ABC, abstractmethod
from src.models.formula import Formula


class IProblemGenerator(ABC):
    """Abstract interface for problem generation strategies."""

    @abstractmethod
    def generate(self) -> Formula:
        """Generate a single arithmetic problem."""

    @abstractmethod
    def get_operator_symbol(self) -> str:
        """Return the operator symbol for this strategy."""
