"""Tests for GeneratePage."""

import pytest
import tempfile

from src.gui.gui_controller import GUIController
from src.storage.csv_storage import CsvStorage


@pytest.fixture
def controller():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield GUIController(storage=CsvStorage(data_dir=tmpdir))


class TestGeneratePageLogic:
    """Test GeneratePage business logic (controller calls, no CTk widgets)."""

    def test_generate_valid_addition(self, controller):
        book = controller.on_generate(count=10, problem_type="addition")
        assert len(book) == 10
        for f in book:
            assert f.operator == "+"

    def test_generate_valid_subtraction(self, controller):
        book = controller.on_generate(count=10, problem_type="subtraction")
        assert len(book) == 10
        for f in book:
            assert f.operator == "-"

    def test_generate_valid_mixed(self, controller):
        book = controller.on_generate(count=20, problem_type="mixed")
        assert len(book) == 20
        ops = {f.operator for f in book}
        assert "+" in ops or "-" in ops

    def test_generate_and_save_creates_file(self, controller):
        filepath = controller.on_generate_and_save(
            count=5, problem_type="addition",
        )
        import os
        assert os.path.isfile(filepath)
        assert filepath.endswith(".csv")

    def test_generate_invalid_count_raises(self, controller):
        with pytest.raises(AssertionError):
            controller.on_generate(count=0, problem_type="addition")

    def test_generate_invalid_type_raises(self, controller):
        with pytest.raises(AssertionError):
            controller.on_generate(count=10, problem_type="invalid")

    def test_get_supported_types(self, controller):
        types = controller.get_problem_types()
        assert "addition" in types
        assert "subtraction" in types
        assert "mixed" in types
