# tests/test_result_presenter.py
from src.cli.result_presenter import ResultPresenter
from src.models.practice_record import GradedResult, AnswerEntry
from src.models.formula import Formula


class MockConsole:
    def __init__(self):
        self.outputs = []

    def print(self, text: str = "") -> None:
        self.outputs.append(text)

    def input(self, prompt: str = "") -> str:
        return ""

    def show_banner(self) -> None:
        pass

    def show_separator(self) -> None:
        pass


class TestResultPresenter:
    def test_show_perfect_grading_result(self):
        console = MockConsole()
        presenter = ResultPresenter(console)

        result = GradedResult(total=5, correct=5)
        presenter.show_grading_result(result, "小明", "加法练习")

        all_text = " ".join(console.outputs)
        assert "批改完成" in all_text
        assert "小明" in all_text
        assert "5/5" in all_text
        assert "100%" in all_text
        assert "正确: 5 题" in all_text
        assert "错误: 0 题" in all_text

    def test_show_partial_grading_result_with_wrong_entries(self):
        console = MockConsole()
        presenter = ResultPresenter(console)

        wrong_f = Formula(20, 10, "-")
        wrong_entry = AnswerEntry(
            index=2, formula=wrong_f,
            student_answer=5, correct_answer=10, is_correct=False,
        )
        result = GradedResult(total=5, correct=4, wrong_entries=[wrong_entry])
        presenter.show_grading_result(result, "小红", "减法练习")

        all_text = " ".join(console.outputs)
        assert "4/5" in all_text
        assert "80%" in all_text
        assert "错题" in all_text
        assert "5" in all_text
        assert "10" in all_text

    def test_show_practice_completed_all_correct(self):
        console = MockConsole()
        presenter = ResultPresenter(console)

        result = GradedResult(total=3, correct=3)
        presenter.show_practice_completed(result, "小明")

        all_text = " ".join(console.outputs)
        assert "练习完成" in all_text
        assert "真棒" in all_text
        assert "全部正确" in all_text

    def test_show_practice_completed_with_errors(self):
        console = MockConsole()
        presenter = ResultPresenter(console)

        wrong_f = Formula(10, 5, "+")
        wrong_entry = AnswerEntry(
            index=1, formula=wrong_f,
            student_answer=20, correct_answer=15, is_correct=False,
        )
        result = GradedResult(total=3, correct=2, wrong_entries=[wrong_entry])
        presenter.show_practice_completed(result, "小明")

        all_text = " ".join(console.outputs)
        assert "需要复习的题目" in all_text
        assert "真棒" not in all_text

    def test_show_batch_progress(self):
        console = MockConsole()
        presenter = ResultPresenter(console)

        result = GradedResult(total=10, correct=8)
        presenter.show_batch_progress(result, "小明", "加法练习")

        all_text = " ".join(console.outputs)
        assert "小明" in all_text
        assert "8/10" in all_text
        assert "80%" in all_text
        assert "########" in all_text

    def test_show_batch_summary(self):
        console = MockConsole()
        presenter = ResultPresenter(console)

        presenter.show_batch_summary(5, ["file1.csv: error1", "file2.csv: error2"])
        all_text = " ".join(console.outputs)
        assert "成功批改 5 条记录" in all_text
        assert "2 条记录批改失败" in all_text
        assert "file1.csv" in all_text

    def test_show_batch_summary_no_errors(self):
        console = MockConsole()
        presenter = ResultPresenter(console)

        presenter.show_batch_summary(3, [])
        all_text = " ".join(console.outputs)
        assert "成功批改 3 条记录" in all_text
        assert "失败" not in all_text
