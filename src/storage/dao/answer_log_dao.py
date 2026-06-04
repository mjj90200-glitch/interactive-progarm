# src/storage/dao/answer_log_dao.py
"""答题记录表数据访问对象。"""
from typing import Any, Dict, List
from src.models.practice_record import AnswerEntry
from src.interfaces.repository import IAnswerLogRepository
from src.storage.dao.base_dao import BaseDAO


class AnswerLogDAO(BaseDAO, IAnswerLogRepository):
    """答题记录表 CRUD 操作。"""

    def batch_insert(self, session_id: int,
                     entries: List[AnswerEntry],
                     question_ids: List[int]) -> None:
        """批量插入答题记录。question_ids 与 entries 一一对应。"""
        if not entries:
            return

        if len(question_ids) != len(entries):
            raise ValueError(
                f"question_ids 长度 ({len(question_ids)}) 与 "
                f"entries 长度 ({len(entries)}) 不一致"
            )

        rows = [
            (
                session_id,
                qid,
                entry.student_answer,
                entry.formula.get_answer(),
                1 if entry.is_correct else 0,
                0.0,
            )
            for qid, entry in zip(question_ids, entries)
        ]

        def _do():
            self._conn.executemany(
                "INSERT INTO answer_log (session_id, question_id, "
                "student_answer, correct_answer, is_correct, "
                "duration_seconds) VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )

        self._execute_in_transaction(_do)

    def find_by_session(self, session_id: int) -> List[Dict[str, Any]]:
        """按会话 id 查询所有答题记录。"""
        rows = self._conn.execute(
            "SELECT id, session_id, question_id, student_answer, "
            "correct_answer, is_correct, duration_seconds, created_at "
            "FROM answer_log WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def find_wrong_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        """查询某学生所有错题（is_correct=0），跨会话去重。"""
        rows = self._conn.execute(
            "SELECT DISTINCT "
            "q.operand_a, q.operator, q.operand_b, q.correct_answer "
            "FROM answer_log al "
            "JOIN practice_session ps ON al.session_id = ps.id "
            "JOIN question q ON al.question_id = q.id "
            "WHERE ps.student_name = ? COLLATE NOCASE "
            "AND al.is_correct = 0 "
            "ORDER BY q.operator, q.operand_a, q.operand_b",
            (student_name,),
        ).fetchall()
        return [dict(row) for row in rows]
