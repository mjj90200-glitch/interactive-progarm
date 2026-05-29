# tests/test_csv_storage.py
import os
import pytest
from src.storage.csv_storage import CsvStorage
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry

TEST_DATA_DIR = "test_data"


@pytest.fixture
def storage():
    s = CsvStorage(data_dir=TEST_DATA_DIR)
    yield s
    import shutil
    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)


class TestExerciseBookStorage:
    def test_save_and_load_roundtrip(self, storage):
        book = ExerciseBook("test", "addition")
        book.add(Formula(10, 20, "+"))
        book.add(Formula(50, 30, "-"))
        book.add(Formula(5, 5, "+"))

        filepath = storage.save_exercise_book(book)
        assert os.path.exists(filepath)

        loaded = storage.load_exercise_book(os.path.basename(filepath))
        assert len(loaded) == 3
        for orig, loaded_f in zip(book, loaded):
            assert str(orig) == str(loaded_f)
            assert orig.get_answer() == loaded_f.get_answer()

    def test_save_empty_book_raises(self, storage):
        book = ExerciseBook("empty", "addition")
        with pytest.raises(ValueError, match="空"):
            storage.save_exercise_book(book)

    def test_load_nonexistent_file_raises(self, storage):
        with pytest.raises(FileNotFoundError):
            storage.load_exercise_book("nonexistent.csv")

    def test_list_exercise_books(self, storage):
        book = ExerciseBook("test1", "addition")
        book.add(Formula(10, 20, "+"))
        storage.save_exercise_book(book)
        files = storage.list_exercise_books()
        assert len(files) >= 1


class TestPracticeRecordStorage:
    def test_save_and_load_pending_record(self, storage):
        record = PracticeRecord("小明", "加法练习")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=0, is_correct=False,
        ))
        record.add_entry(AnswerEntry(
            index=2, formula=Formula(20, 10, "-"),
            student_answer=10, correct_answer=0, is_correct=False,
        ))

        filepath = storage.save_practice_record(record)
        assert os.path.exists(filepath)

        loaded = storage.load_practice_record(os.path.basename(filepath))
        assert loaded.student_name == "小明"
        assert loaded.status == "pending"
        assert len(loaded) == 2
        assert loaded.answers == [15, 10]

    def test_save_and_load_graded_record(self, storage):
        record = PracticeRecord("小红", "减法练习")
        record.status = "graded"
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(20, 10, "-"),
            student_answer=10, correct_answer=10, is_correct=True,
        ))

        filepath = storage.save_practice_record(record)
        loaded = storage.load_practice_record(os.path.basename(filepath))
        assert loaded.status == "graded"
        entry = list(loaded)[0]
        assert entry.is_correct is True
        assert entry.correct_answer == 10

    def test_update_practice_record(self, storage):
        record = PracticeRecord("小明", "test")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=0, is_correct=False,
        ))

        filepath = storage.save_practice_record(record)
        fname = os.path.basename(filepath)

        loaded = storage.load_practice_record(fname)
        entry = list(loaded)[0]
        entry.correct_answer = 15
        entry.is_correct = True
        loaded.status = "graded"

        storage.update_practice_record(loaded, fname)
        reloaded = storage.load_practice_record(fname)
        assert reloaded.status == "graded"
        assert list(reloaded)[0].is_correct is True

    def test_list_practice_records_by_status(self, storage):
        r1 = PracticeRecord("小明", "练习1")
        r1.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=0, is_correct=False,
        ))

        r2 = PracticeRecord("小红", "练习2")
        r2.status = "graded"
        r2.add_entry(AnswerEntry(
            index=1, formula=Formula(20, 10, "-"),
            student_answer=10, correct_answer=10, is_correct=True,
        ))

        storage.save_practice_record(r1)
        storage.save_practice_record(r2)

        pending = storage.list_practice_records(status="pending")
        graded = storage.list_practice_records(status="graded")
        all_records = storage.list_practice_records()

        assert len(pending) >= 1
        assert len(graded) >= 1
        assert len(all_records) >= 2

    def test_save_empty_record_raises(self, storage):
        record = PracticeRecord("小明", "empty")
        with pytest.raises(ValueError, match="空"):
            storage.save_practice_record(record)
