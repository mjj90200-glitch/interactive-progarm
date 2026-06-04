# 实验八：应用数据库 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将口算练习系统从 CSV 文件存储升级到 SQLite 3 数据库，提供多学生数据管理和错题查询能力。

**Architecture:** 新增 `DatabaseConnection` 单例连接管理、`initialize_database` DDL 自动建表、`BaseDAO` 事务基类，以及 5 个表对应的 DAO 类（StudentDAO、ExerciseSetDAO、QuestionDAO、SessionDAO、AnswerLogDAO）。通过新增 `IAnswerLogRepository` 等抽象接口与现有 `IStorage` 接口共存。所有测试使用 `sqlite3.connect(":memory:")` 内存数据库隔离。

**Tech Stack:** Python 3.9+, sqlite3 标准库, pytest

---

## 文件结构

```
src/interfaces/
├── storage.py              (现有，不动)
└── repository.py           (新建：IStudentRepository 等抽象接口)

src/storage/
├── __init__.py             (修改：增加新模块导出)
├── csv_storage.py          (现有，不动)
├── db_connection.py        (新建：单例连接管理，WAL+外键配置)
├── db_initializer.py       (新建：DDL 自动建表)
└── dao/
    ├── __init__.py          (新建)
    ├── base_dao.py          (新建：事务包装基类 + DataAccessException)
    ├── student_dao.py       (新建)
    ├── exercise_set_dao.py  (新建)
    ├── question_dao.py      (新建)
    ├── session_dao.py       (新建)
    └── answer_log_dao.py    (新建)

tests/
├── test_db_connection.py   (新建)
├── test_db_initializer.py  (新建)
└── dao/
    ├── __init__.py          (新建)
    ├── conftest.py          (新建：内存数据库 + 预置数据夹具)
    ├── test_student_dao.py
    ├── test_exercise_set_dao.py
    ├── test_question_dao.py
    ├── test_session_dao.py
    └── test_answer_log_dao.py
```

---

### Task 1: Repository 抽象接口

**Files:**
- Create: `src/interfaces/repository.py`

- [ ] **Step 1: 创建接口文件**

```python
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
```

- [ ] **Step 2: 验证文件语法正确**

Run: `python -c "import sys; sys.path.insert(0, '.'); from src.interfaces.repository import IStudentRepository, IExerciseSetRepository, IQuestionRepository, ISessionRepository, IAnswerLogRepository; print('OK')"`

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add src/interfaces/repository.py
git commit -m "feat: add Repository abstract interfaces for database layer"
```

---

### Task 2: 数据库连接管理器

**Files:**
- Create: `src/storage/db_connection.py`
- Create: `tests/test_db_connection.py`

- [ ] **Step 1: 编写连接管理器测试**

```python
# tests/test_db_connection.py
"""数据库连接管理器单元测试。"""
import sqlite3
import pytest
from src.storage.db_connection import DatabaseConnection, get_connection, reset_connection


class TestDatabaseConnection:
    """测试 DatabaseConnection 单例行为与连接配置。"""

    def test_singleton_same_instance(self):
        """两次 get_connection 返回同一连接对象。"""
        conn1 = get_connection(":memory:")
        conn2 = get_connection(":memory:")
        assert conn1 is conn2

    def test_foreign_keys_enabled(self):
        """连接应启用外键约束。"""
        conn = get_connection(":memory:")
        cursor = conn.execute("PRAGMA foreign_keys")
        assert cursor.fetchone()[0] == 1

    def test_wal_mode(self):
        """文件数据库应使用 WAL 日志模式。"""
        import tempfile, os
        tmp = os.path.join(tempfile.gettempdir(), "test_wal.db")
        try:
            conn = get_connection(tmp)
            cursor = conn.execute("PRAGMA journal_mode")
            mode = cursor.fetchone()[0].upper()
            assert mode == "WAL"
        finally:
            reset_connection()
            if os.path.exists(tmp):
                os.remove(tmp)
            if os.path.exists(tmp + "-wal"):
                os.remove(tmp + "-wal")
            if os.path.exists(tmp + "-shm"):
                os.remove(tmp + "-shm")

    def test_connection_is_sqlite3_connection(self):
        """返回的是 sqlite3.Connection 类型。"""
        conn = get_connection(":memory:")
        assert isinstance(conn, sqlite3.Connection)

    def test_row_factory_is_dict(self):
        """row_factory 应设为 sqlite3.Row 以便字典访问。"""
        conn = get_connection(":memory:")
        conn.execute("CREATE TABLE _t (a INT)")
        conn.execute("INSERT INTO _t VALUES (1)")
        row = conn.execute("SELECT a FROM _t").fetchone()
        assert row["a"] == 1
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_db_connection.py -v`
Expected: FAIL — `ModuleNotFoundError` or `ImportError`

- [ ] **Step 3: 实现 DatabaseConnection**

```python
# src/storage/db_connection.py
"""数据库连接管理器 — 单例模式，配置 WAL 模式与外键约束。"""
import os
import sqlite3
import threading
from typing import Dict


