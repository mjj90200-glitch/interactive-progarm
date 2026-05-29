# src/cli/menu_controller.py
from typing import Callable, Dict

from src.services.problem_generator import ProblemGenerator
from src.services.grader import Grader
from src.services.statistics_analyzer import StatisticsAnalyzer
from src.services.error_review import ErrorReviewGenerator
from src.storage.csv_storage import CsvStorage
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, AnswerEntry


class MenuController:
    """Terminal interactive menu controller - table-driven dispatch for 6 features."""

    def __init__(self, data_dir: str = "data") -> None:
        self._generator = ProblemGenerator()
        self._grader = Grader()
        self._storage = CsvStorage(data_dir=data_dir)
        self._analyzer = StatisticsAnalyzer()
        self._error_review = ErrorReviewGenerator()

        self._current_book: ExerciseBook | None = None
        self._current_record: PracticeRecord | None = None

        # Table-driven menu: key -> (label, handler, description)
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
        self._print_banner()
        while True:
            self._print_menu()
            choice = input("  请选择操作 [0-6]: ").strip()
            print()
            if choice in self._MENU_ACTIONS:
                _, handler, _ = self._MENU_ACTIONS[choice]
                should_exit = handler()
                if should_exit:
                    break
            else:
                print(f"  [警告] 无效选项 '{choice}'，请输入 0-6 之间的数字")
            print()

    def _print_banner(self) -> None:
        print()
        print("=" * 56)
        print("        口算练习软件 - 交互式算术题生成与答题工具")
        print("    生成 -> 选择 -> 录入 -> 批改 -> 统计 -> 重练")
        print("=" * 56)

    def _print_menu(self) -> None:
        print()
        print("-" * 56)
        for key in sorted(self._MENU_ACTIONS.keys()):
            label, _, desc = self._MENU_ACTIONS[key]
            print(f"    [{key}] {label:<16} -- {desc}")
        print("-" * 56)

    # ---- Helper methods for testing ----

    def _do_generate_addition(self, count: int) -> None:
        self._current_book = self._generator.generate_exercise_book(
            count=count, problem_type="addition",
        )

    def _do_generate_subtraction(self, count: int) -> None:
        self._current_book = self._generator.generate_exercise_book(
            count=count, problem_type="subtraction",
        )

    def _do_generate_mixed(self, count: int) -> None:
        self._current_book = self._generator.generate_exercise_book(
            count=count, problem_type="mixed",
        )

    # ---- Feature 1: Generate exercise books ----

    def _do_generate(self) -> bool:
        type_menu = {
            "1": ("addition", "加法 (a + b <= 100)"),
            "2": ("subtraction", "减法 (a - b >= 0)"),
            "3": ("mixed", "加减混合"),
        }

        print("  选择题型:")
        for key, (_, desc) in type_menu.items():
            print(f"    [{key}] {desc}")

        type_choice = input("  请选择 [1-3]: ").strip()
        if type_choice not in type_menu:
            print("  [警告] 无效选择，返回主菜单")
            return False

        problem_type, _ = type_menu[type_choice]

        try:
            count_str = input("  请输入题目数量 (默认50): ").strip()
            count = int(count_str) if count_str else 50
        except ValueError:
            print("  [警告] 无效数量，使用默认 50")
            count = 50

        label = self._generator.get_type_label(problem_type)
        print(f"  正在生成 {count} 道{label}...")
        try:
            self._current_book = self._generator.generate_exercise_book(
                count=count, problem_type=problem_type, ensure_unique=True,
            )
            print(f"  [成功] 已生成 {len(self._current_book)} 道题目")
            counts = self._current_book.count_by_operator()
            if "+" in counts:
                print(f"     加法题: {counts['+']} 道")
            if "-" in counts:
                print(f"     减法题: {counts['-']} 道")

            filepath = self._storage.save_exercise_book(self._current_book)
            print(f"  [保存] 习题集已保存至: {filepath}")
        except (ValueError, RuntimeError) as e:
            print(f"  [错误] 生成失败: {e}")

        return False

    # ---- Feature 2: Select and print exercise book ----

    def _do_select_and_print(self) -> bool:
        files = self._storage.list_exercise_books()
        if not files:
            print("  [提示] 没有已保存的练习题集，请先生成")
            return False

        print("  已保存的练习题集:")
        for i, fname in enumerate(files, start=1):
            print(f"    [{i}] {fname}")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(files):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        try:
            self._current_book = self._storage.load_exercise_book(files[idx])
            book = self._current_book
            print()
            print(f"  习题集: {book.name}")
            print(f"  题型:   {book.problem_type}")
            print(f"  题目数量: {len(book)}")
            print(f"  创建时间: {book.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
            counts = book.count_by_operator()
            if counts:
                print(f"  题目分布: {counts}")
            print()
            print("  " + "-" * 40)
            for i, f in enumerate(book, start=1):
                print(f"    {i:2d}. {f}(答案: {f.get_answer()})")
            print("  " + "-" * 40)
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 加载失败: {e}")

        return False

    # ---- Feature 3: Edit practice result and save ----

    def _do_edit_and_save(self) -> bool:
        files = self._storage.list_exercise_books()
        if not files:
            print("  [提示] 没有已保存的练习题集，请先生成")
            return False

        print("  选择题集以录入答案:")
        for i, fname in enumerate(files, start=1):
            print(f"    [{i}] {fname}")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(files):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        try:
            book = self._storage.load_exercise_book(files[idx])
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 加载失败: {e}")
            return False

        student = input("  请输入学生姓名: ").strip()
        if not student:
            print("  [警告] 学生姓名不能为空")
            return False

        print()
        print(f"  习题集: {book.name}，共 {len(book)} 道题目")
        print("  请逐题输入学生的答案:")
        print()

        record = PracticeRecord(student, book.name)
        for i, formula in enumerate(book, start=1):
            while True:
                raw = input(f"  第{i:2d}题: {formula}").strip()
                try:
                    answer = int(raw)
                    record.add_entry(AnswerEntry(
                        index=i, formula=formula,
                        student_answer=answer,
                        correct_answer=0, is_correct=False,
                    ))
                    break
                except ValueError:
                    print(f"    [警告] 请输入整数，你输入的是 '{raw}'")

        try:
            filepath = self._storage.save_practice_record(record)
            self._current_record = record
            print()
            print(f"  [成功] 操练记录已保存至: {filepath}")
            print(f"  学生: {student} | 题集: {book.name} | 状态: 待批改")
        except (IOError, ValueError) as e:
            print(f"  [错误] 保存失败: {e}")

        return False

    # ---- Feature 4: Grade one practice record ----

    def _do_grade_one(self) -> bool:
        pending = self._storage.list_practice_records(status="pending")
        if not pending:
            print("  [提示] 没有待批改的操练记录")
            return False

        print("  待批改的操练记录:")
        for i, fname in enumerate(pending, start=1):
            try:
                r = self._storage.load_practice_record(fname)
                print(f"    [{i}] {fname} -- 学生: {r.student_name}, "
                      f"题集: {r.exercise_name}, {r.total_count}题")
            except Exception:
                print(f"    [{i}] {fname} -- (无法读取)")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(pending):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        fname = pending[idx]
        try:
            record = self._storage.load_practice_record(fname)

            exercise_files = self._storage.list_exercise_books()
            book = None
            for ef in exercise_files:
                try:
                    b = self._storage.load_exercise_book(ef)
                    if b.name == record.exercise_name:
                        book = b
                        break
                except Exception:
                    continue

            if book is None:
                print(f"  [警告] 找不到对应的习题集 '{record.exercise_name}'，请确认习题集存在")
                return False

            result = self._grader.grade_practice(record, book)
            self._storage.update_practice_record(record, fname)
            self._current_record = record

            print()
            print("=" * 40)
            print(f"  [批改完成] {record.student_name} - {record.exercise_name}")
            print(f"  总分: {result.correct}/{result.total} ({result.score_percent:.0f}%)")
            print(f"  正确: {result.correct} 题 | 错误: {result.wrong} 题")
            if result.wrong_entries:
                print("  --- 错题 ---")
                for e in result.wrong_entries:
                    print(f"    第{e.index:2d}题: {e.formula}"
                          f"你的答案={e.student_answer}, 正确答案={e.correct_answer}")
            print("=" * 40)
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 批改失败: {e}")

        return False

    # ---- Feature 5: Batch grade all ----

    def _do_grade_all(self) -> bool:
        pending = self._storage.list_practice_records(status="pending")
        if not pending:
            print("  [提示] 没有待批改的操练记录")
            return False

        print(f"  共找到 {len(pending)} 条待批改记录，开始批量批改...")
        print()

        exercise_files = self._storage.list_exercise_books()
        books_cache = {}
        for ef in exercise_files:
            try:
                b = self._storage.load_exercise_book(ef)
                books_cache[b.name] = b
            except Exception:
                continue

        total_graded = 0
        errors = []

        for fname in pending:
            try:
                record = self._storage.load_practice_record(fname)
                book = books_cache.get(record.exercise_name)
                if book is None:
                    errors.append(f"{fname}: 找不到对应习题集 '{record.exercise_name}'")
                    continue

                result = self._grader.grade_practice(record, book)
                self._storage.update_practice_record(record, fname)
                total_graded += 1

                correct = result.correct
                total = result.total
                pct = result.score_percent
                bar = "#" * int(pct / 10) + "-" * (10 - int(pct / 10))
                print(f"  [{bar}] {record.student_name:<6} {correct}/{total} ({pct:.0f}%) -- {record.exercise_name}")
            except Exception as e:
                errors.append(f"{fname}: {e}")

        print()
        print(f"  [完成] 成功批改 {total_graded} 条记录")
        if errors:
            print(f"  [警告] {len(errors)} 条记录批改失败:")
            for err in errors:
                print(f"    - {err}")

        return False

    # ---- Feature 6: Interactive practice on machine ----

    def _do_interactive_practice(self) -> bool:
        files = self._storage.list_exercise_books()
        if not files:
            print("  [提示] 没有已保存的练习题集，请先生成")
            return False

        print("  选择题集供小明练习:")
        for i, fname in enumerate(files, start=1):
            print(f"    [{i}] {fname}")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(files):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        try:
            book = self._storage.load_exercise_book(files[idx])
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 加载失败: {e}")
            return False

        print()
        print(f"  小明，准备好了吗？共 {len(book)} 道题目，开始答题!")
        print(f"  题集: {book.name}")
        print()

        record = PracticeRecord("小明", book.name)
        for i, formula in enumerate(book, start=1):
            while True:
                raw = input(f"  第{i:2d}题: {formula}").strip()
                try:
                    answer = int(raw)
                    record.add_entry(AnswerEntry(
                        index=i, formula=formula,
                        student_answer=answer,
                        correct_answer=0, is_correct=False,
                    ))
                    break
                except ValueError:
                    print(f"    [提示] 请输入整数数字哦~")

        # Grade immediately
        result = self._grader.grade_practice(record, book)

        print()
        print("=" * 40)
        print(f"  [练习完成] 小明")
        print(f"  总分: {result.correct}/{result.total} ({result.score_percent:.0f}%)")
        print(f"  正确: {result.correct} 题 | 错误: {result.wrong} 题")
        if result.wrong_entries:
            print("  --- 需要复习的题目 ---")
            for e in result.wrong_entries:
                print(f"    第{e.index:2d}题: {e.formula}"
                      f"你的答案={e.student_answer}, 正确答案={e.correct_answer}")
        else:
            print("  [真棒] 全部正确! 满分! 继续保持!")
        print("=" * 40)

        # Auto-save
        try:
            filepath = self._storage.save_practice_record(record)
            self._current_record = record
            print(f"  [保存] 练习记录已保存至: {filepath}")
        except (IOError, ValueError) as e:
            print(f"  [警告] 记录保存失败: {e}")

        return False

    # ---- Exit ----

    @staticmethod
    def _do_exit() -> bool:
        print("  再见! 记得每天练习口算哦~")
        print()
        return True
