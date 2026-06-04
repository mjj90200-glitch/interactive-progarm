# src/storage/dao/student_dao.py
"""学生表数据访问对象。"""
import sqlite3
from typing import Any, Dict, Optional
from src.interfaces.repository import IStudentRepository
from src.storage.dao.base_dao import BaseDAO, DataAccessException


class StudentDAO(BaseDAO, IStudentRepository):
    """学生表 CRUD 操作。

    UNIQUE 冲突时降级为 SELECT，确保 get_or_create 幂等。
    """

    def get_or_create(self, name: str, grade: str = "") -> Dict[str, Any]:
        """获取已有学生，不存在则创建（幂等）。"""
        try:
            self._conn.execute(
                "INSERT INTO student (name, grade) VALUES (?, ?)",
                (name, grade),
            )
            self._conn.commit()
        except sqlite3.IntegrityError:
            # UNIQUE 冲突 → 学生已存在，正常降级
            pass

        row = self._conn.execute(
            "SELECT id, name, grade, created_at FROM student "
            "WHERE name = ? COLLATE NOCASE",
            (name,),
        ).fetchone()

        if row is None:
            raise DataAccessException(
                f"无法获取或创建学生 '{name}'：插入与查询均失败"
            )
        return dict(row)

    def find_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """按姓名查找学生（不区分大小写）。"""
        row = self._conn.execute(
            "SELECT id, name, grade, created_at FROM student "
            "WHERE name = ? COLLATE NOCASE",
            (name,),
        ).fetchone()
        return dict(row) if row else None