class DatabaseConnection:
    """SQLite 连接的单例管理器。

    特性:
      - 内存数据库 (':memory:') 不支持 WAL，自动回退
      - 文件数据库自动启用 WAL 日志模式以提升并发读性能
      - row_factory 设为 sqlite3.Row 以支持字典式列访问
      - 线程安全（通过 threading.Lock）
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._connection: sqlite3.Connection | None = None
        self._lock = threading.Lock()

    def get_connection(self) -> sqlite3.Connection:
        """获取或创建数据库连接（线程安全）。"""
        if self._connection is not None:
            return self._connection

        with self._lock:
            if self._connection is not None:
                return self._connection

            # 确保数据目录存在（仅文件数据库需要）
            is_memory = db_path == ":memory:"
            if not is_memory:
                db_dir = os.path.dirname(self._db_path)
                if db_dir:
                    os.makedirs(db_dir, exist_ok=True)

            self._connection = sqlite3.connect(
                self._db_path,
                check_same_thread=False,
            )
            self._connection.row_factory = sqlite3.Row
            self._connection.execute("PRAGMA foreign_keys = ON")

            if not is_memory:
                self._connection.execute("PRAGMA journal_mode = WAL")

            return self._connection

    def close(self) -> None:
        """关闭数据库连接。"""
        if self._connection is not None:
            self._connection.close()
            self._connection = None


# 模块级单例注册表（按 db_path 区分）
_instances: Dict[str, DatabaseConnection] = {}
_instances_lock = threading.Lock()


def get_connection(db_path: str = "data/calculation_study.db") -> sqlite3.Connection:
    """获取数据库连接（模块级便捷函数）。

    Args:
        db_path: 数据库文件路径，默认 'data/calculation_study.db'。
                 传入 ':memory:' 使用内存数据库（用于测试）。

    Returns:
        sqlite3.Connection 实例，已配置 PRAGMA foreign_keys=ON 和 WAL 模式。
    """
    with _instances_lock:
        if db_path not in _instances:
            _instances[db_path] = DatabaseConnection(db_path)
        return _instances[db_path].get_connection()


def reset_connection(db_path: str = "") -> None:
    """重置连接（主要用于测试清理）。

    Args:
        db_path: 要重置的数据库路径。空字符串表示重置所有。
    """
    global _instances
    with _instances_lock:
        if db_path:
            if db_path in _instances:
                _instances[db_path].close()
                del _instances[db_path]
        else:
            for instance in _instances.values():
                instance.close()
            _instances.clear()
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_db_connection.py -v`
Expected: 4 PASS

- [ ] **Step 5: Commit**

```bash
git add src/storage/db_connection.py tests/test_db_connection.py
git commit -m "feat: add DatabaseConnection singleton with WAL and foreign key config"
```

---

### Task 3: 数据库初始化器（DDL 建表）

**Files:**
- Create: `src/storage/db_initializer.py`
- Create: `tests/test_db_initializer.py`

- [ ] **Step 1: 编写初始化器测试**

```python
# tests/test_db_initializer.py
"""数据库初始化器单元测试。"""
import sqlite3
import pytest
from src.storage.db_initializer import initialize_database, DDL_STATEMENTS


class TestDatabaseInitializer:
    """测试 DDL 自动建表逻辑。"""

    @pytest.fixture
    def memory_conn(self):
        """内存数据库连接，每次测试独立。"""
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.close()

    def test_all_tables_created(self, memory_conn):
        """初始化后应有 5 张核心表。"""
        initialize_database(memory_conn)
        tables = memory_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = {row["name"] for row in tables}
        assert table_names == {
            "student", "exercise_set", "question",
            "practice_session", "answer_log",
        }

    def test_idempotent_initialization(self, memory_conn):
        """重复调用 initialize_database 不报错。"""
        initialize_database(memory_conn)
        initialize_database(memory_conn)  # 不应抛出异常
        tables = memory_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        assert len(tables) == 5

    def test_indexes_created(self, memory_conn):
        """核心索引应被创建。"""
        initialize_database(memory_conn)
        indexes = memory_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' ORDER BY name"
        ).fetchall()
        index_names = {row["name"] for row in indexes}
        expected = {
            "idx_question_exercise_set",
            "idx_session_student",
            "idx_session_created",
            "idx_answer_session",
            "idx_answer_correct",
        }
        assert expected.issubset(index_names)

    def test_check_constraint_enforced(self, memory_conn):
        """CHECK 约束应生效。"""
        initialize_database(memory_conn)
        with pytest.raises(sqlite3.IntegrityError):
            memory_conn.execute(
                "INSERT INTO question (exercise_set_id, operand_a, operator, "
                "operand_b, correct_answer) VALUES (1, 200, '+', 10, 210)"
            )

    def test_foreign_key_cascade(self, memory_conn):
        """级联删除应生效：删除习题集时关联题目自动删除。"""
        initialize_database(memory_conn)
        memory_conn.execute(
            "INSERT INTO exercise_set (name, problem_type) VALUES ('test', 'addition')"
        )
        set_id = memory_conn.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]
        memory_conn.execute(
            "INSERT INTO question (exercise_set_id, operand_a, operator, "
            "operand_b, correct_answer) VALUES (?, 1, '+', 2, 3)", (set_id,)
        )
        # 删除习题集
        memory_conn.execute("DELETE FROM exercise_set WHERE id = ?", (set_id,))
        # 验证题目也被删除
        remaining = memory_conn.execute(
            "SELECT COUNT(*) FROM question WHERE exercise_set_id = ?", (set_id,)
        ).fetchone()[0]
        assert remaining == 0
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_db_initializer.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 initialize_database**

```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_db_initializer.py -v`
Expected: 5 PASS

- [ ] **Step 5: Commit**

```bash
git add src/storage/db_initializer.py tests/test_db_initializer.py
git commit -m "feat: add database initializer with DDL for 5 tables and indexes"
```

---

### Task 4: BaseDAO 基类与异常定义

**Files:**
- Create: `src/storage/dao/__init__.py`
- Create: `src/storage/dao/base_dao.py`

- [ ] **Step 1: 实现 BaseDAO 和 DataAccessException**

```python
# src/storage/dao/base_dao.py
"""DAO 基类 — 提供事务包装与统一异常处理。"""
import sqlite3
from typing import Callable, TypeVar

T = TypeVar("T")


class DataAccessException(Exception):
    """数据访问层统一异常，包装 sqlite3.Error 为业务异常。"""

    def __init__(self, message: str, cause: Exception | None = None) -> None:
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
```

```python
# src/storage/dao/__init__.py
"""DAO 层 — 每个数据库表对应一个 DAO 类。"""
from src.storage.dao.base_dao import BaseDAO, DataAccessException

__all__ = ["BaseDAO", "DataAccessException"]
```

- [ ] **Step 2: 验证可导入**

Run: `python -c "import sys; sys.path.insert(0, '.'); from src.storage.dao.base_dao import BaseDAO, DataAccessException; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add src/storage/dao/__init__.py src/storage/dao/base_dao.py
git commit -m "feat: add BaseDAO with transaction wrapper and DataAccessException"
```

---

### Task 5: StudentDAO — 学生数据访问

**Files:**
- Create: `src/storage/dao/student_dao.py`
- Create: `tests/dao/__init__.py`
- Create: `tests/dao/conftest.py`
- Create: `tests/dao/test_student_dao.py`

- [ ] **Step 1: 编写测试 conftest.py**

```python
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
    - 习题集: 加法练习(10题)
    - 会话: 小明第1次(70分，错3题)、小明第2次(90分，错1题，与第1次部分重叠)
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

    # 小明第1次练习 (错3题: indices 0,3,6 → 3+5, 4+4, 6+2)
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

    # 小明第2次练习 (错1题: index 6 → 6+2, 与第一次重叠)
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
```

- [ ] **Step 2: 编写 StudentDAO 测试**

```python
# tests/dao/test_student_dao.py
"""StudentDAO 单元测试。"""
import pytest
from src.storage.dao.student_dao import StudentDAO
from src.storage.dao.base_dao import DataAccessException


class TestStudentDAO:
    """测试学生数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return StudentDAO(memory_conn)

    def test_get_or_create_new(self, dao):
        """新学生应被创建并返回含 id 的记录。"""
        result = dao.get_or_create("小刚", "三年级")
        assert result["name"] == "小刚"
        assert result["grade"] == "三年级"
        assert result["id"] > 0
        assert result["created_at"] is not None

    def test_get_or_create_existing(self, dao):
        """已存在学生应返回原记录（不重复插入）。"""
        r1 = dao.get_or_create("小明", "二年级")
        r2 = dao.get_or_create("小明", "二年级")
        assert r1["id"] == r2["id"]
        assert r1["name"] == r2["name"]

    def test_find_by_name_exists(self, dao):
        """按姓名查找已存在学生（需先通过 conftest 的 conn_with_data）。"""
        # 先创建
        dao.get_or_create("小明")
        result = dao.find_by_name("小明")
        assert result is not None
        assert result["name"] == "小明"

    def test_find_by_name_not_exists(self, dao):
        """不存在的学生返回 None。"""
        result = dao.find_by_name("不存在的人")
        assert result is None

    def test_name_case_insensitive(self, dao):
        """COLLATE NOCASE: 不区分大小写。"""
        dao.get_or_create("XiaoMing")
        result = dao.find_by_name("xiaoming")
        assert result is not None
        assert result["name"] == "XiaoMing"

    def test_duplicate_name_is_safe(self, dao):
        """重复插入同名返回已有记录，不抛异常。"""
        r1 = dao.get_or_create("小花")
        r2 = dao.get_or_create("小花")
        assert r1["id"] == r2["id"]
