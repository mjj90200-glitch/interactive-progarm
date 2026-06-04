# src/storage/dao/base_dao.py
"""DAO 基类 — 提供事务包装与统一异常处理。"""
import sqlite3
from typing import Callable, Optional, TypeVar

T = TypeVar("T")


class DataAccessException(Exception):
    """数据访问层统一异常，包装 sqlite3.Error 为业务异常。"""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.cause = cause


class BaseDAO:
    """所有 DAO 类的抽象基类。

    提供:
      - 连接引用 _conn
      - _execute_in_transaction() 事务包装方法，失败自动回滚
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        """注入数据库连接。

        Args:
            conn: 已配置的 sqlite3.Connection 实例
        """
        self._conn = conn

    def _execute_in_transaction(self, operation: Callable[[], T]) -> T:
        """在事务中执行数据库操作，失败自动回滚。

        Args:
            operation: 无参回调函数，包含要执行的 SQL 语句

        Returns:
            回调函数的返回值

        Raises:
            DataAccessException: 包装原始 sqlite3.Error
        """
        try:
            with self._conn:
                return operation()
        except sqlite3.IntegrityError as e:
            raise DataAccessException(
                f"数据完整性约束冲突: {e}", cause=e
            ) from e
        except sqlite3.OperationalError as e:
            raise DataAccessException(
                f"数据库操作异常（可能表不存在或磁盘错误）: {e}", cause=e
            ) from e
        except sqlite3.Error as e:
            raise DataAccessException(
                f"数据库未知错误: {e}", cause=e
            ) from e
