# tests/test_problem_generator.py
import pytest
from src.services.problem_generator import ProblemGenerator


class TestProblemGenerator:
    def test_generate_addition_book(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=10, problem_type="addition")
        assert len(book) == 10
        assert book.problem_type == "addition"
        for f in book:
            assert f.operator == "+"
            assert f.is_valid()

    def test_generate_subtraction_book(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=10, problem_type="subtraction")
        assert len(book) == 10
        for f in book:
            assert f.operator == "-"
            assert f.is_valid()

    def test_generate_mixed_book(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=20, problem_type="mixed")
        assert len(book) == 20
        assert book.problem_type == "mixed"

    def test_unique_generation_no_duplicates(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=50, problem_type="addition")
        problem_strings = [str(f) for f in book]
        assert len(problem_strings) == len(set(problem_strings))

    def test_contract_count_zero_raises(self):
        gen = ProblemGenerator()
        with pytest.raises(AssertionError, match="Require"):
            gen.generate_exercise_book(count=0, problem_type="addition")

    def test_contract_invalid_type_raises(self):
        gen = ProblemGenerator()
        with pytest.raises(AssertionError, match="Require"):
            gen.generate_exercise_book(count=10, problem_type="multiplication")

    def test_get_supported_types(self):
        types = ProblemGenerator.get_supported_types()
        assert "addition" in types
        assert "subtraction" in types
        assert "mixed" in types

    def test_get_type_label(self):
        assert ProblemGenerator.get_type_label("addition") == "加法练习题"
        assert ProblemGenerator.get_type_label("subtraction") == "减法练习题"
        assert ProblemGenerator.get_type_label("mixed") == "加减混合练习题"
        assert ProblemGenerator.get_type_label("unknown") == "unknown"

    def test_generate_without_uniqueness(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(
            count=20, problem_type="addition", ensure_unique=False,
        )
        assert len(book) == 20
