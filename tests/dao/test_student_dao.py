# tests/dao/test_student_dao.py
"""StudentDAO 单元测试。"""
import pytest
from src.storage.dao.student_dao import StudentDAO
from src.storage.dao.base_dao import DataAccessException


class TestStudentDAO:
    """测试学生数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return StudentDAO(memory_conn)

    def test_get_or_create_new(self, dao):
        """新学生应被创建并返回含 id 的记录。"""
        result = dao.get_or_create("小刚", "三年级")
        assert result["name"] == "小刚"
        assert result["grade"] == "三年级"
        assert result["id"] > 0
        assert result["created_at"] is not None

    def test_get_or_create_existing(self, dao):
        """已存在学生应返回原记录（不重复插入）。"""
        r1 = dao.get_or_create("小明", "二年级")
        r2 = dao.get_or_create("小明", "二年级")
        assert r1["id"] == r2["id"]
        assert r1["name"] == r2["name"]

    def test_find_by_name_exists(self, dao):
        """按姓名查找已存在学生。"""
        dao.get_or_create("小明")
        result = dao.find_by_name("小明")
        assert result is not None
        assert result["name"] == "小明"

    def test_find_by_name_not_exists(self, dao):
        """不存在的学生返回 None。"""
        result = dao.find_by_name("不存在的人")
        assert result is None

    def test_name_case_insensitive(self, dao):
        """COLLATE NOCASE: 不区分大小写。"""
        dao.get_or_create("XiaoMing")
        result = dao.find_by_name("xiaoming")
        assert result is not None
        assert result["name"] == "XiaoMing"

    def test_duplicate_name_is_safe(self, dao):
        """重复插入同名返回已有记录，不抛异常。"""
        r1 = dao.get_or_create("小花")
        r2 = dao.get_or_create("小花")
        assert r1["id"] == r2["id"]
