"""数据库连接管理器 — 单例模式，配置 WAL 模式与外键约束。"""
import os
import sqlite3
import threading
from typing import Dict, Optional


class DatabaseConnection:
    """SQLite 连接的单例管理器。

    特性:
      - 内存数据库 (':memory:') 不支持 WAL，自动回退
      - 文件数据库自动启用 WAL 日志模式以提升并发读性能
      - row_factory 设为 sqlite3.Row 以支持字典式列访问
      - 线程安全（通过 threading.Lock）
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._connection: Optional[sqlite3.Connection] = None
        self._lock = threading.Lock()

    def get_connection(self) -> sqlite3.Connection:
        """获取或创建数据库连接（线程安全）。"""
        if self._connection is not None:
            return self._connection

        with self._lock:
            if self._connection is not None:
                return self._connection

            # 确保数据目录存在（仅文件数据库需要）
            is_memory = self._db_path == ":memory:"
            if not is_memory:
                db_dir = os.path.dirname(self._db_path)
                if db_dir:
                    os.makedirs(db_dir, exist_ok=True)

            self._connection = sqlite3.connect(
                self._db_path,
                check_same_thread=False,
            )
            self._connection.row_factory = sqlite3.Row
            self._connection.execute("PRAGMA foreign_keys = ON")

            if not is_memory:
                self._connection.execute("PRAGMA journal_mode = WAL")

            return self._connection

    def close(self) -> None:
        """关闭数据库连接。"""
        if self._connection is not None:
            self._connection.close()
            self._connection = None


# 模块级单例注册表（按 db_path 区分）
_instances: Dict[str, DatabaseConnection] = {}
_instances_lock = threading.Lock()


def get_connection(db_path: str = "data/calculation_study.db") -> sqlite3.Connection:
    """获取数据库连接（模块级便捷函数）。

    Args:
        db_path: 数据库文件路径，默认 'data/calculation_study.db'。
                 传入 ':memory:' 使用内存数据库（用于测试）。

    Returns:
        sqlite3.Connection 实例，已配置 PRAGMA foreign_keys=ON 和 WAL 模式。
    """
    with _instances_lock:
        if db_path not in _instances:
            _instances[db_path] = DatabaseConnection(db_path)
        return _instances[db_path].get_connection()


def reset_connection(db_path: str = "") -> None:
    """重置连接（主要用于测试清理）。

    Args:
        db_path: 要重置的数据库路径。空字符串表示重置所有。
    """
    global _instances
    with _instances_lock:
        if db_path:
            if db_path in _instances:
                _instances[db_path].close()
                del _instances[db_path]
        else:
            for instance in _instances.values():
                instance.close()
            _instances.clear()
