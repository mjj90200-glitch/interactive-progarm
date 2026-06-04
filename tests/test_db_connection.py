"""数据库连接管理器单元测试。"""
import sqlite3
import pytest
from src.storage.db_connection import DatabaseConnection, get_connection, reset_connection


class TestDatabaseConnection:
    """测试 DatabaseConnection 单例行为与连接配置。"""

    def test_singleton_same_instance(self):
        """两次 get_connection 返回同一连接对象。"""
        conn1 = get_connection(":memory:")
        conn2 = get_connection(":memory:")
        assert conn1 is conn2

    def test_foreign_keys_enabled(self):
        """连接应启用外键约束。"""
        conn = get_connection(":memory:")
        cursor = conn.execute("PRAGMA foreign_keys")
        assert cursor.fetchone()[0] == 1

    def test_wal_mode(self):
        """文件数据库应使用 WAL 日志模式。"""
        import tempfile, os
        tmp = os.path.join(tempfile.gettempdir(), "test_wal.db")
        try:
            conn = get_connection(tmp)
            cursor = conn.execute("PRAGMA journal_mode")
            mode = cursor.fetchone()[0].upper()
            assert mode == "WAL"
        finally:
            reset_connection()
            if os.path.exists(tmp):
                os.remove(tmp)
            if os.path.exists(tmp + "-wal"):
                os.remove(tmp + "-wal")
            if os.path.exists(tmp + "-shm"):
                os.remove(tmp + "-shm")

    def test_connection_is_sqlite3_connection(self):
        """返回的是 sqlite3.Connection 类型。"""
        conn = get_connection(":memory:")
        assert isinstance(conn, sqlite3.Connection)

    def test_row_factory_is_dict(self):
        """row_factory 应设为 sqlite3.Row 以便字典访问。"""
        conn = get_connection(":memory:")
        conn.execute("CREATE TABLE _t (a INT)")
        conn.execute("INSERT INTO _t VALUES (1)")
        row = conn.execute("SELECT a FROM _t").fetchone()
        assert row["a"] == 1
