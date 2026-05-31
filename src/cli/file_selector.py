# src/cli/file_selector.py
from typing import Callable, List, Optional, TypeVar

from src.interfaces.console import IConsole
from src.interfaces.storage import IStorage
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord

T = TypeVar("T")


class FileSelector:
    """Encapsulates the file-list → choose-index → validate → load pattern."""

    def __init__(self, console: IConsole, storage: IStorage) -> None:
        self._console = console
        self._storage = storage

    def select_exercise_book(self) -> Optional[ExerciseBook]:
        """Present exercise book files and let user choose one to load."""
        files = self._storage.list_exercise_books()
        return self._select_from_files(
            files=files,
            empty_message="[提示] 没有已保存的练习题集，请先生成",
            item_label="已保存的练习题集",
            load_fn=self._storage.load_exercise_book,
        )

    def select_practice_record(self) -> Optional[PracticeRecord]:
        """Present pending practice records and let user choose one to load."""
        files = self._storage.list_practice_records(status="pending")
        return self._select_from_files(
            files=files,
            empty_message="[提示] 没有待批改的操练记录",
            item_label="待批改的操练记录",
            load_fn=self._storage.load_practice_record,
            item_formatter=lambda i, fname: self._format_record_label(i, fname),
        )

    def _select_from_files(
        self,
        files: List[str],
        empty_message: str,
        item_label: str,
        load_fn: Callable[[str], T],
        item_formatter: Optional[Callable[[int, str], str]] = None,
    ) -> Optional[T]:
        if not files:
            self._console.print(f"  {empty_message}")
            return None

        self._console.print(f"  {item_label}:")
        if item_formatter:
            for i, fname in enumerate(files, start=1):
                self._console.print(f"    [{i}] {item_formatter(i, fname)}")
        else:
            for i, fname in enumerate(files, start=1):
                self._console.print(f"    [{i}] {fname}")

        try:
            idx_str = self._console.input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(files):
                self._console.print("  [警告] 无效编号")
                return None
        except ValueError:
            self._console.print("  [警告] 请输入数字")
            return None

        try:
            return load_fn(files[idx])
        except (FileNotFoundError, ValueError, IOError) as e:
            self._console.print(f"  [错误] 加载失败: {e}")
            return None

    def _format_record_label(self, index: int, fname: str) -> str:
        try:
            r = self._storage.load_practice_record(fname)
            return (
                f"{fname} -- 学生: {r.student_name}, "
                f"题集: {r.exercise_name}, {r.total_count}题"
            )
        except Exception:
            return f"{fname} -- (无法读取)"
