# tests/test_strategies.py
from src.interfaces.problem_generator import IProblemGenerator
from src.strategies.addition_strategy import AdditionStrategy
from src.strategies.subtraction_strategy import SubtractionStrategy


class TestAdditionStrategy:
    def test_generates_valid_formula(self):
        s = AdditionStrategy()
        f = s.generate()
        assert f.operator == "+"
        assert f.get_answer() <= 100
        assert f.get_answer() >= 0

    def test_get_operator_symbol(self):
        s = AdditionStrategy()
        assert s.get_operator_symbol() == "+"

    def test_generate_always_within_range(self):
        s = AdditionStrategy()
        for _ in range(100):
            f = s.generate()
            assert 0 <= f.operand_a <= 100
            assert 0 <= f.operand_b <= 100
            assert f.operand_a + f.operand_b <= 100


class TestSubtractionStrategy:
    def test_generates_valid_formula(self):
        s = SubtractionStrategy()
        f = s.generate()
        assert f.operator == "-"
        assert f.get_answer() >= 0

    def test_get_operator_symbol(self):
        s = SubtractionStrategy()
        assert s.get_operator_symbol() == "-"

    def test_generate_always_non_negative(self):
        s = SubtractionStrategy()
        for _ in range(100):
            f = s.generate()
            assert f.operand_a >= f.operand_b
            assert f.get_answer() >= 0


class TestLSP:
    """Liskov Substitution Principle - subclasses must be substitutable for base."""

    def test_addition_lsp(self):
        strategy: IProblemGenerator = AdditionStrategy()
        f = strategy.generate()
        assert strategy.get_operator_symbol() == "+"
        assert f.get_answer() >= 0

    def test_subtraction_lsp(self):
        strategy: IProblemGenerator = SubtractionStrategy()
        f = strategy.generate()
        assert strategy.get_operator_symbol() == "-"
        assert f.get_answer() >= 0

    def test_both_strategies_return_valid_formulas(self):
        for strategy in [AdditionStrategy(), SubtractionStrategy()]:
            for _ in range(20):
                f = strategy.generate()
                assert f.is_valid()
