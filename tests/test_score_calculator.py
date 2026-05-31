# tests/test_score_calculator.py
from src.services.score_calculator import calculate_score
from src.models.practice_record import PracticeRecord, AnswerEntry
from src.models.formula import Formula


class TestScoreCalculator:
    def test_perfect_score(self):
        record = PracticeRecord("小明", "test")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=15, is_correct=True,
        ))
        record.add_entry(AnswerEntry(
            index=2, formula=Formula(20, 10, "-"),
            student_answer=10, correct_answer=10, is_correct=True,
        ))
        assert calculate_score(record) == 100.0

    def test_zero_score(self):
        record = PracticeRecord("小明", "test")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=999, correct_answer=15, is_correct=False,
        ))
        assert calculate_score(record) == 0.0

    def test_partial_score(self):
        record = PracticeRecord("小明", "test")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=15, is_correct=True,
        ))
        record.add_entry(AnswerEntry(
            index=2, formula=Formula(20, 10, "-"),
            student_answer=999, correct_answer=10, is_correct=False,
        ))
        record.add_entry(AnswerEntry(
            index=3, formula=Formula(30, 20, "+"),
            student_answer=50, correct_answer=50, is_correct=True,
        ))
        assert calculate_score(record) == pytest.approx(66.6666, 0.01)

    def test_empty_record(self):
        record = PracticeRecord("小明", "empty")
        assert calculate_score(record) == 0.0


import pytest
