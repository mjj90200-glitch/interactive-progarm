# src/cli/menu_controller.py
from typing import Callable, Dict, Optional

from src.interfaces.console import IConsole
from src.interfaces.storage import IStorage
from src.cli.console_ui import ConsoleUI
from src.cli.file_selector import FileSelector
from src.cli.interactive_session import InteractiveSession
from src.cli.result_presenter import ResultPresenter
from src.services.problem_generator import ProblemGenerator
from src.services.grader import Grader
from src.services.statistics_analyzer import StatisticsAnalyzer
from src.services.error_review import ErrorReviewGenerator
from src.storage.csv_storage import CsvStorage
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord


class MenuController:
    """Terminal interactive menu controller -- table-driven dispatch, thin orchestration."""

    def __init__(
        self,
        console: Optional[IConsole] = None,
        storage: Optional[IStorage] = None,
        generator: Optional[ProblemGenerator] = None,
        grader: Optional[Grader] = None,
        analyzer: Optional[StatisticsAnalyzer] = None,
        error_review: Optional[ErrorReviewGenerator] = None,
        data_dir: str = "data",
    ) -> None:
        self._console = console or ConsoleUI()
        self._storage = storage or CsvStorage(data_dir=data_dir)
        self._generator = generator or ProblemGenerator()
        self._grader = grader or Grader()
        self._analyzer = analyzer or StatisticsAnalyzer()
        self._error_review = error_review or ErrorReviewGenerator()

        self._file_selector = FileSelector(self._console, self._storage)
        self._presenter = ResultPresenter(self._console)

        self._MENU_ACTIONS: Dict[str, tuple] = {
            "1": ("批量产生练习题", self._do_generate, "生成加法/减法/混合练习题集"),
            "2": ("选择并打印练习题", self._do_select_and_print, "查看已保存的练习题集"),
            "3": ("编辑操练结果并保存", self._do_edit_and_save, "录入学生答案，保存为操练记录"),
            "4": ("选择一次操练并批改", self._do_grade_one, "选择一个待批改记录进行批改"),
            "5": ("批量批改所有操练", self._do_grade_all, "一次性批改所有待批改的操练记录"),
            "6": ("在机器上完成练习", self._do_interactive_practice, "小明在屏幕上逐题作答"),
            "0": ("退出系统", self._do_exit, "退出程序"),
        }

    # ---- Main loop ----

    def run(self) -> None:
        self._console.show_banner()
        while True:
            self._console.show_separator()
            for key in sorted(self._MENU_ACTIONS.keys()):
                label, _, desc = self._MENU_ACTIONS[key]
                self._console.print(f"    [{key}] {label:<16} -- {desc}")
            self._console.show_separator()
            choice = self._console.input("  请选择操作 [0-6]: ").strip()
            self._console.print()
            if choice in self._MENU_ACTIONS:
                _, handler, _ = self._MENU_ACTIONS[choice]
                should_exit = handler()
                if should_exit:
                    break
            else:
                self._console.print(
                    f"  [警告] 无效选项 '{choice}'，请输入 0-6 之间的数字"
                )
            self._console.print()

    # ---- Feature 1: Generate exercise books ----

    def _do_generate(self) -> bool:
        type_menu = {
            "1": ("addition", "加法 (a + b <= 100)"),
            "2": ("subtraction", "减法 (a - b >= 0)"),
            "3": ("mixed", "加减混合"),
        }

        self._console.print("  选择题型:")
        for key, (_, desc) in type_menu.items():
            self._console.print(f"    [{key}] {desc}")

        type_choice = self._console.input("  请选择 [1-3]: ").strip()
        if type_choice not in type_menu:
            self._console.print("  [警告] 无效选择，返回主菜单")
            return False

        problem_type, _ = type_menu[type_choice]
        count = self._prompt_count()

        label = self._generator.get_type_label(problem_type)
        self._console.print(f"  正在生成 {count} 道{label}...")
        try:
            book = self._generator.generate_exercise_book(
                count=count, problem_type=problem_type, ensure_unique=True,
            )
            self._console.print(f"  [成功] 已生成 {len(book)} 道题目")
            counts = book.count_by_operator()
            if "+" in counts:
                self._console.print(f"     加法题: {counts['+']} 道")
            if "-" in counts:
                self._console.print(f"     减法题: {counts['-']} 道")

            filepath = self._storage.save_exercise_book(book)
            self._console.print(f"  [保存] 习题集已保存至: {filepath}")
        except (ValueError, RuntimeError) as e:
            self._console.print(f"  [错误] 生成失败: {e}")

        return False

    # ---- Feature 2: Select and print exercise book ----

    def _do_select_and_print(self) -> bool:
        book = self._file_selector.select_exercise_book()
        if book is None:
            return False

        self._console.print()
        self._console.print(f"  习题集: {book.name}")
        self._console.print(f"  题型:   {book.problem_type}")
        self._console.print(f"  题目数量: {len(book)}")
        self._console.print(f"  创建时间: {book.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        counts = book.count_by_operator()
        if counts:
            self._console.print(f"  题目分布: {counts}")
        self._console.print()
        self._console.print("  " + "-" * 40)
        for i, f in enumerate(book, start=1):
            self._console.print(f"    {i:2d}. {f}(答案: {f.get_answer()})")
        self._console.print("  " + "-" * 40)

        return False

    # ---- Feature 3: Edit practice result and save ----

    def _do_edit_and_save(self) -> bool:
        book = self._file_selector.select_exercise_book()
        if book is None:
            return False

        student = self._console.input("  请输入学生姓名: ").strip()
        if not student:
            self._console.print("  [警告] 学生姓名不能为空")
            return False

        session = InteractiveSession(self._console, book, student)
        record = session.run_session()

        try:
            filepath = self._storage.save_practice_record(record)
            self._console.print()
            self._console.print(f"  [成功] 操练记录已保存至: {filepath}")
            self._console.print(
                f"  学生: {student} | 题集: {book.name} | 状态: 待批改"
            )
        except (IOError, ValueError) as e:
            self._console.print(f"  [错误] 保存失败: {e}")

        return False

    # ---- Feature 4: Grade one practice record ----

    def _do_grade_one(self) -> bool:
        record = self._file_selector.select_practice_record()
        if record is None:
            return False

        book = self._find_book_by_name(record.exercise_name)
        if book is None:
            self._console.print(
                f"  [警告] 找不到对应的习题集 '{record.exercise_name}'，请确认习题集存在"
            )
            return False

        fname = self._find_record_filename(record)
        if fname is None:
            return False

        try:
            result = self._grader.grade_practice(record, book)
            self._storage.update_practice_record(record, fname)
            self._presenter.show_grading_result(
                result, record.student_name, record.exercise_name,
            )
        except (FileNotFoundError, ValueError, IOError) as e:
            self._console.print(f"  [错误] 批改失败: {e}")

        return False

    # ---- Feature 5: Batch grade all ----

    def _do_grade_all(self) -> bool:
        pending = self._storage.list_practice_records(status="pending")
        if not pending:
            self._console.print("  [提示] 没有待批改的操练记录")
            return False

        self._console.print(f"  共找到 {len(pending)} 条待批改记录，开始批量批改...")
        self._console.print()

        books_cache = self._build_books_cache()
        total_graded = 0
        errors: list = []

        for fname in pending:
            try:
                record = self._storage.load_practice_record(fname)
                book = books_cache.get(record.exercise_name)
                if book is None:
                    errors.append(
                        f"{fname}: 找不到对应习题集 '{record.exercise_name}'"
                    )
                    continue

                result = self._grader.grade_practice(record, book)
                self._storage.update_practice_record(record, fname)
                total_graded += 1
                self._presenter.show_batch_progress(
                    result, record.student_name, record.exercise_name,
                )
            except Exception as e:
                errors.append(f"{fname}: {e}")

        self._presenter.show_batch_summary(total_graded, errors)
        return False

    # ---- Feature 6: Interactive practice on machine ----

    def _do_interactive_practice(self) -> bool:
        book = self._file_selector.select_exercise_book()
        if book is None:
            return False

        session = InteractiveSession(self._console, book, "小明")
        record = session.run_session()

        result = self._grader.grade_practice(record, book)
        self._presenter.show_practice_completed(result, "小明")

        try:
            filepath = self._storage.save_practice_record(record)
            self._console.print(f"  [保存] 练习记录已保存至: {filepath}")
        except (IOError, ValueError) as e:
            self._console.print(f"  [警告] 记录保存失败: {e}")

        return False

    # ---- Exit ----

    @staticmethod
    def _do_exit() -> bool:
        print("  再见! 记得每天练习口算哦~")
        print()
        return True

    # ---- Private helpers ----

    def _prompt_count(self) -> int:
        try:
            count_str = self._console.input("  请输入题目数量 (默认50): ").strip()
            return int(count_str) if count_str else 50
        except ValueError:
            self._console.print("  [警告] 无效数量，使用默认 50")
            return 50

    def _find_book_by_name(self, name: str) -> Optional[ExerciseBook]:
        for ef in self._storage.list_exercise_books():
            try:
                b = self._storage.load_exercise_book(ef)
                if b.name == name:
                    return b
            except Exception:
                continue
        return None

    def _find_record_filename(self, record: PracticeRecord) -> Optional[str]:
        pending = self._storage.list_practice_records(status="pending")
        for fname in pending:
            try:
                r = self._storage.load_practice_record(fname)
                if (
                    r.student_name == record.student_name
                    and r.exercise_name == record.exercise_name
                ):
                    return fname
            except Exception:
                continue
        return None

    def _build_books_cache(self) -> dict:
        cache = {}
        for ef in self._storage.list_exercise_books():
            try:
                b = self._storage.load_exercise_book(ef)
                cache[b.name] = b
            except Exception:
                continue
        return cache
