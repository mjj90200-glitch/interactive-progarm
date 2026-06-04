# src/interfaces/repository.py
"""数据访问层抽象接口 — 定义 DAO 必须实现的方法签名。"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from src.models.formula import Formula
from src.models.practice_record import AnswerEntry


class IStudentRepository(ABC):
    """学生数据访问接口。"""

    @abstractmethod
    def get_or_create(self, name: str, grade: str = "") -> Dict[str, Any]:
        """获取已有学生或创建新学生，返回学生记录字典。"""

    @abstractmethod
    def find_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """按姓名查找学生，不存在返回 None。"""


class IExerciseSetRepository(ABC):
    """习题集数据访问接口。"""

    @abstractmethod
    def insert(self, name: str, problem_type: str) -> int:
        """插入新习题集，返回自增 id。"""

    @abstractmethod
    def find_by_id(self, set_id: int) -> Optional[Dict[str, Any]]:
        """按 id 查询习题集。"""

    @abstractmethod
    def list_all(self) -> List[Dict[str, Any]]:
        """列出所有习题集。"""


class IQuestionRepository(ABC):
    """题目数据访问接口。"""

    @abstractmethod
    def batch_insert(self, exercise_set_id: int,
                     formulas: List[Formula]) -> None:
        """批量插入题目，sort_order 按列表顺序自动编号。"""

    @abstractmethod
    def find_by_set_id(self, set_id: int) -> List[Dict[str, Any]]:
        """按习题集 id 查询所有题目，按 sort_order 排序。"""


class ISessionRepository(ABC):
    """练习会话数据访问接口。"""

    @abstractmethod
    def insert(self, student_name: str,
               exercise_set_id: Optional[int] = None) -> int:
        """创建新会话（状态为 pending），返回自增 id。"""

    @abstractmethod
    def update_grade(self, session_id: int, total_score: float,
                     graded_at: str) -> None:
        """更新会话为已批改状态。"""

    @abstractmethod
    def find_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        """按学生姓名查询所有会话，按时间倒序。"""

    @abstractmethod
    def find_stats_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        """查询学生历次练习的成绩统计（含题数、正确数、得分）。"""


class IAnswerLogRepository(ABC):
    """答题记录数据访问接口。"""

    @abstractmethod
    def batch_insert(self, session_id: int,
                     entries: List[AnswerEntry],
                     question_ids: List[int]) -> None:
        """批量插入答题记录。question_ids 与 entries 一一对应。"""

    @abstractmethod
    def find_by_session(self, session_id: int) -> List[Dict[str, Any]]:
        """按会话 id 查询所有答题记录。"""

    @abstractmethod
    def find_wrong_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        """查询某学生所有错题（is_correct=0），跨会话去重，返回题目信息列表。"""
