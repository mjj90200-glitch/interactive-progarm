# tests/dao/test_question_dao.py
"""QuestionDAO 单元测试。"""
import pytest
from src.models.formula import Formula
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO


class TestQuestionDAO:
    """测试题目数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    def test_batch_insert_and_find_by_set_id(self, dao, set_dao):
        """批量插入题目后可按习题集 id 查询。"""
        set_id = set_dao.insert("加法测试", "addition")
        formulas = [
            Formula(3, 5, "+"),
            Formula(7, 2, "+"),
            Formula(1, 9, "+"),
        ]
        dao.batch_insert(set_id, formulas)

        results = dao.find_by_set_id(set_id)
        assert len(results) == 3
        assert results[0]["sort_order"] == 0
        assert results[0]["operand_a"] == 3
        assert results[0]["correct_answer"] == 8
        assert results[1]["sort_order"] == 1
        assert results[2]["sort_order"] == 2

    def test_find_by_set_id_orders_correctly(self, dao, set_dao):
        """查询结果应按 sort_order 升序。"""
        set_id = set_dao.insert("排序测试", "mixed")
        formulas = [Formula(10, 5, "-"), Formula(1, 1, "+"), Formula(8, 3, "-")]
        dao.batch_insert(set_id, formulas)

        results = dao.find_by_set_id(set_id)
        orders = [r["sort_order"] for r in results]
        assert orders == [0, 1, 2]

    def test_find_by_empty_set(self, dao):
        """查询不存在的习题集返回空列表。"""
        results = dao.find_by_set_id(99999)
        assert results == []

    def test_batch_insert_empty_list(self, dao, set_dao):
        """空列表插入不报错。"""
        set_id = set_dao.insert("空测试", "addition")
        dao.batch_insert(set_id, [])
        results = dao.find_by_set_id(set_id)
        assert results == []