```

- [ ] **Step 3: 运行测试确认失败**

Run: `pytest tests/dao/test_student_dao.py -v`
Expected: FAIL — `ModuleNotFoundError` for student_dao

- [ ] **Step 4: 实现 StudentDAO**

```python
# src/storage/dao/student_dao.py
"""学生表数据访问对象。"""
import sqlite3
from typing import Any, Dict, Optional
from src.interfaces.repository import IStudentRepository
from src.storage.dao.base_dao import BaseDAO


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
```

- [ ] **Step 5: 运行测试确认通过**

Run: `pytest tests/dao/test_student_dao.py -v`
Expected: 6 PASS

- [ ] **Step 6: Commit**

```bash
git add src/storage/dao/student_dao.py tests/dao/__init__.py tests/dao/conftest.py tests/dao/test_student_dao.py
git commit -m "feat: add StudentDAO with get_or_create and case-insensitive lookup"
```

---

### Task 6: ExerciseSetDAO — 习题集数据访问

**Files:**
- Create: `src/storage/dao/exercise_set_dao.py`
- Create: `tests/dao/test_exercise_set_dao.py`

- [ ] **Step 1: 编写测试**

```python
# tests/dao/test_exercise_set_dao.py
"""ExerciseSetDAO 单元测试。"""
import pytest
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.base_dao import DataAccessException


