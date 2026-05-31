# src/services/score_calculator.py
from src.models.practice_record import PracticeRecord


def calculate_score(record: PracticeRecord) -> float:
    """Calculate the score percentage for a practice record.

    Returns 0.0 if the record has no entries.
    """
    total = record.total_count
    if total == 0:
        return 0.0
    correct = sum(1 for e in record if e.is_correct)
    return (correct / total) * 100
