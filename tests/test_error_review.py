# tests/test_error_review.py
import pytest
from src.services.error_review import ErrorReviewGenerator
from src.models.practice_record import PracticeRecord, AnswerEntry
from src.models.formula import Formula


def _make_record(student, exercise, wrong_indices):
    """Helper: create a graded record with specific wrong answers."""
    record = PracticeRecord(student, exercise)
    record.status = "graded"
    for i in range(5):
        f = Formula(i + 10, i + 1, "-")
        is_wrong = (i + 1) in wrong_indices
        entry = AnswerEntry(
            index=i + 1, formula=f,
            student_answer=999 if is_wrong else f.get_answer(),
            correct_answer=f.get_answer(),
            is_correct=not is_wrong,
        )
        record.add_entry(entry)
    return record


class TestErrorReviewGenerator:
    def test_generate_from_record(self):
        gen = ErrorReviewGenerator()
        record = _make_record("小明", "测试", [2, 4])
        book = gen.generate_from_record(record)
        assert len(book) == 2

    def test_generate_from_record_all_correct(self):
        gen = ErrorReviewGenerator()
        record = _make_record("小明", "测试", [])
        book = gen.generate_from_record(record)
        assert len(book) == 0

    def test_generate_from_records_deduplication(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "测试1", [2])
        r2 = _make_record("小明", "测试2", [2])
        book = gen.generate_from_records([r1, r2], student_name="小明")
        assert len(book) == 1

    def test_generate_from_records_filter_by_student(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "测试1", [1])
        r2 = _make_record("小红", "测试2", [2, 3])
        book = gen.generate_from_records([r1, r2], student_name="小明")
        assert len(book) == 1

    def test_empty_records_raises(self):
        gen = ErrorReviewGenerator()
        with pytest.raises(ValueError, match="历史记录列表为空"):
            gen.generate_from_records([])

    def test_student_not_found_raises(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "测试1", [1])
        with pytest.raises(ValueError, match="未找到学生"):
            gen.generate_from_records([r1], student_name="小红")

    def test_generate_from_weakest(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "好成绩", [])
        r2 = _make_record("小明", "差成绩", [1, 2, 3])
        book = gen.generate_from_weakest([r1, r2], student_name="小明")
        assert book is not None
        assert len(book) == 3
        assert "差成绩" in book.name
