# src/storage/dao/exercise_set_dao.py
"""习题集表数据访问对象。"""
from typing import Any, Dict, List, Optional
from src.interfaces.repository import IExerciseSetRepository
from src.storage.dao.base_dao import BaseDAO


class ExerciseSetDAO(BaseDAO, IExerciseSetRepository):
    """习题集表 CRUD 操作。"""

    def insert(self, name: str, problem_type: str) -> int:
        """插入新习题集，返回自增 id。"""
        def _do():
            self._conn.execute(
                "INSERT INTO exercise_set (name, problem_type) VALUES (?, ?)",
                (name, problem_type),
            )
            row = self._conn.execute("SELECT last_insert_rowid()").fetchone()
            return row[0]

        return self._execute_in_transaction(_do)

    def find_by_id(self, set_id: int) -> Optional[Dict[str, Any]]:
        """按主键查询习题集。"""
        row = self._conn.execute(
            "SELECT id, name, problem_type, created_at FROM exercise_set "
            "WHERE id = ?",
            (set_id,),
        ).fetchone()
        return dict(row) if row else None

    def list_all(self) -> List[Dict[str, Any]]:
        """列出所有习题集，按创建时间倒序。"""
        rows = self._conn.execute(
            "SELECT id, name, problem_type, created_at FROM exercise_set "
            "ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]