class TestExerciseSetDAO:
    """测试习题集数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    def test_insert_and_find_by_id(self, dao):
        """插入习题集后可按键查询。"""
        set_id = dao.insert("10以内加法", "addition")
        assert set_id > 0

        result = dao.find_by_id(set_id)
        assert result is not None
        assert result["name"] == "10以内加法"
        assert result["problem_type"] == "addition"
        assert result["created_at"] is not None

    def test_list_all(self, dao):
        """list_all 返回所有习题集。"""
        dao.insert("习题集A", "addition")
        dao.insert("习题集B", "subtraction")
        dao.insert("习题集C", "mixed")

        all_sets = dao.list_all()
        assert len(all_sets) == 3
        names = {s["name"] for s in all_sets}
        assert names == {"习题集A", "习题集B", "习题集C"}

    def test_find_by_id_not_exists(self, dao):
        """不存在的 id 返回 None。"""
        result = dao.find_by_id(99999)
        assert result is None

    def test_invalid_problem_type_raises(self, dao):
        """CHECK 约束拒绝非法 problem_type。"""
        with pytest.raises(DataAccessException, match="完整性约束"):
            dao.insert("坏数据", "multiplication")

    def test_insert_empty_name_raises(self, dao):
        """NOT NULL 约束拒绝空名（实际由 NOT NULL 触发 IntegrityError）。"""
        with pytest.raises(DataAccessException):
            dao.insert("", "addition")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/dao/test_exercise_set_dao.py -v`
Expected: FAIL — `ModuleNotFoundError` for exercise_set_dao

- [ ] **Step 3: 实现 ExerciseSetDAO**

```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/dao/test_exercise_set_dao.py -v`
Expected: 5 PASS

- [ ] **Step 5: Commit**

```bash
git add src/storage/dao/exercise_set_dao.py tests/dao/test_exercise_set_dao.py
git commit -m "feat: add ExerciseSetDAO with insert, find_by_id, and list_all"
```

---

### Task 7: QuestionDAO — 题目批量插入与查询

**Files:**
- Create: `src/storage/dao/question_dao.py`
- Create: `tests/dao/test_question_dao.py`

- [ ] **Step 1: 编写测试**

```python
# tests/dao/test_question_dao.py
"""QuestionDAO 单元测试。"""
import pytest
from src.models.formula import Formula
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO


class TestQuestionDAO:
    """测试题目数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    def test_batch_insert_and_find_by_set_id(self, dao, set_dao):
        """批量插入题目后可按习题集 id 查询。"""
        set_id = set_dao.insert("加法测试", "addition")
        formulas = [
            Formula(3, 5, "+"),
            Formula(7, 2, "+"),
            Formula(1, 9, "+"),
        ]
        dao.batch_insert(set_id, formulas)

        results = dao.find_by_set_id(set_id)
        assert len(results) == 3
        assert results[0]["sort_order"] == 0
        assert results[0]["operand_a"] == 3
        assert results[0]["correct_answer"] == 8
        assert results[1]["sort_order"] == 1
        assert results[2]["sort_order"] == 2

    def test_find_by_set_id_orders_correctly(self, dao, set_dao):
        """查询结果应按 sort_order 升序。"""
        set_id = set_dao.insert("排序测试", "mixed")
        formulas = [Formula(10, 5, "-"), Formula(1, 1, "+"), Formula(8, 3, "-")]
        dao.batch_insert(set_id, formulas)

        results = dao.find_by_set_id(set_id)
        orders = [r["sort_order"] for r in results]
        assert orders == [0, 1, 2]

    def test_find_by_empty_set(self, dao):
        """查询不存在的习题集返回空列表。"""
        results = dao.find_by_set_id(99999)
        assert results == []

    def test_batch_insert_empty_list(self, dao, set_dao):
        """空列表插入不报错。"""
        set_id = set_dao.insert("空测试", "addition")
        dao.batch_insert(set_id, [])
        results = dao.find_by_set_id(set_id)
        assert results == []
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/dao/test_question_dao.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 QuestionDAO**

