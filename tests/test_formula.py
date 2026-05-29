# tests/test_formula.py
import pytest
from src.models.formula import Formula


class TestFormulaConstruction:
    def test_create_addition_formula(self):
        f = Formula(45, 23, "+")
        assert f.operand_a == 45
        assert f.operand_b == 23
        assert f.operator == "+"
        assert f.get_answer() == 68

    def test_create_subtraction_formula(self):
        f = Formula(67, 15, "-")
        assert f.operand_a == 67
        assert f.operand_b == 15
        assert f.operator == "-"
        assert f.get_answer() == 52

    def test_formula_is_immutable(self):
        f = Formula(10, 5, "+")
        with pytest.raises(Exception):
            f.operand_a = 20

    def test_addition_result_exceeds_100_raises(self):
        with pytest.raises(AssertionError, match="Ensure"):
            Formula(80, 30, "+")

    def test_subtraction_result_negative_raises(self):
        with pytest.raises(AssertionError, match="Ensure"):
            Formula(30, 50, "-")

    def test_operand_out_of_range_raises(self):
        with pytest.raises(AssertionError, match="Require"):
            Formula(150, 10, "+")

    def test_invalid_operator_raises(self):
        with pytest.raises(AssertionError, match="Require"):
            Formula(10, 5, "*")

    def test_str_representation(self):
        f = Formula(45, 23, "+")
        assert str(f) == "45 + 23 = "

    def test_is_valid(self):
        assert Formula(10, 5, "+").is_valid()


class TestFormulaParsing:
    def test_from_string_addition(self):
        f = Formula.from_string("45 + 23")
        assert f.operand_a == 45
        assert f.operand_b == 23
        assert f.operator == "+"

    def test_from_string_subtraction(self):
        f = Formula.from_string("67 - 15")
        assert f.operand_a == 67
        assert f.operand_b == 15
        assert f.operator == "-"

    def test_from_string_with_extra_spaces(self):
        f = Formula.from_string("  45  +  23  ")
        assert f.operand_a == 45
        assert f.operand_b == 23

    def test_from_string_invalid_format(self):
        with pytest.raises(ValueError, match="无法解析算式"):
            Formula.from_string("not a formula")

    def test_from_string_empty(self):
        with pytest.raises(ValueError, match="无法解析算式"):
            Formula.from_string("")

    def test_from_string_multiplication_not_supported(self):
        with pytest.raises(ValueError, match="无法解析算式"):
            Formula.from_string("3 × 4")


class TestFormulaCSV:
    def test_to_csv_row(self):
        f = Formula(45, 23, "+")
        assert f.to_csv_row() == "45,+,23"

    def test_from_csv_row(self):
        f = Formula.from_csv_row("45", "23", "+")
        assert f.operand_a == 45
        assert f.operand_b == 23
        assert f.operator == "+"

    def test_from_csv_row_non_numeric_raises(self):
        with pytest.raises(ValueError, match="非数字操作数"):
            Formula.from_csv_row("abc", "23", "+")
