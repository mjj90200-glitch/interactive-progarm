# src/storage/db_initializer.py
"""数据库初始化器 — 程序启动时自动创建表与索引。"""
import sqlite3
from typing import List

DDL_STATEMENTS: List[str] = [
    # 学生表
    """CREATE TABLE IF NOT EXISTS student (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
        grade       TEXT    DEFAULT '',
        created_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
    )""",

    # 习题集表
    """CREATE TABLE IF NOT EXISTS exercise_set (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        name         TEXT    NOT NULL,
        problem_type TEXT    NOT NULL
            CHECK (problem_type IN ('addition', 'subtraction', 'mixed')),
        created_at   TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
    )""",

    # 单条题目表
    """CREATE TABLE IF NOT EXISTS question (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        exercise_set_id INTEGER NOT NULL
            REFERENCES exercise_set(id) ON DELETE CASCADE,
        operand_a       INTEGER NOT NULL
            CHECK (operand_a BETWEEN 0 AND 100),
        operator        TEXT    NOT NULL
            CHECK (operator IN ('+', '-')),
        operand_b       INTEGER NOT NULL
            CHECK (operand_b BETWEEN 0 AND 100),
        correct_answer  INTEGER NOT NULL,
        sort_order      INTEGER NOT NULL DEFAULT 0
    )""",

    # 练习会话表
    """CREATE TABLE IF NOT EXISTS practice_session (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        student_name    TEXT    NOT NULL COLLATE NOCASE,
        exercise_set_id INTEGER
            REFERENCES exercise_set(id) ON DELETE SET NULL,
        status          TEXT    NOT NULL DEFAULT 'pending'
            CHECK (status IN ('pending', 'graded')),
        total_score     REAL    DEFAULT 0.0,
        created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
        graded_at       TEXT
    )""",

    # 答题记录表
    """CREATE TABLE IF NOT EXISTS answer_log (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id       INTEGER NOT NULL
            REFERENCES practice_session(id) ON DELETE CASCADE,
        question_id      INTEGER NOT NULL
            REFERENCES question(id) ON DELETE CASCADE,
        student_answer   INTEGER NOT NULL,
        correct_answer   INTEGER NOT NULL,
        is_correct       INTEGER NOT NULL DEFAULT 0
            CHECK (is_correct IN (0, 1)),
        duration_seconds REAL    DEFAULT 0.0,
        created_at       TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
    )""",

    # 索引
    "CREATE INDEX IF NOT EXISTS idx_question_exercise_set ON question(exercise_set_id)",
    "CREATE INDEX IF NOT EXISTS idx_session_student ON practice_session(student_name)",
    "CREATE INDEX IF NOT EXISTS idx_session_created ON practice_session(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_answer_session ON answer_log(session_id)",
    "CREATE INDEX IF NOT EXISTS idx_answer_correct ON answer_log(is_correct)",
]


def initialize_database(conn: sqlite3.Connection) -> None:
    """在给定连接上执行所有 DDL 建表语句（幂等）。

    使用 CREATE IF NOT EXISTS 确保重复调用安全。

    Args:
        conn: 已打开的 sqlite3.Connection（需已启用 foreign_keys）

    Raises:
        sqlite3.OperationalError: 磁盘 I/O 错误或权限不足时抛出
    """
    cursor = conn.cursor()
    for stmt in DDL_STATEMENTS:
        cursor.execute(stmt)
    conn.commit()
