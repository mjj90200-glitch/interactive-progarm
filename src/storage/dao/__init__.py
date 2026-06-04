# src/storage/dao/__init__.py
"""DAO 层 — 每个数据库表对应一个 DAO 类。"""
from src.storage.dao.base_dao import BaseDAO, DataAccessException

__all__ = ["BaseDAO", "DataAccessException"]
