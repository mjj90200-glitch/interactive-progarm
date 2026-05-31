# src/services/grader.py
from typing import List

from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, GradedResult, AnswerEntry


class Grader:
    """Grades practice records against exercise books."""

    def grade_practice(
        self, record: PracticeRecord, book: ExerciseBook,
    ) -> GradedResult:
        """Grade a practice record against the answer key in the book."""
        # Preconditions
        assert not book.is_empty(), "Require: book must not be empty"
        assert len(record) == len(book), (
            f"Require: record entries ({len(record)}) "
            f"!= book problems ({len(book)})"
        )

        correct_count = 0
        wrong_entries: List[AnswerEntry] = []

        for entry in record:
            correct = entry.formula.get_answer()
            entry.correct_answer = correct
            entry.is_correct = (entry.student_answer == correct)
            if entry.is_correct:
                correct_count += 1
            else:
                wrong_entries.append(entry)

        record.status = "graded"

        result = GradedResult(
            total=len(book),
            correct=correct_count,
            wrong_entries=wrong_entries,
        )

        # Postconditions
        assert result.total == len(book), \
            f"Ensure: result total ({result.total}) != book count ({len(book)})"
        for entry in record:
            expected = entry.formula.get_answer()
            assert entry.is_correct == (entry.student_answer == expected), \
                f"Ensure: entry {entry.index} is_correct mismatch"

        return result
