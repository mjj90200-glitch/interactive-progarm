# tests/test_exercise_book.py
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula


class TestExerciseBook:
    def test_create_empty_book(self):
        book = ExerciseBook("测试题集", "addition")
        assert book.name == "测试题集"
        assert book.problem_type == "addition"
        assert len(book) == 0
        assert book.is_empty()

    def test_add_formula(self):
        book = ExerciseBook("测试", "addition")
        f = Formula(10, 20, "+")
        book.add(f)
        assert len(book) == 1
        assert not book.is_empty()

    def test_add_batch(self):
        book = ExerciseBook("测试", "mixed")
        formulas = [Formula(i, i + 1, "+") for i in range(5)]
        book.add_batch(formulas)
        assert len(book) == 5

    def test_iteration(self):
        book = ExerciseBook("测试", "addition")
        f1 = Formula(10, 20, "+")
        f2 = Formula(30, 40, "+")
        book.add(f1)
        book.add(f2)
        items = list(book)
        assert len(items) == 2
        assert items[0] is f1
        assert items[1] is f2

    def test_indexing(self):
        book = ExerciseBook("测试", "addition")
        f1 = Formula(10, 20, "+")
        f2 = Formula(30, 40, "+")
        book.add(f1)
        book.add(f2)
        assert book[0] is f1
        assert book[1] is f2

    def test_get_formulas_returns_copy(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 20, "+"))
        formulas = book.get_formulas()
        formulas.append(Formula(5, 5, "+"))
        assert len(book) == 1

    def test_count_by_operator(self):
        book = ExerciseBook("测试", "mixed")
        book.add(Formula(10, 20, "+"))
        book.add(Formula(30, 15, "-"))
        book.add(Formula(5, 5, "+"))
        counts = book.count_by_operator()
        assert counts["+"] == 2
        assert counts["-"] == 1

    def test_created_at_is_set(self):
        book = ExerciseBook("测试", "addition")
        assert book.created_at is not None
