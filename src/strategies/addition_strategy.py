# src/strategies/addition_strategy.py
import random
from src.interfaces.problem_generator import IProblemGenerator
from src.models.formula import Formula


class AdditionStrategy(IProblemGenerator):
    """Addition problem strategy - ensures a + b <= 100."""

    def generate(self) -> Formula:
        a = random.randint(0, 100)
        b = random.randint(0, 100 - a)
        return Formula(operand_a=a, operand_b=b, operator="+")

    def get_operator_symbol(self) -> str:
        return "+"
