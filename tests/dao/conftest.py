# tests/dao/conftest.py
"""DAO 测试共享夹具 — 内存数据库。"""
import sqlite3
import pytest
from src.storage.db_initializer import initialize_database


@pytest.fixture
def memory_conn():
    """创建已初始化的内存数据库连接。"""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    initialize_database(conn)
    yield conn
    conn.close()
