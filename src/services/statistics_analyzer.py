# src/services/statistics_analyzer.py
from collections import defaultdict
from typing import Dict, List, Optional

from src.models.practice_record import PracticeRecord, AnswerEntry


class StudentStats:
    """Statistics for a single student."""

    def __init__(self, name: str) -> None:
        self.name: str = name
        self.total_exercises: int = 0
        self.scores: List[float] = []
        self.all_wrong_entries: List[AnswerEntry] = []

    @property
    def avg_score(self) -> float:
        if not self.scores:
            return 0.0
        return sum(self.scores) / len(self.scores)

    @property
    def max_score(self) -> float:
        return max(self.scores) if self.scores else 0.0

    @property
    def min_score(self) -> float:
        return min(self.scores) if self.scores else 0.0

    @property
    def total_wrong(self) -> int:
        return len(self.all_wrong_entries)

    def add_record(self, record: PracticeRecord) -> None:
        self.total_exercises += 1
        correct = sum(1 for e in record if e.is_correct)
        total = record.total_count
        score = (correct / total * 100) if total > 0 else 0.0
        self.scores.append(score)
        self.all_wrong_entries.extend(
            e for e in record if not e.is_correct
        )


class StatisticsAnalyzer:
    """Analyzes historical practice records."""

    def analyze(self, records: List[PracticeRecord]) -> Dict[str, StudentStats]:
        stats_map: Dict[str, StudentStats] = {}

        for record in records:
            name = record.student_name or "未知学生"
            if name not in stats_map:
                stats_map[name] = StudentStats(name)
            stats_map[name].add_record(record)

        # Postcondition validation
        for name, stats in stats_map.items():
            student_records = [
                r for r in records
                if (r.student_name or "未知学生") == name
            ]
            assert stats.total_exercises == len(student_records), (
                f"Ensure: {name} stats.exercises={stats.total_exercises} "
                f"!= records count={len(student_records)}"
            )

        return stats_map

    def find_weakest_exercise(
        self, records: List[PracticeRecord], student_name: str = "",
    ) -> Optional[PracticeRecord]:
        target = records
        if student_name:
            target = [r for r in records if r.student_name == student_name]
        if not target:
            return None

        def score(r: PracticeRecord) -> float:
            correct = sum(1 for e in r if e.is_correct)
            total = r.total_count
            return (correct / total * 100) if total > 0 else 0.0

        return min(target, key=score)

    def get_wrong_formulas_by_operator(
        self, records: List[PracticeRecord],
    ) -> Dict[str, int]:
        counts: Dict[str, int] = defaultdict(int)
        for record in records:
            for entry in record:
                if not entry.is_correct:
                    counts[entry.formula.operator] += 1
        return dict(counts)
