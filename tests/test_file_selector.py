# tests/test_file_selector.py
import os
import pytest
from src.cli.file_selector import FileSelector
from src.storage.csv_storage import CsvStorage
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry

TEST_DATA_DIR = "test_selector_data"


class MockConsole:
    def __init__(self, inputs=None):
        self.inputs = list(inputs) if inputs else []
        self.outputs = []
        self._input_index = 0

    def print(self, text: str = "") -> None:
        self.outputs.append(text)

    def input(self, prompt: str = "") -> str:
        self.outputs.append(prompt)
        if self._input_index < len(self.inputs):
            val = self.inputs[self._input_index]
            self._input_index += 1
            return val
        return ""

    def show_banner(self) -> None:
        pass

    def show_separator(self) -> None:
        pass


@pytest.fixture
def storage():
    s = CsvStorage(data_dir=TEST_DATA_DIR)
    yield s
    import shutil
    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)


class TestFileSelectorExerciseBook:
    def test_select_exercise_book_returns_book(self, storage):
        book = ExerciseBook("测试题集", "addition")
        book.add(Formula(10, 5, "+"))
        storage.save_exercise_book(book)

        console = MockConsole(inputs=["1"])
        selector = FileSelector(console, storage)
        selected = selector.select_exercise_book()

        assert selected is not None
        assert "addition" in selected.name
        assert len(selected) == 1

    def test_select_exercise_book_empty_list(self, storage):
        console = MockConsole()
        selector = FileSelector(console, storage)
        selected = selector.select_exercise_book()

        assert selected is None
        all_text = " ".join(console.outputs)
        assert "没有已保存的练习题集" in all_text

    def test_select_exercise_book_invalid_index(self, storage):
        book = ExerciseBook("测试题集", "addition")
        book.add(Formula(10, 5, "+"))
        storage.save_exercise_book(book)

        console = MockConsole(inputs=["99"])
        selector = FileSelector(console, storage)
        selected = selector.select_exercise_book()

        assert selected is None
        all_text = " ".join(console.outputs)
        assert "无效编号" in all_text

    def test_select_exercise_book_non_numeric_input(self, storage):
        book = ExerciseBook("测试题集", "addition")
        book.add(Formula(10, 5, "+"))
        storage.save_exercise_book(book)

        console = MockConsole(inputs=["abc"])
        selector = FileSelector(console, storage)
        selected = selector.select_exercise_book()

        assert selected is None
        all_text = " ".join(console.outputs)
        assert "请输入数字" in all_text


class TestFileSelectorPracticeRecord:
    def test_select_practice_record_returns_record(self, storage):
        book = ExerciseBook("测试题集", "addition")
        book.add(Formula(10, 5, "+"))
        storage.save_exercise_book(book)

        record = PracticeRecord("小明", "测试题集")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=0, is_correct=False,
        ))
        storage.save_practice_record(record)

        console = MockConsole(inputs=["1"])
        selector = FileSelector(console, storage)
        selected = selector.select_practice_record()

        assert selected is not None
        assert selected.student_name == "小明"
        assert len(selected) == 1

    def test_select_practice_record_empty_list(self, storage):
        console = MockConsole()
        selector = FileSelector(console, storage)
        selected = selector.select_practice_record()

        assert selected is None
        all_text = " ".join(console.outputs)
        assert "没有待批改的操练记录" in all_text
