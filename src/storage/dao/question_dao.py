# src/storage/dao/question_dao.py
"""题目表数据访问对象。"""
from typing import Any, Dict, List
from src.models.formula import Formula
from src.interfaces.repository import IQuestionRepository
from src.storage.dao.base_dao import BaseDAO


class QuestionDAO(BaseDAO, IQuestionRepository):
    """题目表批量操作。"""

    def batch_insert(self, exercise_set_id: int,
                     formulas: List[Formula]) -> None:
        """批量插入题目，sort_order 按列表顺序从 0 开始编号。"""
        if not formulas:
            return

        rows = [
            (
                exercise_set_id,
                f.operand_a,
                f.operator,
                f.operand_b,
                f.get_answer(),
                i,
            )
            for i, f in enumerate(formulas)
        ]

        def _do():
            self._conn.executemany(
                "INSERT INTO question (exercise_set_id, operand_a, operator, "
                "operand_b, correct_answer, sort_order) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )

        self._execute_in_transaction(_do)

    def find_by_set_id(self, set_id: int) -> List[Dict[str, Any]]:
        """按习题集 id 查询所有题目，按 sort_order 升序。"""
        rows = self._conn.execute(
            "SELECT id, exercise_set_id, operand_a, operator, operand_b, "
            "correct_answer, sort_order FROM question "
            "WHERE exercise_set_id = ? ORDER BY sort_order",
            (set_id,),
        ).fetchall()
        return [dict(row) for row in rows]