```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/dao/test_question_dao.py -v`
Expected: 4 PASS

- [ ] **Step 5: Commit**

```bash
git add src/storage/dao/question_dao.py tests/dao/test_question_dao.py
git commit -m "feat: add QuestionDAO with batch_insert and find_by_set_id"
```

---

### Task 8: SessionDAO — 练习会话管理

**Files:**
- Create: `src/storage/dao/session_dao.py`
- Create: `tests/dao/test_session_dao.py`

- [ ] **Step 1: 编写测试**

```python
# tests/dao/test_session_dao.py
"""SessionDAO 单元测试。"""
import pytest
from src.storage.dao.session_dao import SessionDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.answer_log_dao import AnswerLogDAO
from src.models.formula import Formula
from src.models.practice_record import AnswerEntry


class TestSessionDAO:
    """测试练习会话数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return SessionDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    @pytest.fixture
    def question_dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def answer_dao(self, memory_conn):
        return AnswerLogDAO(memory_conn)

    def test_insert_and_update_grade(self, dao, set_dao):
        """创建会话 → 默认 status='pending' → 批改后变为 'graded'。"""
        set_id = set_dao.insert("测试习题", "addition")
        session_id = dao.insert("小明", set_id)

        # 验证初始状态
        row = dao._conn.execute(
            "SELECT status, total_score FROM practice_session WHERE id = ?",
            (session_id,)
        ).fetchone()
        assert row["status"] == "pending"
        assert row["total_score"] == 0.0

        # 批改
        dao.update_grade(session_id, 85.5, "2026-06-04 15:00:00")
        updated = dao._conn.execute(
            "SELECT status, total_score, graded_at FROM practice_session "
            "WHERE id = ?",
            (session_id,)
        ).fetchone()
        assert updated["status"] == "graded"
        assert updated["total_score"] == 85.5
        assert updated["graded_at"] == "2026-06-04 15:00:00"

    def test_find_by_student(self, dao, set_dao):
        """按学生姓名查询多个会话，按时间倒序。"""
        set_id = set_dao.insert("测试", "addition")
        s1 = dao.insert("小明", set_id)
        s2 = dao.insert("小明", set_id)

        sessions = dao.find_by_student("小明")
        assert len(sessions) == 2
        # 倒序：s2 先于 s1
        assert sessions[0]["id"] == s2
        assert sessions[1]["id"] == s1

    def test_find_stats_by_student(self, dao, set_dao, question_dao, answer_dao):
        """成绩统计应包含题数、正确数、得分。"""
        set_id = set_dao.insert("统计测试", "addition")
        formulas = [Formula(1, 2, "+"), Formula(3, 4, "+"), Formula(5, 1, "-")]
        question_dao.batch_insert(set_id, formulas)
        q_ids = [r["id"] for r in question_dao.find_by_set_id(set_id)]

        # 创建已批改会话
        session_id = dao.insert("小明", set_id)
        dao.update_grade(session_id, 66.7, "2026-06-04 12:00:00")

        entries = [
            AnswerEntry(index=0, formula=formulas[0], student_answer=3, correct_answer=3, is_correct=True),
            AnswerEntry(index=1, formula=formulas[1], student_answer=7, correct_answer=7, is_correct=True),
            AnswerEntry(index=2, formula=formulas[2], student_answer=0, correct_answer=4, is_correct=False),
        ]
        answer_dao.batch_insert(session_id, entries, q_ids)

        stats = dao.find_stats_by_student("小明")
        assert len(stats) == 1
        assert stats[0]["total_questions"] == 3
        assert stats[0]["correct_count"] == 2
        assert stats[0]["total_score"] == 66.7

    def test_find_by_student_no_records(self, dao):
        """无记录学生返回空列表。"""
        sessions = dao.find_by_student("不存在的人")
        assert sessions == []

    def test_insert_without_exercise_set(self, dao):
        """exercise_set_id 可为 None。"""
        session_id = dao.insert("匿名学生")
        assert session_id > 0
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/dao/test_session_dao.py -v`
Expected: FAIL — `ModuleNotFoundError` for session_dao or answer_log_dao

- [ ] **Step 3: 实现 SessionDAO**

```python
# src/storage/dao/session_dao.py
"""练习会话表数据访问对象。"""
from typing import Any, Dict, List, Optional
from src.interfaces.repository import ISessionRepository
from src.storage.dao.base_dao import BaseDAO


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
            self._conn.execute(
                "UPDATE practice_session "
                "SET status = 'graded', total_score = ?, graded_at = ? "
                "WHERE id = ?",
                (total_score, graded_at, session_id),
            )

        self._execute_in_transaction(_do)

    def find_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        """按学生姓名查询所有会话，按创建时间倒序。"""
        rows = self._conn.execute(
            "SELECT id, student_name, exercise_set_id, status, total_score, "
            "created_at, graded_at FROM practice_session "
            "WHERE student_name = ? COLLATE NOCASE "
            "ORDER BY created_at DESC",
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
```

