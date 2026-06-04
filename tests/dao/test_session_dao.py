# tests/dao/test_session_dao.py
"""SessionDAO 单元测试。"""
import pytest
from src.storage.dao.session_dao import SessionDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.answer_log_dao import AnswerLogDAO
from src.models.formula import Formula
from src.models.practice_record import AnswerEntry


class TestSessionDAO:
    """测试练习会话数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return SessionDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    @pytest.fixture
    def question_dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def answer_dao(self, memory_conn):
        return AnswerLogDAO(memory_conn)

    def test_insert_and_update_grade(self, dao, set_dao):
        """创建会话 → 默认 status='pending' → 批改后变为 'graded'。"""
        set_id = set_dao.insert("测试习题", "addition")
        session_id = dao.insert("小明", set_id)

        # 验证初始状态
        row = dao._conn.execute(
            "SELECT status, total_score FROM practice_session WHERE id = ?",
            (session_id,)
        ).fetchone()
        assert row["status"] == "pending"
        assert row["total_score"] == 0.0

        # 批改
        dao.update_grade(session_id, 85.5, "2026-06-04 15:00:00")
        updated = dao._conn.execute(
            "SELECT status, total_score, graded_at FROM practice_session "
            "WHERE id = ?",
            (session_id,)
        ).fetchone()
        assert updated["status"] == "graded"
        assert updated["total_score"] == 85.5
        assert updated["graded_at"] == "2026-06-04 15:00:00"

    def test_find_by_student(self, dao, set_dao):
        """按学生姓名查询多个会话，按时间倒序。"""
        set_id = set_dao.insert("测试", "addition")
        s1 = dao.insert("小明", set_id)
        s2 = dao.insert("小明", set_id)

        sessions = dao.find_by_student("小明")
        assert len(sessions) == 2
        # 倒序：s2 先于 s1
        assert sessions[0]["id"] == s2
        assert sessions[1]["id"] == s1

    def test_find_stats_by_student(self, dao, set_dao, question_dao, answer_dao):
        """成绩统计应包含题数、正确数、得分。"""
        set_id = set_dao.insert("统计测试", "addition")
        formulas = [Formula(1, 2, "+"), Formula(3, 4, "+"), Formula(5, 1, "-")]
        question_dao.batch_insert(set_id, formulas)
        q_ids = [r["id"] for r in question_dao.find_by_set_id(set_id)]

        # 创建已批改会话
        session_id = dao.insert("小明", set_id)
        dao.update_grade(session_id, 66.7, "2026-06-04 12:00:00")

        entries = [
            AnswerEntry(index=0, formula=formulas[0], student_answer=3, correct_answer=3, is_correct=True),
            AnswerEntry(index=1, formula=formulas[1], student_answer=7, correct_answer=7, is_correct=True),
            AnswerEntry(index=2, formula=formulas[2], student_answer=0, correct_answer=4, is_correct=False),
        ]
        answer_dao.batch_insert(session_id, entries, q_ids)

        stats = dao.find_stats_by_student("小明")
        assert len(stats) == 1
        assert stats[0]["total_questions"] == 3
        assert stats[0]["correct_count"] == 2
        assert stats[0]["total_score"] == 66.7

    def test_find_by_student_no_records(self, dao):
        """无记录学生返回空列表。"""
        sessions = dao.find_by_student("不存在的人")
        assert sessions == []

    def test_insert_without_exercise_set(self, dao):
        """exercise_set_id 可为 None。"""
        session_id = dao.insert("匿名学生")
        assert session_id > 0
