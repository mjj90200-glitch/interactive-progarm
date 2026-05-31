# src/cli/result_presenter.py
from typing import List

from src.interfaces.console import IConsole
from src.models.practice_record import GradedResult


class ResultPresenter:
    """Formats and displays grading results via the console."""

    def __init__(self, console: IConsole) -> None:
        self._console = console

    def show_grading_result(
        self, result: GradedResult, student_name: str, exercise_name: str,
    ) -> None:
        self._console.print()
        self._console.print("=" * 40)
        self._console.print(
            f"  [批改完成] {student_name} - {exercise_name}"
        )
        self._console.print(
            f"  总分: {result.correct}/{result.total} ({result.score_percent:.0f}%)"
        )
        self._console.print(
            f"  正确: {result.correct} 题 | 错误: {result.wrong} 题"
        )
        if result.wrong_entries:
            self._console.print("  --- 错题 ---")
            for e in result.wrong_entries:
                self._console.print(
                    f"    第{e.index:2d}题: {e.formula}"
                    f"你的答案={e.student_answer}, 正确答案={e.correct_answer}"
                )
        self._console.print("=" * 40)

    def show_practice_completed(
        self, result: GradedResult, student_name: str,
    ) -> None:
        self._console.print()
        self._console.print("=" * 40)
        self._console.print(f"  [练习完成] {student_name}")
        self._console.print(
            f"  总分: {result.correct}/{result.total} ({result.score_percent:.0f}%)"
        )
        self._console.print(
            f"  正确: {result.correct} 题 | 错误: {result.wrong} 题"
        )
        if result.wrong_entries:
            self._console.print("  --- 需要复习的题目 ---")
            for e in result.wrong_entries:
                self._console.print(
                    f"    第{e.index:2d}题: {e.formula}"
                    f"你的答案={e.student_answer}, 正确答案={e.correct_answer}"
                )
        else:
            self._console.print(
                "  [真棒] 全部正确! 满分! 继续保持!"
            )
        self._console.print("=" * 40)

    def show_batch_progress(
        self, result: GradedResult, student_name: str, exercise_name: str,
    ) -> None:
        pct = result.score_percent
        bar = "#" * int(pct / 10) + "-" * (10 - int(pct / 10))
        self._console.print(
            f"  [{bar}] {student_name:<6} "
            f"{result.correct}/{result.total} ({pct:.0f}%) -- {exercise_name}"
        )

    def show_batch_summary(
        self, graded_count: int, errors: List[str],
    ) -> None:
        self._console.print()
        self._console.print(f"  [完成] 成功批改 {graded_count} 条记录")
        if errors:
            self._console.print(f"  [警告] {len(errors)} 条记录批改失败:")
            for err in errors:
                self._console.print(f"    - {err}")
