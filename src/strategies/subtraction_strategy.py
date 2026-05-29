# src/strategies/subtraction_strategy.py
import random
from src.interfaces.problem_generator import IProblemGenerator
from src.models.formula import Formula


class SubtractionStrategy(IProblemGenerator):
    """Subtraction problem strategy - ensures a - b >= 0."""

    def generate(self) -> Formula:
        a = random.randint(0, 100)
        b = random.randint(0, a)
        return Formula(operand_a=a, operand_b=b, operator="-")

    def get_operator_symbol(self) -> str:
        return "-"