- [ ] **Step 4: 先创建 AnswerLogDAO 空壳（供 import 使用）**

```python
# src/storage/dao/answer_log_dao.py (临时骨架，Task 9 会覆盖)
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
        rows = [
            (
                session_id,
                qid,
                entry.student_answer,
                entry.correct_answer or entry.formula.get_answer(),
                1 if entry.is_correct else 0,
                0.0,
            )
            for qid, entry in zip(question_ids, entries)
        ]
        if rows:
            def _do():
                self._conn.executemany(
                    "INSERT INTO answer_log (session_id, question_id, "
                    "student_answer, correct_answer, is_correct, "
                    "duration_seconds) VALUES (?, ?, ?, ?, ?, ?)",
                    rows,
                )
            self._execute_in_transaction(_do)

    def find_by_session(self, session_id: int) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM answer_log WHERE session_id = ? "
            "ORDER BY id", (session_id,)
        ).fetchall()
        return [dict(row) for row in rows]

    def find_wrong_by_student(self, student_name: str) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT DISTINCT q.id, q.operand_a, q.operator, q.operand_b, "
            "q.correct_answer "
            "FROM answer_log al "
            "JOIN practice_session ps ON al.session_id = ps.id "
            "JOIN question q ON al.question_id = q.id "
            "WHERE ps.student_name = ? COLLATE NOCASE "
            "AND al.is_correct = 0 "
            "ORDER BY q.operator, q.operand_a, q.operand_b",
            (student_name,),
        ).fetchall()
        return [dict(row) for row in rows]
```

- [ ] **Step 5: 运行测试确认通过**

Run: `pytest tests/dao/test_session_dao.py -v`
Expected: PASS (6 tests)

- [ ] **Step 6: Commit**

```bash
git add src/storage/dao/session_dao.py src/storage/dao/answer_log_dao.py tests/dao/test_session_dao.py
git commit -m "feat: add SessionDAO with insert, update_grade, and student statistics"
```

---

### Task 9: AnswerLogDAO — 答题记录与错题查询（核心）

**Files:**
- Modify: `src/storage/dao/answer_log_dao.py` （完善实现）
- Create: `tests/dao/test_answer_log_dao.py`

- [ ] **Step 1: 编写 AnswerLogDAO 完整测试**

```python
# tests/dao/test_answer_log_dao.py
"""AnswerLogDAO 单元测试 — 错题查询是核心功能。"""
import pytest
from src.models.formula import Formula
from src.models.practice_record import AnswerEntry
from src.storage.dao.answer_log_dao import AnswerLogDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.session_dao import SessionDAO


class TestAnswerLogDAO:
    """测试答题记录数据访问对象。"""

    @pytest.fixture
    def dao(self, memory_conn):
        return AnswerLogDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    @pytest.fixture
    def question_dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def session_dao(self, memory_conn):
        return SessionDAO(memory_conn)

    def _setup_session_with_entries(
        self, set_dao, question_dao, session_dao, dao,
        student_name, formulas, answers,
    ):
        """辅助方法：创建习题集→题目→会话→答题记录。"""
        set_id = set_dao.insert(f"{student_name}测试", "mixed")
        question_dao.batch_insert(set_id, formulas)
        q_ids = [r["id"] for r in question_dao.find_by_set_id(set_id)]

        session_id = session_dao.insert(student_name, set_id)
        session_dao.update_grade(session_id, 0.0, "2026-06-04 12:00:00")

        entries = []
        for i, (formula, ans) in enumerate(zip(formulas, answers)):
            correct = formula.get_answer()
            entries.append(AnswerEntry(
                index=i, formula=formula,
                student_answer=ans,
                correct_answer=correct,
                is_correct=(ans == correct),
            ))

        dao.batch_insert(session_id, entries, q_ids)
        return session_id, set_id, q_ids

    def test_find_wrong_by_student(self, set_dao, question_dao, session_dao, dao):
        """核心测试：查询某学生所有错题，去重。"""
        formulas = [
            Formula(3, 5, "+"),   # 8
            Formula(7, 2, "+"),   # 9
            Formula(4, 4, "+"),   # 8
            Formula(10, 3, "-"),  # 7
        ]
        answers_s1 = [9, 9, 7, 7]  # 错 3+5, 4+4, (7+2对, 10-3对)
        self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "小明", formulas, answers_s1,
        )

        # 第二次也错 3+5 和 4+4（与第一次重叠，应去重）
        answers_s2 = [9, 9, 7, 2]  # 错 3+5, 4+4, 10-3
        self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "小明", formulas, answers_s2,
        )

        wrong = dao.find_wrong_by_student("小明")
        # 唯一错题: 3+5, 4+4, 10-3（去重后3题）
        assert len(wrong) == 3
        wrong_keys = {(r["operand_a"], r["operator"], r["operand_b"])
                       for r in wrong}
        assert (3, "+", 5) in wrong_keys
        assert (4, "+", 4) in wrong_keys
        assert (10, "-", 3) in wrong_keys

    def test_find_wrong_empty_result(self, dao):
        """全对的学生错题查询返回空列表。"""
        wrong = dao.find_wrong_by_student("全对学霸")
        assert wrong == []

    def test_find_wrong_case_insensitive(self, set_dao, question_dao,
                                          session_dao, dao):
        """姓名大小写不敏感。"""
        formulas = [Formula(1, 1, "+")]
        self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "XiaoMing", formulas, [2],  # 答错
        )
        wrong_lower = dao.find_wrong_by_student("xiaoming")
        assert len(wrong_lower) == 1

    def test_find_by_session(self, set_dao, question_dao, session_dao, dao):
        """按会话 id 查询所有答题记录。"""
        formulas = [Formula(2, 3, "+"), Formula(5, 1, "-")]
        sid, _, _ = self._setup_session_with_entries(
            set_dao, question_dao, session_dao, dao,
            "小红", formulas, [5, 4],
        )
        entries = dao.find_by_session(sid)
        assert len(entries) == 2
        assert entries[0]["student_answer"] == 5
        assert entries[1]["student_answer"] == 4
```

