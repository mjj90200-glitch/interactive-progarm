# src/services/error_review.py
from typing import List, Optional

from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord


class ErrorReviewGenerator:
    """Generates review exercise books from wrong answers."""

    def generate_from_record(self, record: PracticeRecord) -> ExerciseBook:
        assert record.total_count > 0, "Require: record must have entries"

        wrong_formulas = [
            e.formula for e in record if not e.is_correct
        ]

        book = ExerciseBook(
            name=f"错题重练 - {record.exercise_name}",
            problem_type="mixed",
        )
        for formula in wrong_formulas:
            book.add(formula)

        return book

    def generate_from_records(
        self, records: List[PracticeRecord], student_name: str = "",
    ) -> ExerciseBook:
        if not records:
            raise ValueError("历史记录列表为空，无法生成错题集")

        target = records
        if student_name:
            target = [r for r in records if r.student_name == student_name]

        if not target:
            raise ValueError(f"未找到学生 '{student_name}' 的历史记录")

        seen: set = set()
        book = ExerciseBook(
            name=f"错题重练 - {student_name or '全部学生'} (合并)",
            problem_type="mixed",
        )

        for record in target:
            for entry in record:
                if not entry.is_correct:
                    key = str(entry.formula)
                    if key not in seen:
                        seen.add(key)
                        book.add(entry.formula)

        # Postcondition: every formula in the review book was actually wrong
        for formula in book:
            found_wrong = any(
                str(formula) == str(e.formula) and not e.is_correct
                for r in target
                for e in r.get_entries()
            )
            assert found_wrong, (
                f"Ensure: formula '{formula}' not found as wrong in source"
            )

        return book

    def generate_from_weakest(
        self, records: List[PracticeRecord], student_name: str = "",
    ) -> Optional[ExerciseBook]:
        target = records
        if student_name:
            target = [r for r in records if r.student_name == student_name]

        if not target:
            return None

        def score(r: PracticeRecord) -> float:
            correct = sum(1 for e in r if e.is_correct)
            total = r.total_count
            return (correct / total * 100) if total > 0 else 0.0

        weakest = min(target, key=score)
        return self.generate_from_record(weakest)
