# src/services/grader.py
import re
from typing import List, Optional

from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, GradedResult, AnswerEntry

# Precompiled regex patterns for answer parsing
_NUMBER_EXTRACT_PATTERN = re.compile(r"-?\d+")
_PURE_NUMBER_PATTERN = re.compile(r"^\s*(-?\d+)\s*$")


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

    @staticmethod
    def parse_answers_text(
        text: str, expected_count: Optional[int] = None,
    ) -> List[int]:
        """Parse answer text into list of integers. Supports multiple formats."""
        answers: List[int] = []
        lines = text.strip().splitlines()

        for line_num, line in enumerate(lines, start=1):
            line = line.strip()
            if not line:
                continue

            # Try matching as pure number line first
            pure_match = _PURE_NUMBER_PATTERN.match(line)
            if pure_match:
                answers.append(int(pure_match.group(1)))
                continue

            # Extract all numbers, take the last one as answer
            numbers = _NUMBER_EXTRACT_PATTERN.findall(line)
            if numbers:
                answers.append(int(numbers[-1]))
            else:
                raise ValueError(
                    f"第 {line_num} 行无法解析为有效答案: '{line}'"
                )

        if expected_count is not None and len(answers) != expected_count:
            raise ValueError(
                f"解析出 {len(answers)} 个答案，但期望 {expected_count} 个"
            )

        return answers

    @staticmethod
    def parse_answers_csv(text: str) -> List[int]:
        """Parse comma-separated answer text."""
        cleaned = re.sub(r'[\s"\']+', '', text)
        if not cleaned:
            return []
        parts = cleaned.split(",")
        answers = []
        for part in parts:
            if not part:
                continue
            try:
                answers.append(int(part))
            except ValueError:
                raise ValueError(f"无法将 '{part}' 解析为整数答案")
        return answers
