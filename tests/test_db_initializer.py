# tests/test_db_initializer.py
"""数据库初始化器单元测试。"""
import sqlite3
import pytest
from src.storage.db_initializer import initialize_database, DDL_STATEMENTS


class TestDatabaseInitializer:
    """测试 DDL 自动建表逻辑。"""

    @pytest.fixture
    def memory_conn(self):
        """内存数据库连接，每次测试独立。"""
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.close()

    def test_all_tables_created(self, memory_conn):
        """初始化后应有 5 张核心表。"""
        initialize_database(memory_conn)
        tables = memory_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = {row["name"] for row in tables if row["name"] != "sqlite_sequence"}
        assert table_names == {
            "student", "exercise_set", "question",
            "practice_session", "answer_log",
        }

    def test_idempotent_initialization(self, memory_conn):
        """重复调用 initialize_database 不报错。"""
        initialize_database(memory_conn)
        initialize_database(memory_conn)  # 不应抛出异常
        tables = memory_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = {row["name"] for row in tables if row["name"] != "sqlite_sequence"}
        assert len(table_names) == 5

    def test_indexes_created(self, memory_conn):
        """核心索引应被创建。"""
        initialize_database(memory_conn)
        indexes = memory_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' ORDER BY name"
        ).fetchall()
        index_names = {row["name"] for row in indexes}
        expected = {
            "idx_question_exercise_set",
            "idx_session_student",
            "idx_session_created",
            "idx_answer_session",
            "idx_answer_correct",
        }
        assert expected.issubset(index_names)

    def test_check_constraint_enforced(self, memory_conn):
        """CHECK 约束应生效。"""
        initialize_database(memory_conn)
        with pytest.raises(sqlite3.IntegrityError):
            memory_conn.execute(
                "INSERT INTO question (exercise_set_id, operand_a, operator, "
                "operand_b, correct_answer) VALUES (1, 200, '+', 10, 210)"
            )

    def test_foreign_key_cascade(self, memory_conn):
        """级联删除应生效：删除习题集时关联题目自动删除。"""
        initialize_database(memory_conn)
        memory_conn.execute(
            "INSERT INTO exercise_set (name, problem_type) VALUES ('test', 'addition')"
        )
        set_id = memory_conn.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]
        memory_conn.execute(
            "INSERT INTO question (exercise_set_id, operand_a, operator, "
            "operand_b, correct_answer) VALUES (?, 1, '+', 2, 3)", (set_id,)
        )
        # 删除习题集
        memory_conn.execute("DELETE FROM exercise_set WHERE id = ?", (set_id,))
        # 验证题目也被删除
        remaining = memory_conn.execute(
            "SELECT COUNT(*) FROM question WHERE exercise_set_id = ?", (set_id,)
        ).fetchone()[0]
        assert remaining == 0
