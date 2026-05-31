"""Tests for GUIController orchestration logic."""

import pytest
import tempfile
import os

from src.gui.gui_controller import GUIController
from src.models.formula import Formula
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, AnswerEntry
from src.storage.csv_storage import CsvStorage


@pytest.fixture
def temp_storage():
    """CsvStorage with temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield CsvStorage(data_dir=tmpdir)


@pytest.fixture
def sample_book():
    book = ExerciseBook(name="测试加法", problem_type="addition")
    for _ in range(5):
        book.add(Formula(1, 2, "+"))
    return book


class TestGUIController:
    """Test GUIController business logic orchestration."""

    def test_generate_exercise_book(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        book = controller.on_generate(count=10, problem_type="addition")
        assert len(book) == 10
        assert book.problem_type == "addition"

    def test_generate_and_save(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        filepath = controller.on_generate_and_save(
            count=5, problem_type="addition",
        )
        assert os.path.isfile(filepath)
        assert filepath.endswith(".csv")

    def test_list_exercise_books_empty(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        files = controller.list_exercise_books()
        assert files == []

    def test_list_exercise_books_after_save(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        controller.on_generate_and_save(count=5, problem_type="addition")
        files = controller.list_exercise_books()
        assert len(files) == 1

    def test_grade_practice(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)

        record = PracticeRecord("小明", sample_book.name)
        for i, formula in enumerate(sample_book, start=1):
            record.add_entry(AnswerEntry(
                index=i, formula=formula,
                student_answer=formula.get_answer(),
            ))

        result = controller.on_grade(record, sample_book)
        assert result.total == 5
        assert result.correct == 5
        assert result.score_percent == 100.0

    def test_grade_practice_with_wrong_answers(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)

        record = PracticeRecord("小红", sample_book.name)
        for i, formula in enumerate(sample_book, start=1):
            record.add_entry(AnswerEntry(
                index=i, formula=formula,
                student_answer=999,  # all wrong
            ))

        result = controller.on_grade(record, sample_book)
        assert result.correct == 0
        assert result.wrong == 5
        assert len(result.wrong_entries) == 5

    def test_get_supported_types(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        types = controller.get_problem_types()
        assert "addition" in types
        assert "subtraction" in types
        assert "mixed" in types

    def test_get_type_labels(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        labels = controller.get_type_labels()
        assert labels["addition"] == "加法练习题"
        assert labels["subtraction"] == "减法练习题"
        assert labels["mixed"] == "加减混合练习题"

    def test_create_exercise_session(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)
        session = controller.create_exercise_session(sample_book, "小明")
        assert session is not None
        assert session.student_name == "小明"
        assert session.total_count == 5

    def test_save_practice_record(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)
        record = PracticeRecord("小明", sample_book.name)
        for i, f in enumerate(sample_book, start=1):
            record.add_entry(AnswerEntry(index=i, formula=f, student_answer=3))

        filepath = controller.save_record(record)
        assert os.path.isfile(filepath)
