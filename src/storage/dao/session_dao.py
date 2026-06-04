# src/storage/dao/session_dao.py
"""练习会话表数据访问对象。"""
from typing import Any, Dict, List, Optional
from src.interfaces.repository import ISessionRepository
from src.storage.dao.base_dao import BaseDAO, DataAccessException


class SessionDAO(BaseDAO, ISessionRepository):
    """练习会话表 CRUD 操作。"""

    def insert(self, student_name: str,
               exercise_set_id: Optional[int] = None) -> int:
        """创建新会话（status='pending'），返回自增 id。"""
        def _do():
            self._conn.execute(
                "INSERT INTO practice_session (student_name, exercise_set_id) "
                "VALUES (?, ?)",
                (student_name, exercise_set_id),
            )
            row = self._conn.execute("SELECT last_insert_rowid()").fetchone()
            return row[0]

        return self._execute_in_transaction(_do)

    def update_grade(self, session_id: int, total_score: float,
                     graded_at: str) -> None:
        """批改后更新状态、得分、批改时间。"""
        def _do():
            cursor = self._conn.execute(
                "UPDATE practice_session "
                "SET status = 'graded', total_score = ?, graded_at = ? "
                "WHERE id = ?",
                (total_score, graded_at, session_id),
            )
            if cursor.rowcount == 0:
                raise DataAccessException(
                    f"会话 id={session_id} 不存在，无法更新批改状态"
                )

        self._execute_in_transaction(_do)

    def find_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        """按学生姓名查询所有会话，按创建时间倒序。"""
        rows = self._conn.execute(
            "SELECT id, student_name, exercise_set_id, status, total_score, "
            "created_at, graded_at FROM practice_session "
            "WHERE student_name = ? COLLATE NOCASE "
            "ORDER BY created_at DESC, id DESC",
            (student_name,),
        ).fetchall()
        return [dict(row) for row in rows]

    def find_stats_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        """查询学生历次练习成绩统计（JOIN answer_log 聚合）。"""
        rows = self._conn.execute(
            "SELECT ps.id, ps.total_score, ps.created_at, "
            "COUNT(al.id) AS total_questions, "
            "COALESCE(SUM(al.is_correct), 0) AS correct_count "
            "FROM practice_session ps "
            "LEFT JOIN answer_log al ON ps.id = al.session_id "
            "WHERE ps.student_name = ? COLLATE NOCASE "
            "AND ps.status = 'graded' "
            "GROUP BY ps.id "
            "ORDER BY ps.created_at DESC",
            (student_name,),
        ).fetchall()
        return [dict(row) for row in rows]
