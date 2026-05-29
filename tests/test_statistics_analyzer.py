# tests/test_statistics_analyzer.py
from src.services.statistics_analyzer import StatisticsAnalyzer, StudentStats
from src.models.practice_record import PracticeRecord, AnswerEntry
from src.models.formula import Formula


def _make_record(student, exercise, score_pct):
    """Helper: create a graded practice record with given score percentage."""
    record = PracticeRecord(student, exercise)
    record.status = "graded"
    total = 10
    correct = int(total * score_pct / 100)
    for i in range(total):
        f = Formula(i + 1, i, "-") if i % 2 == 0 else Formula(i, i + 1, "+")
        is_correct = i < correct
        entry = AnswerEntry(
            index=i + 1, formula=f,
            student_answer=f.get_answer() if is_correct else 999,
            correct_answer=f.get_answer(),
            is_correct=is_correct,
        )
        record.add_entry(entry)
    return record


class TestStatisticsAnalyzer:
    def test_analyze_single_student(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "加法练习", 80),
            _make_record("小明", "减法练习", 90),
        ]
        stats_map = analyzer.analyze(records)
        assert "小明" in stats_map
        stats = stats_map["小明"]
        assert stats.total_exercises == 2
        assert stats.avg_score == 85.0
        assert stats.max_score == 90.0
        assert stats.min_score == 80.0

    def test_analyze_multiple_students(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "加法练习", 80),
            _make_record("小红", "加法练习", 100),
        ]
        stats_map = analyzer.analyze(records)
        assert len(stats_map) == 2
        assert stats_map["小明"].avg_score == 80.0
        assert stats_map["小红"].avg_score == 100.0

    def test_analyze_empty_returns_empty(self):
        analyzer = StatisticsAnalyzer()
        stats_map = analyzer.analyze([])
        assert len(stats_map) == 0

    def test_find_weakest_exercise(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "加法练习", 80),
            _make_record("小明", "减法练习", 50),
            _make_record("小明", "混合练习", 90),
        ]
        weakest = analyzer.find_weakest_exercise(records)
        assert weakest.exercise_name == "减法练习"
        assert weakest.status == "graded"

    def test_get_wrong_by_operator(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "练习1", 80),
        ]
        wrong_by_op = analyzer.get_wrong_formulas_by_operator(records)
        assert isinstance(wrong_by_op, dict)

    def test_student_stats_empty(self):
        stats = StudentStats("测试")
        assert stats.avg_score == 0.0
        assert stats.max_score == 0.0
        assert stats.min_score == 0.0
        assert stats.total_wrong == 0
