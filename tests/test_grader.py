# tests/test_grader.py
import pytest
from src.services.grader import Grader
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord


class TestGraderGrade:
    def test_grade_perfect_score(self):
        book = ExerciseBook("test", "addition")
        book.add(Formula(10, 5, "+"))
        book.add(Formula(20, 10, "-"))
        book.add(Formula(30, 20, "+"))

        record = PracticeRecord("小明", "test")
        record.add_entry_from_answer(1, book[0], 15)
        record.add_entry_from_answer(2, book[1], 10)
        record.add_entry_from_answer(3, book[2], 50)

        grader = Grader()
        result = grader.grade_practice(record, book)

        assert result.total == 3
        assert result.correct == 3
        assert result.score_percent == 100.0
        assert record.status == "graded"

    def test_grade_partial_score(self):
        book = ExerciseBook("test", "addition")
        book.add(Formula(10, 5, "+"))
        book.add(Formula(20, 10, "-"))

        record = PracticeRecord("小红", "test")
        record.add_entry_from_answer(1, book[0], 15)   # correct: 10+5=15
        record.add_entry_from_answer(2, book[1], 5)     # wrong: 20-10=10

        grader = Grader()
        result = grader.grade_practice(record, book)

        assert result.correct == 1
        assert result.wrong == 1
        assert result.score_percent == 50.0

    def test_grade_sets_correct_answer(self):
        book = ExerciseBook("test", "addition")
        book.add(Formula(10, 5, "+"))

        record = PracticeRecord("小明", "test")
        record.add_entry_from_answer(1, book[0], 15)

        grader = Grader()
        grader.grade_practice(record, book)

        entry = list(record)[0]
        assert entry.correct_answer == 15
        assert entry.is_correct is True

    def test_grade_empty_book_raises(self):
        book = ExerciseBook("empty", "addition")
        record = PracticeRecord("小明", "empty")
        grader = Grader()
        with pytest.raises(AssertionError, match="Require"):
            grader.grade_practice(record, book)

    def test_grade_mismatched_counts_raises(self):
        book = ExerciseBook("test", "addition")
        book.add(Formula(10, 5, "+"))
        book.add(Formula(20, 10, "-"))

        record = PracticeRecord("小明", "test")
        record.add_entry_from_answer(1, book[0], 15)

        grader = Grader()
        with pytest.raises(AssertionError, match="Require"):
            grader.grade_practice(record, book)


class TestGraderParseAnswers:
    def test_parse_pure_numbers(self):
        text = "15\n10\n50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_with_question_numbers(self):
        text = "1. 15\n2. 10\n3. 50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_mixed_formats(self):
        text = "15\n第2题: 10\n3, 50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_skips_empty_lines(self):
        text = "15\n\n10\n\n50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_count_mismatch_raises(self):
        text = "15\n10\n"
        with pytest.raises(ValueError, match="期望"):
            Grader.parse_answers_text(text, expected_count=5)

    def test_parse_csv_format(self):
        text = "15,10,50"
        answers = Grader.parse_answers_csv(text)
        assert answers == [15, 10, 50]

    def test_parse_empty_text(self):
        answers = Grader.parse_answers_text("")
        assert answers == []
