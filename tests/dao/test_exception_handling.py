# tests/dao/test_exception_handling.py
"""异常处理与防御性编程集成测试。"""
import sqlite3
import pytest
from src.storage.dao.base_dao import DataAccessException
from src.storage.dao.student_dao import StudentDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.session_dao import SessionDAO
from src.storage.dao.answer_log_dao import AnswerLogDAO
from src.models.formula import Formula
from src.models.practice_record import AnswerEntry


class TestExceptionHandling:
    """测试 DAO 层的容错与恢复能力。"""

    @pytest.fixture
    def student_dao(self, memory_conn):
        return StudentDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    @pytest.fixture
    def question_dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def session_dao(self, memory_conn):
        return SessionDAO(memory_conn)

    @pytest.fixture
    def answer_dao(self, memory_conn):
        return AnswerLogDAO(memory_conn)

    # ---- UNIQUE 约束 ----

    def test_duplicate_student_is_safe(self, student_dao):
        """重复学生名不崩溃，返回已有记录。"""
        r1 = student_dao.get_or_create("小明")
        r2 = student_dao.get_or_create("小明")  # 不应抛异常
        assert r1["id"] == r2["id"]

    # ---- CHECK 约束 ----

    def test_invalid_problem_type_raises(self, set_dao):
        """非法 problem_type 被 CHECK 约束拦截。"""
        with pytest.raises(DataAccessException, match="完整性约束"):
            set_dao.insert("坏习题集", "multiplication")

    def test_invalid_question_operand_raises(self, question_dao, set_dao):
        """操作数超出范围被 CHECK 约束拦截。"""
        set_id = set_dao.insert("测试", "addition")

        class BadFormula:
            operand_a = 200
            operator = "+"
            operand_b = 50
            @staticmethod
            def get_answer():
                return 250

        with pytest.raises(DataAccessException, match="完整性约束"):
            question_dao.batch_insert(set_id, [BadFormula()])

    # ---- FOREIGN KEY 约束 ----

    def test_foreign_key_violation_answer_log(self, answer_dao):
        """插入答题记录时引用不存在的 session 被拒绝。"""
        entries = [AnswerEntry(
            index=0,
            formula=Formula(1, 2, "+"),
            student_answer=3,
            correct_answer=3,
            is_correct=True,
        )]
        with pytest.raises(DataAccessException):
            answer_dao.batch_insert(99999, entries, [99999])

    # ---- 事务原子性 ----

    def test_batch_insert_atomic(self, question_dao, set_dao):
        """批量插入中如果一条失败，整体回滚。"""
        set_id = set_dao.insert("原子性测试", "addition")

        class BadOne:
            operand_a = 300
            operator = "+"
            operand_b = 50
            @staticmethod
            def get_answer():
                return 350

        try:
            question_dao.batch_insert(set_id, [Formula(1, 2, "+"), BadOne(), Formula(3, 4, "+")])
        except DataAccessException:
            pass

        # 事务回滚 → 一条都没插入
        remaining = question_dao.find_by_set_id(set_id)
        assert len(remaining) == 0

    # ---- 空数据安全 ----

    def test_empty_batch_insert_no_error(self, question_dao, set_dao):
        """空列表批量插入不抛异常。"""
        set_id = set_dao.insert("空", "addition")
        question_dao.batch_insert(set_id, [])  # 不应报错

    def test_find_wrong_empty_db(self, answer_dao):
        """空数据库错题查询返回空列表。"""
        result = answer_dao.find_wrong_by_student("任何人")
        assert result == []