- [ ] **Step 2: 运行测试**

Run: `pytest tests/dao/test_answer_log_dao.py -v`
Expected: PASS (since skeleton already exists, tests should pass if logic is correct)

- [ ] **Step 3: 如需要，修复 AnswerLogDAO 并将其完善**

```python
# src/storage/dao/answer_log_dao.py (完整版)
"""答题记录表数据访问对象 — 错题查询是核心功能。"""
from typing import Any, Dict, List
from src.models.practice_record import AnswerEntry
from src.interfaces.repository import IAnswerLogRepository
from src.storage.dao.base_dao import BaseDAO


class AnswerLogDAO(BaseDAO, IAnswerLogRepository):
    """答题记录表 CRUD + 错题查询。"""

    def batch_insert(self, session_id: int,
                     entries: List[AnswerEntry],
                     question_ids: List[int]) -> None:
        """批量插入答题记录。question_ids 与 entries 一一对应。"""
        if not entries:
            return

        rows = [
            (
                session_id,
                qid,
                entry.student_answer,
                entry.correct_answer if entry.correct_answer
                else entry.formula.get_answer(),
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
        """查询某学生所有错题（is_correct=0），跨会话去重。

        返回按 operator, operand_a, operand_b 排序的题目信息列表。
        这是家长/老师"错题重做"功能的核心查询。
        """
        rows = self._conn.execute(
            "SELECT DISTINCT "
            "q.id, q.operand_a, q.operator, q.operand_b, q.correct_answer "
            "FROM answer_log al "
            "JOIN practice_session ps ON al.session_id = ps.id "
            "JOIN question q ON al.question_id = q.id "
            "WHERE ps.student_name = ? COLLATE NOCASE "
            "AND al.is_correct = 0 "
            "ORDER BY q.operator, q.operand_a, q.operand_b",
            (student_name,),
        ).fetchall()
        return [dict(row) for row in rows]
```

- [ ] **Step 4: 运行所有 DAO 测试确认通过**

Run: `pytest tests/dao/ -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add src/storage/dao/answer_log_dao.py tests/dao/test_answer_log_dao.py
git commit -m "feat: add AnswerLogDAO with cross-session wrong-answer query"
```

---

### Task 10: 异常处理集成测试

**Files:**
- Create: `tests/dao/test_exception_handling.py`

- [ ] **Step 1: 编写异常处理测试**

