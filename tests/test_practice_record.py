# tests/test_practice_record.py
from src.models.practice_record import PracticeRecord, AnswerEntry, GradedResult
from src.models.formula import Formula


class TestAnswerEntry:
    def test_create_entry_pending(self):
        f = Formula(10, 5, "+")
        entry = AnswerEntry(
            index=1, formula=f, student_answer=15,
            correct_answer=0, is_correct=False,
        )
        assert entry.index == 1
        assert entry.student_answer == 15
        assert entry.correct_answer == 0
        assert entry.is_correct is False

    def test_create_entry_graded(self):
        f = Formula(10, 5, "+")
        entry = AnswerEntry(
            index=1, formula=f, student_answer=15,
            correct_answer=15, is_correct=True,
        )
        assert entry.is_correct is True
        assert entry.correct_answer == 15

    def test_to_csv_row_pending(self):
        f = Formula(10, 5, "+")
        entry = AnswerEntry(index=1, formula=f, student_answer=15,
                            correct_answer=0, is_correct=False)
        row = entry.to_csv_row()
        assert "10" in row and "5" in row and "15" in row

    def test_from_csv_row(self):
        row = {
            "index": "1", "operand_a": "10", "operator": "+",
            "operand_b": "5", "student_answer": "15",
            "correct_answer": "15", "is_correct": "✓",
        }
        entry = AnswerEntry.from_csv_row(row)
        assert entry.index == 1
        assert entry.student_answer == 15
        assert entry.correct_answer == 15
        assert entry.is_correct is True


class TestPracticeRecord:
    def test_create_record(self):
        record = PracticeRecord("小明", "加法练习题")
        assert record.student_name == "小明"
        assert record.exercise_name == "加法练习题"
        assert record.status == "pending"
        assert len(record) == 0

    def test_add_entry(self):
        record = PracticeRecord("小明", "加法练习")
        f = Formula(10, 5, "+")
        record.add_entry(AnswerEntry(1, f, 15, 0, False))
        assert len(record) == 1
        assert record.total_count == 1

    def test_mark_graded(self):
        record = PracticeRecord("小明", "加法练习")
        f1 = Formula(10, 5, "+")
        f2 = Formula(20, 10, "-")
        record.add_entry(AnswerEntry(1, f1, 15, 15, True))
        record.add_entry(AnswerEntry(2, f2, 5, 10, False))
        record.status = "graded"
        assert record.status == "graded"

    def test_iteration(self):
        record = PracticeRecord("小明", "加法练习")
        f = Formula(10, 5, "+")
        e = AnswerEntry(1, f, 15, 0, False)
        record.add_entry(e)
        entries = list(record)
        assert len(entries) == 1
        assert entries[0] is e

    def test_answers_property(self):
        record = PracticeRecord("小明", "加法练习")
        record.add_entry(AnswerEntry(1, Formula(10, 5, "+"), 15, 0, False))
        record.add_entry(AnswerEntry(2, Formula(20, 10, "-"), 10, 0, False))
        assert record.answers == [15, 10]

    def test_timestamp_is_set(self):
        record = PracticeRecord("小明", "加法练习")
        assert record.timestamp is not None


class TestGradedResult:
    def test_all_correct(self):
        result = GradedResult(total=10, correct=10)
        assert result.wrong == 0
        assert result.score_percent == 100.0

    def test_half_correct(self):
        result = GradedResult(total=10, correct=5)
        assert result.wrong == 5
        assert result.score_percent == 50.0

    def test_zero_total(self):
        result = GradedResult(total=0, correct=0)
        assert result.score_percent == 0.0
