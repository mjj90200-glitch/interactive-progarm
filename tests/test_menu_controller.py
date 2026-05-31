# tests/test_menu_controller.py
import os
import pytest
from src.cli.menu_controller import MenuController
from src.models.practice_record import PracticeRecord

TEST_DATA_DIR = "test_menu_data"


@pytest.fixture
def controller():
    c = MenuController(data_dir=TEST_DATA_DIR)
    yield c
    import shutil
    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)


class TestMenuControllerInit:
    def test_controller_initializes_services(self, controller):
        assert controller._generator is not None
        assert controller._grader is not None
        assert controller._storage is not None
        assert controller._analyzer is not None
        assert controller._error_review is not None

    def test_menu_actions_have_7_items(self, controller):
        assert len(controller._MENU_ACTIONS) == 7

    def test_controller_has_file_selector(self, controller):
        assert controller._file_selector is not None

    def test_controller_has_result_presenter(self, controller):
        assert controller._presenter is not None


class TestFeature1Generate:
    def test_generate_addition_book(self, controller):
        book = controller._generator.generate_exercise_book(
            count=50, problem_type="addition",
        )
        assert book is not None
        assert len(book) == 50
        assert book.problem_type == "addition"

    def test_generate_subtraction_book(self, controller):
        book = controller._generator.generate_exercise_book(
            count=30, problem_type="subtraction",
        )
        assert book is not None
        assert len(book) == 30
        assert book.problem_type == "subtraction"

    def test_generate_mixed_book(self, controller):
        book = controller._generator.generate_exercise_book(
            count=20, problem_type="mixed",
        )
        assert book is not None
        assert len(book) == 20
        assert book.problem_type == "mixed"

    def test_generate_all_unique(self, controller):
        book = controller._generator.generate_exercise_book(
            count=50, problem_type="addition",
        )
        formulas = [str(f) for f in book]
        assert len(formulas) == len(set(formulas))


class TestFeature3EditAndSave:
    def test_create_pending_record(self, controller):
        book = controller._generator.generate_exercise_book(
            count=5, problem_type="addition",
        )

        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            record.add_entry_from_answer(i, f, f.get_answer())

        filepath = controller._storage.save_practice_record(record)
        assert os.path.exists(filepath)

        loaded = controller._storage.load_practice_record(
            os.path.basename(filepath)
        )
        assert loaded.status == "pending"
        assert loaded.student_name == "小明"
        assert len(loaded) == 5


class TestFeature4GradeOne:
    def test_grade_pending_record(self, controller):
        book = controller._generator.generate_exercise_book(
            count=5, problem_type="addition",
        )

        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            record.add_entry_from_answer(i, f, f.get_answer())

        filepath = controller._storage.save_practice_record(record)
        fname = os.path.basename(filepath)

        loaded = controller._storage.load_practice_record(fname)
        result = controller._grader.grade_practice(loaded, book)
        assert result.correct == 5
        assert loaded.status == "graded"

        controller._storage.update_practice_record(loaded, fname)
        reloaded = controller._storage.load_practice_record(fname)
        assert reloaded.status == "graded"


class TestFeature5BatchGrade:
    def test_batch_grade_all_pending(self, controller):
        book = controller._generator.generate_exercise_book(
            count=5, problem_type="addition",
        )

        for student in ["小明", "小红", "小刚"]:
            record = PracticeRecord(student, book.name)
            for i, f in enumerate(book, start=1):
                record.add_entry_from_answer(i, f, f.get_answer())
            controller._storage.save_practice_record(record)

        pending = controller._storage.list_practice_records(status="pending")
        assert len(pending) == 3

        for fname in pending:
            record = controller._storage.load_practice_record(fname)
            controller._grader.grade_practice(record, book)
            controller._storage.update_practice_record(record, fname)

        pending_after = controller._storage.list_practice_records(status="pending")
        graded_after = controller._storage.list_practice_records(status="graded")
        assert len(pending_after) == 0
        assert len(graded_after) == 3


class TestFeature6InteractivePractice:
    def test_graded_directly_after_practice(self, controller):
        book = controller._generator.generate_exercise_book(
            count=5, problem_type="addition",
        )

        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            record.add_entry_from_answer(i, f, f.get_answer())

        result = controller._grader.grade_practice(record, book)
        assert result.score_percent == 100.0
        assert record.status == "graded"

    def test_partial_correct_practice(self, controller):
        book = controller._generator.generate_exercise_book(
            count=5, problem_type="addition",
        )

        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            if i <= 3:
                record.add_entry_from_answer(i, f, f.get_answer())
            else:
                record.add_entry_from_answer(i, f, 999)

        result = controller._grader.grade_practice(record, book)
        assert result.correct == 3
        assert result.wrong == 2
        assert result.score_percent == 60.0
