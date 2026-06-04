# tests/dao/conftest.py
"""DAO 测试共享夹具 — 内存数据库 + 预置数据。"""
import sqlite3
import pytest
from src.storage.db_initializer import initialize_database


@pytest.fixture
def memory_conn():
    """创建已初始化的内存数据库连接。"""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    initialize_database(conn)
    yield conn
    conn.close()


@pytest.fixture
def conn_with_data(memory_conn):
    """预置测试数据的数据库：
    - 学生: 小明(grade=二年级), 小红
    - 习题集: 10以内加法练习(10题)
    - 会话: 小明第1次(70分，错3题)、小明第2次(90分，错1题)
    """
    c = memory_conn

    # 学生
    c.execute("INSERT INTO student (name, grade) VALUES ('小明', '二年级')")
    c.execute("INSERT INTO student (name, grade) VALUES ('小红', '一年级')")

    # 习题集
    c.execute(
        "INSERT INTO exercise_set (name, problem_type) "
        "VALUES ('10以内加法练习', 'addition')"
    )
    set_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]

    # 10 道加法题
    questions = [
        (set_id, 3, '+', 5, 8, 0),
        (set_id, 2, '+', 6, 8, 1),
        (set_id, 7, '+', 1, 8, 2),
        (set_id, 4, '+', 4, 8, 3),
        (set_id, 1, '+', 9, 10, 4),
        (set_id, 5, '+', 3, 8, 5),
        (set_id, 6, '+', 2, 8, 6),
        (set_id, 0, '+', 8, 8, 7),
        (set_id, 8, '+', 0, 8, 8),
        (set_id, 2, '+', 2, 4, 9),
    ]
    c.executemany(
        "INSERT INTO question (exercise_set_id, operand_a, operator, "
        "operand_b, correct_answer, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
        questions,
    )
    question_ids = [
        row[0] for row in c.execute(
            "SELECT id FROM question WHERE exercise_set_id = ? ORDER BY sort_order",
            (set_id,)
        ).fetchall()
    ]

    # 小明第1次练习 (错3题: indices 0,3,6 -> 3+5, 4+4, 6+2)
    c.execute(
        "INSERT INTO practice_session (student_name, exercise_set_id, "
        "status, total_score, graded_at) "
        "VALUES ('小明', ?, 'graded', 70.0, '2026-06-01 10:30:00')",
        (set_id,)
    )
    s1_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]

    answers_s1 = [
        (s1_id, question_ids[0], 9, 8, 0, 5.2),   # 错: 3+5=8 答了9
        (s1_id, question_ids[1], 8, 8, 1, 3.1),   # 对
        (s1_id, question_ids[2], 8, 8, 1, 2.8),   # 对
        (s1_id, question_ids[3], 7, 8, 0, 6.0),   # 错: 4+4=8 答了7
        (s1_id, question_ids[4], 10, 10, 1, 2.0), # 对
        (s1_id, question_ids[5], 8, 8, 1, 1.5),   # 对
        (s1_id, question_ids[6], 9, 8, 0, 4.3),   # 错: 6+2=8 答了9
        (s1_id, question_ids[7], 8, 8, 1, 2.2),   # 对
        (s1_id, question_ids[8], 8, 8, 1, 1.8),   # 对
        (s1_id, question_ids[9], 4, 4, 1, 1.0),   # 对
    ]
    c.executemany(
        "INSERT INTO answer_log (session_id, question_id, student_answer, "
        "correct_answer, is_correct, duration_seconds) VALUES (?, ?, ?, ?, ?, ?)",
        answers_s1,
    )

    # 小明第2次练习 (错1题: index 6 -> 6+2, 与第一次重叠)
    c.execute(
        "INSERT INTO practice_session (student_name, exercise_set_id, "
        "status, total_score, graded_at) "
        "VALUES ('小明', ?, 'graded', 90.0, '2026-06-02 14:00:00')",
        (set_id,)
    )
    s2_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]

    answers_s2 = [
        (s2_id, question_ids[0], 8, 8, 1, 3.5),   # 对(上次错，这次对)
        (s2_id, question_ids[1], 8, 8, 1, 2.0),   # 对
        (s2_id, question_ids[2], 8, 8, 1, 1.5),   # 对
        (s2_id, question_ids[3], 8, 8, 1, 2.8),   # 对(上次错，这次对)
        (s2_id, question_ids[4], 10, 10, 1, 1.0), # 对
        (s2_id, question_ids[5], 8, 8, 1, 1.2),   # 对
        (s2_id, question_ids[6], 7, 8, 0, 5.0),   # 错(又错! 6+2=8 答了7)
        (s2_id, question_ids[7], 8, 8, 1, 1.8),   # 对
        (s2_id, question_ids[8], 8, 8, 1, 1.3),   # 对
        (s2_id, question_ids[9], 4, 4, 1, 0.8),   # 对
    ]
    c.executemany(
        "INSERT INTO answer_log (session_id, question_id, student_answer, "
        "correct_answer, is_correct, duration_seconds) VALUES (?, ?, ?, ?, ?, ?)",
        answers_s2,
    )

    c.commit()
    return memory_conn
