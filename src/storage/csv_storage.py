# src/storage/csv_storage.py
import csv
import os
from datetime import datetime
from glob import glob
from typing import List

from src.interfaces.storage import IStorage
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry


class CsvStorage(IStorage):
    """CSV file storage implementation of IStorage interface."""

    EXERCISE_HEADER = ["operand_a", "operator", "operand_b"]
    RECORD_HEADER = [
        "index", "operand_a", "operator", "operand_b",
        "student_answer", "correct_answer", "is_correct",
    ]

    def __init__(self, data_dir: str = "data") -> None:
        self._data_dir = data_dir
        self._exercise_dir = os.path.join(data_dir, "exercise_books")
        self._record_dir = os.path.join(data_dir, "practice_records")
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        os.makedirs(self._exercise_dir, exist_ok=True)
        os.makedirs(self._record_dir, exist_ok=True)

    # ---- Exercise Books ----

    def save_exercise_book(self, book: ExerciseBook, filename: str = "") -> str:
        if book.is_empty():
            raise ValueError("不能保存空的习题集")

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = book.problem_type or "exercise"
            filename = f"{safe_name}_{timestamp}.csv"

        filepath = os.path.join(self._exercise_dir, filename)
        try:
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(self.EXERCISE_HEADER)
                for formula in book:
                    writer.writerow([
                        formula.operand_a, formula.operator, formula.operand_b,
                    ])
        except OSError as e:
            raise IOError(f"无法写入习题集文件 '{filepath}': {e}") from e

        return filepath

    def load_exercise_book(self, filename: str) -> ExerciseBook:
        filepath = os.path.join(self._exercise_dir, filename)
        if not os.path.isfile(filepath):
            raise FileNotFoundError(f"习题集文件不存在: '{filepath}'")

        book = ExerciseBook(
            name=os.path.splitext(filename)[0],
            problem_type=self._guess_type_from_filename(filename),
        )

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    raise ValueError(f"CSV 文件 '{filename}' 表头为空")
                for row_num, row in enumerate(reader, start=2):
                    try:
                        formula = Formula.from_csv_row(
                            row["operand_a"], row["operand_b"], row["operator"],
                        )
                        book.add(formula)
                    except (KeyError, ValueError) as e:
                        raise ValueError(
                            f"CSV 文件 '{filename}' 第 {row_num} 行格式错误: {e}"
                        ) from e
        except OSError as e:
            raise IOError(f"无法读取习题集文件 '{filepath}': {e}") from e

        return book

    def list_exercise_books(self) -> List[str]:
        pattern = os.path.join(self._exercise_dir, "*.csv")
        return sorted([
            os.path.basename(p) for p in glob(pattern) if os.path.isfile(p)
        ])

    # ---- Practice Records ----

    def save_practice_record(self, record: PracticeRecord, filename: str = "") -> str:
        if record.total_count == 0:
            raise ValueError("不能保存空的操练记录")

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = record.student_name or "student"
            filename = f"{safe_name}_{timestamp}.csv"

        filepath = os.path.join(self._record_dir, filename)
        self._write_record_csv(filepath, record)
        return filepath

    def update_practice_record(self, record: PracticeRecord, filename: str) -> str:
        filepath = os.path.join(self._record_dir, filename)
        self._write_record_csv(filepath, record)
        return filepath

    def _write_record_csv(self, filepath: str, record: PracticeRecord) -> None:
        try:
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                # Metadata row
                writer.writerow([
                    "#", "student", record.student_name,
                    "exercise", record.exercise_name,
                    "timestamp", record.timestamp.isoformat(),
                    "status", record.status,
                ])
                # Header row
                writer.writerow(self.RECORD_HEADER)
                # Data rows
                for entry in record:
                    correct_str = str(entry.correct_answer) if entry.correct_answer else ""
                    is_correct_str = (
                        "✓" if entry.is_correct
                        else ("✗" if record.status == "graded" else "")
                    )
                    writer.writerow([
                        entry.index,
                        entry.formula.operand_a,
                        entry.formula.operator,
                        entry.formula.operand_b,
                        entry.student_answer,
                        correct_str,
                        is_correct_str,
                    ])
        except OSError as e:
            raise IOError(f"无法写入操练记录文件 '{filepath}': {e}") from e

    def load_practice_record(self, filename: str) -> PracticeRecord:
        filepath = os.path.join(self._record_dir, filename)
        if not os.path.isfile(filepath):
            raise FileNotFoundError(f"操练记录文件不存在: '{filepath}'")

        record = PracticeRecord()

        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if len(rows) < 2:
            raise ValueError(f"CSV 文件 '{filename}' 数据行不足")

        # Parse metadata row
        meta_row = rows[0]
        if meta_row and meta_row[0] == "#":
            for i in range(1, len(meta_row) - 1, 2):
                key = meta_row[i]
                val = meta_row[i + 1] if i + 1 < len(meta_row) else ""
                if key == "student":
                    record.student_name = val
                elif key == "exercise":
                    record.exercise_name = val
                elif key == "timestamp":
                    try:
                        record.timestamp = datetime.fromisoformat(val)
                    except (ValueError, IndexError):
                        pass
                elif key == "status":
                    record.status = val

        # Parse data rows (skip metadata row and header row)
        for row in rows[2:]:
            if not row or len(row) < 5:
                continue
            entry = AnswerEntry.from_csv_row({
                "index": row[0] if len(row) > 0 else "0",
                "operand_a": row[1] if len(row) > 1 else "0",
                "operator": row[2] if len(row) > 2 else "+",
                "operand_b": row[3] if len(row) > 3 else "0",
                "student_answer": row[4] if len(row) > 4 else "0",
                "correct_answer": row[5] if len(row) > 5 else "",
                "is_correct": row[6] if len(row) > 6 else "",
            })
            record.add_entry(entry)

        return record

    def list_practice_records(self, status: str = "") -> List[str]:
        pattern = os.path.join(self._record_dir, "*.csv")
        all_files = sorted([
            os.path.basename(p) for p in glob(pattern) if os.path.isfile(p)
        ])

        if not status:
            return all_files

        filtered = []
        for fname in all_files:
            try:
                record = self.load_practice_record(fname)
                if record.status == status:
                    filtered.append(fname)
            except (ValueError, KeyError, FileNotFoundError):
                pass
        return filtered

    @staticmethod
    def _guess_type_from_filename(filename: str) -> str:
        lower = filename.lower()
        if "addition" in lower or "加法" in lower:
            return "addition"
        if "subtraction" in lower or "减法" in lower:
            return "subtraction"
        return "mixed"
