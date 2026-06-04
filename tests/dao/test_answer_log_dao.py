# tests/dao/test_answer_log_dao.py
"""AnswerLogDAO 单元测试 — 错题查询是核心功能。"""
import pytest
from src.models.formula import Formula
from src.models.practice_record import AnswerEntry
from src.storage.dao.answer_log_dao import AnswerLogDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.session_dao import SessionDAO


class TestAnswerLogDAO:
    """测试答题记录数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return AnswerLogDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    @pytest.fixture
    def question_dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def session_dao(self, memory_conn):
        return SessionDAO(memory_conn)

    def _setup_session_with_entries(
        self, set_dao, question_dao, session_dao, dao,
        student_name, formulas, answers,
    ):
        """辅助方法：创建习题集→题目→会话→答题记录。"""
        set_id = set_dao.insert(f"{student_name}测试", "mixed")
        question_dao.batch_insert(set_id, formulas)
        q_ids = [r["id"] for r in question_dao.find_by_set_id(set_id)]

        session_id = session_dao.insert(student_name, set_id)
        session_dao.update_grade(session_id, 0.0, "2026-06-04 12:00:00")

        entries = []
        for i, (formula, ans) in enumerate(zip(formulas, answers)):
            correct = formula.get_answer()
            entries.append(AnswerEntry(
                index=i, formula=formula,
                student_answer=ans,
                correct_answer=correct,
                is_correct=(ans == correct),
            ))

        dao.batch_insert(session_id, entries, q_ids)
        return session_id

    def test_find_wrong_by_student(self, set_dao, question_dao, session_dao, dao):
        """核心测试：查询某学生所有错题，去重。"""
        formulas = [
            Formula(3, 5, "+"),   # 8
            Formula(7, 2, "+"),   # 9
            Formula(4, 4, "+"),   # 8
            Formula(10, 3, "-"),  # 7
        ]
        # 第1次: 错 3+5, 4+4
        self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "小明", formulas, [9, 9, 7, 7],
        )

        # 第2次: 错 3+5, 4+4, 10-3 (3+5和4+4与第一次重叠)
        self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "小明", formulas, [9, 9, 7, 2],
        )

        wrong = dao.find_wrong_by_student("小明")
        # 唯一错题: 3+5, 4+4, 10-3（去重后3题）
        assert len(wrong) == 3
        wrong_keys = {(r["operand_a"], r["operator"], r["operand_b"])
                       for r in wrong}
        assert (3, "+", 5) in wrong_keys
        assert (4, "+", 4) in wrong_keys
        assert (10, "-", 3) in wrong_keys

    def test_find_wrong_empty_result(self, dao):
        """全对的学生错题查询返回空列表。"""
        wrong = dao.find_wrong_by_student("全对学霸")
        assert wrong == []

    def test_find_wrong_case_insensitive(self, set_dao, question_dao,
                                          session_dao, dao):
        """姓名大小写不敏感。"""
        formulas = [Formula(1, 1, "+")]
        self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "XiaoMing", formulas, [3],
        )
        wrong_lower = dao.find_wrong_by_student("xiaoming")
        assert len(wrong_lower) == 1

    def test_find_by_session(self, set_dao, question_dao, session_dao, dao):
        """按会话 id 查询所有答题记录。"""
        formulas = [Formula(2, 3, "+"), Formula(5, 1, "-")]
        sid = self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "小红", formulas, [5, 4],
        )
        entries = dao.find_by_session(sid)
        assert len(entries) == 2
        assert entries[0]["student_answer"] == 5
        assert entries[1]["student_answer"] == 4
