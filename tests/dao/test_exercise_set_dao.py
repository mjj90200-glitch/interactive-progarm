# tests/dao/test_exercise_set_dao.py
"""ExerciseSetDAO 单元测试。"""
import pytest
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.base_dao import DataAccessException


class TestExerciseSetDAO:
    """测试习题集数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    def test_insert_and_find_by_id(self, dao):
        """插入习题集后可按键查询。"""
        set_id = dao.insert("10以内加法", "addition")
        assert set_id > 0

        result = dao.find_by_id(set_id)
        assert result is not None
        assert result["name"] == "10以内加法"
        assert result["problem_type"] == "addition"
        assert result["created_at"] is not None

    def test_list_all(self, dao):
        """list_all 返回所有习题集。"""
        dao.insert("习题集A", "addition")
        dao.insert("习题集B", "subtraction")
        dao.insert("习题集C", "mixed")

        all_sets = dao.list_all()
        assert len(all_sets) == 3
        names = {s["name"] for s in all_sets}
        assert names == {"习题集A", "习题集B", "习题集C"}

    def test_find_by_id_not_exists(self, dao):
        """不存在的 id 返回 None。"""
        result = dao.find_by_id(99999)
        assert result is None

    def test_invalid_problem_type_raises(self, dao):
        """CHECK 约束拒绝非法 problem_type。"""
        with pytest.raises(DataAccessException, match="完整性约束"):
            dao.insert("坏数据", "multiplication")

    def test_insert_empty_name_raises(self, dao):
        """NOT NULL 约束拒绝空名。"""
        with pytest.raises(DataAccessException):
            dao.insert(None, "addition")