```python
# tests/dao/test_exception_handling.py
"""异常处理与防御性编程集成测试。"""
import sqlite3
import pytest
from src.storage.dao.base_dao import DataAccessException
from src.storage.dao.student_dao import StudentDAO
from src.storage.dao.exercise_set_dao import ExerciseSetDAO
from src.storage.dao.question_dao import QuestionDAO
from src.storage.dao.session_dao import SessionDAO
from src.storage.dao.answer_log_dao import AnswerLogDAO
from src.models.formula import Formula
from src.models.practice_record import AnswerEntry


class TestExceptionHandling:
    """测试 DAO 层的容错与恢复能力。"""

    @pytest.fixture
    def student_dao(self, memory_conn):
        return StudentDAO(memory_conn)

    @pytest.fixture
    def set_dao(self, memory_conn):
        return ExerciseSetDAO(memory_conn)

    @pytest.fixture
    def question_dao(self, memory_conn):
        return QuestionDAO(memory_conn)

    @pytest.fixture
    def session_dao(self, memory_conn):
        return SessionDAO(memory_conn)

    @pytest.fixture
    def answer_dao(self, memory_conn):
        return AnswerLogDAO(memory_conn)

    # ---- UNIQUE 约束 ----

    def test_duplicate_student_is_safe(self, student_dao):
        """重复学生名不崩溃，返回已有记录。"""
        r1 = student_dao.get_or_create("小明")
        r2 = student_dao.get_or_create("小明")  # 不应抛异常
        assert r1["id"] == r2["id"]

    # ---- CHECK 约束 ----

    def test_invalid_problem_type_raises(self, set_dao):
        """非法 problem_type 被 CHECK 约束拦截。"""
        with pytest.raises(DataAccessException, match="完整性约束"):
            set_dao.insert("坏习题集", "multiplication")

    def test_invalid_question_operand_raises(self, question_dao, set_dao):
        """操作数超出范围被 CHECK 约束拦截。"""
        set_id = set_dao.insert("测试", "addition")

        class BadFormula:
            operand_a = 200
            operator = "+"
            operand_b = 50
            @staticmethod
            def get_answer():
                return 250

        with pytest.raises(DataAccessException, match="完整性约束"):
            question_dao.batch_insert(set_id, [BadFormula()])

    # ---- FOREIGN KEY 约束 ----

    def test_foreign_key_violation_answer_log(self, answer_dao):
        """插入答题记录时引用不存在的 session 被拒绝。"""
        entries = [AnswerEntry(
            index=0,
            formula=Formula(1, 2, "+"),
            student_answer=3,
            correct_answer=3,
            is_correct=True,
        )]
        with pytest.raises(DataAccessException):
            answer_dao.batch_insert(99999, entries, [99999])

    # ---- 事务原子性 ----

    def test_batch_insert_atomic(self, question_dao, set_dao):
        """批量插入中如果一条失败，整体回滚。"""
        set_id = set_dao.insert("原子性测试", "addition")

        bad_formulas = [
            Formula(1, 2, "+"),    # 正常
            Formula(3, 4, "+"),    # 正常
        ]

        class BadOne:
            operand_a = 300
            operator = "+"
            operand_b = 50
            @staticmethod
            def get_answer():
                return 350

        try:
            question_dao.batch_insert(set_id, [Formula(1, 2, "+"), BadOne(), Formula(3, 4, "+")])
        except DataAccessException:
            pass

        # 事务回滚 → 一条都没插入
        remaining = question_dao.find_by_set_id(set_id)
        assert len(remaining) == 0

    # ---- 空数据安全 ----

    def test_empty_batch_insert_no_error(self, question_dao, set_dao):
        """空列表批量插入不抛异常。"""
        set_id = set_dao.insert("空", "addition")
        question_dao.batch_insert(set_id, [])  # 不应报错

    def test_find_wrong_empty_db(self, answer_dao):
        """空数据库错题查询返回空列表。"""
        result = answer_dao.find_wrong_by_student("任何人")
        assert result == []
```

- [ ] **Step 2: 运行测试**

Run: `pytest tests/dao/test_exception_handling.py -v`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add tests/dao/test_exception_handling.py
git commit -m "test: add exception handling integration tests for all DAOs"
```

---

### Task 11: 更新模块导出与集成衔接

**Files:**
- Modify: `src/storage/__init__.py`

- [ ] **Step 1: 更新 storage 包导出**

```python
# src/storage/__init__.py (替换空文件)
"""存储层 — CSV 与 SQLite 双轨共存。"""
from src.storage.csv_storage import CsvStorage
from src.storage.db_connection import get_connection, reset_connection
from src.storage.db_initializer import initialize_database

__all__ = [
    "CsvStorage",
    "get_connection",
    "reset_connection",
    "initialize_database",
]
```

- [ ] **Step 2: 运行全量测试确认无回归**

Run: `pytest tests/ -v`
Expected: 所有已有测试 + 新增测试全部 PASS

- [ ] **Step 3: Commit**

```bash
git add src/storage/__init__.py
git commit -m "feat: update storage package exports with database modules"
```

---

### Task 12: 数据库启动集成（main.py 入口衔接）

**Files:**
- Modify: `src/main.py`

- [ ] **Step 1: 在 main.py 添加数据库初始化**

```python
# src/main.py (在 main() 函数开头增加以下代码)
from src.storage.db_connection import get_connection
from src.storage.db_initializer import initialize_database

def main():
    # 初始化数据库（幂等操作）
    conn = get_connection()
    initialize_database(conn)
    # ... 原有 GUI 启动代码保持不变
```

- [ ] **Step 2: 运行全量测试确认**

Run: `pytest tests/ -v`
Expected: ALL PASS

- [ ] **Step 3: Commit**

```bash
git add src/main.py
git commit -m "feat: integrate database initialization into app startup"
```

---

## 实现顺序总结

```
Task 1  → Repository 接口
Task 2  → DatabaseConnection (单例 + 测试)
Task 3  → DB Initializer (DDL + 测试)
Task 4  → BaseDAO + DataAccessException
Task 5  → StudentDAO + conftest (含预置数据)
Task 6  → ExerciseSetDAO
Task 7  → QuestionDAO
Task 8  → SessionDAO + AnswerLogDAO 骨架
Task 9  → AnswerLogDAO 完整版 (错题查询核心)
Task 10 → 异常处理集成测试
Task 11 → 模块导出更新
Task 12 → main.py 启动集成
```

依赖链：1→2→3→4→5→6→7→8→9(完善)→10→11→12
