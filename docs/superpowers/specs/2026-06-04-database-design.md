# 实验八：应用数据库 — 设计规格书

> 日期：2026-06-04 | 状态：待实现

## 背景

将口算练习系统从 CSV 文件存储升级到 SQLite 3 数据库，支持多学生使用，满足家长/老师对答题数据的精细化查询需求（错题提取、成绩统计、教学反馈）。

## 技术决策

- **Python 3.9+** `sqlite3` 标准库（零额外依赖）
- 方案 A：保留现有 `IStorage` 接口，新增细粒度 Repository/DAO 接口
- 单例连接管理，启动自动建表
- 学生体系从简：通过 `student_name` 字段区分，不引入账号密码

---

## 1. 用例建模

### 用例图

```plantuml
@startuml
left to right direction
skinparam packageStyle rectangle

actor "学生" as Student
actor "家长/老师" as ParentTeacher

rectangle "100以内口算练习系统" {

  usecase "批量产生练习题" as UC_Generate
  usecase "机器在线练习" as UC_Practice
  usecase "保存答题记录与答案" as UC_Save
  usecase "打印/导出练习" as UC_Export
  usecase "查看练习成绩统计" as UC_Stats
  usecase "错题提取与重做" as UC_Review
  usecase "反馈教学问题" as UC_Feedback

  Student --> UC_Generate
  Student --> UC_Practice
  Student --> UC_Save
  Student --> UC_Export

  ParentTeacher --> UC_Generate
  ParentTeacher --> UC_Stats
  ParentTeacher --> UC_Review
  ParentTeacher --> UC_Feedback
  ParentTeacher --> UC_Export
}

UC_Practice ..> UC_Save : <<include>>
UC_Review ..> UC_Generate : <<include>>
UC_Stats ..> UC_Feedback : <<extend>>
@enduml
```

### 核心用例描述

**用例1：学生机器在线练习并保存结果**

| 项目 | 内容 |
|------|------|
| 用例名称 | 学生机器在线练习并保存结果 |
| 参与者 | 学生 |
| 前置条件 | 系统已生成或加载一份习题集（ExerciseBook） |
| 主事件流 | 1. 学生选择"在线练习"功能 2. 系统按顺序展示题目 3. 学生逐题输入答案 4. 系统记录每题答案 5. 全部答完后系统自动批改 6. 标记每题 is_correct，计算总分 7. 完整答题记录持久化到数据库 |
| 后置条件 | 答题记录写入 answer_log 表；学生可立即查看成绩 |
| 异常事件 | 数据库写入失败时提示"保存失败，请重试" |

**用例2：家长/老师提取错题让学生重做**

| 项目 | 内容 |
|------|------|
| 用例名称 | 家长/老师提取错题让学生重做 |
| 参与者 | 家长/老师 |
| 前置条件 | 目标学生有至少一条历史答题记录 |
| 主事件流 | 1. 选择"错题重做"功能 2. 输入目标学生姓名 3. 系统查询该学生所有 is_correct=0 的题目 4. 去重后生成新错题集 5. 可导出打印或进入练习模式 6. 新练习结果写回数据库 |
| 后置条件 | 生成去重错题集；错题练习结果可追溯 |
| 异常事件 | 无错题记录时提示"未找到错题记录" |

---

## 2. 数据库设计

### 数据字典

**student（学生表）**

| 字段 | 类型 | 约束 | 含义 |
|------|------|------|------|
| id | INTEGER | PK AUTOINCREMENT | 唯一标识 |
| name | TEXT(50) | NOT NULL UNIQUE COLLATE NOCASE | 学生姓名 |
| grade | TEXT(20) | DEFAULT '' | 年级/班级 |
| created_at | TEXT | NOT NULL DEFAULT datetime('now','localtime') | 首次出现时间 |

**exercise_set（习题集表）**

| 字段 | 类型 | 约束 | 含义 |
|------|------|------|------|
| id | INTEGER | PK AUTOINCREMENT | 唯一标识 |
| name | TEXT(100) | NOT NULL | 习题集名称 |
| problem_type | TEXT(20) | NOT NULL CHECK IN ('addition','subtraction','mixed') | 题目类型 |
| created_at | TEXT | NOT NULL DEFAULT datetime('now','localtime') | 创建时间 |

**question（单条题目表）**

| 字段 | 类型 | 约束 | 含义 |
|------|------|------|------|
| id | INTEGER | PK AUTOINCREMENT | 唯一标识 |
| exercise_set_id | INTEGER | NOT NULL FK→exercise_set(id) CASCADE | 所属习题集 |
| operand_a | INTEGER | NOT NULL CHECK [0,100] | 左操作数 |
| operator | TEXT(1) | NOT NULL CHECK IN ('+','-') | 运算符 |
| operand_b | INTEGER | NOT NULL CHECK [0,100] | 右操作数 |
| correct_answer | INTEGER | NOT NULL | 标准答案（冗余） |
| sort_order | INTEGER | NOT NULL DEFAULT 0 | 排序 |

**practice_session（练习会话表）**

| 字段 | 类型 | 约束 | 含义 |
|------|------|------|------|
| id | INTEGER | PK AUTOINCREMENT | 唯一标识 |
| student_name | TEXT(50) | NOT NULL COLLATE NOCASE | 学生姓名 |
| exercise_set_id | INTEGER | FK→exercise_set(id) SET NULL | 所用习题集 |
| status | TEXT(10) | NOT NULL DEFAULT 'pending' CHECK IN ('pending','graded') | 批改状态 |
| total_score | REAL | DEFAULT 0.0 | 百分制得分 |
| created_at | TEXT | NOT NULL DEFAULT datetime('now','localtime') | 开始时间 |
| graded_at | TEXT | — | 批改完成时间 |

**answer_log（答题记录表）**

| 字段 | 类型 | 约束 | 含义 |
|------|------|------|------|
| id | INTEGER | PK AUTOINCREMENT | 唯一标识 |
| session_id | INTEGER | NOT NULL FK→practice_session(id) CASCADE | 所属会话 |
| question_id | INTEGER | NOT NULL FK→question(id) CASCADE | 对应题目 |
| student_answer | INTEGER | NOT NULL | 学生答案 |
| correct_answer | INTEGER | NOT NULL | 标准答案（快照） |
| is_correct | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) | 0=错 1=对 |
| duration_seconds | REAL | DEFAULT 0.0 | 耗时（秒） |
| created_at | TEXT | NOT NULL DEFAULT datetime('now','localtime') | 创建时间 |

### E-R 关系

- student 1:N practice_session（一个学生多次练习）
- exercise_set 1:N question（一个习题集多道题）
- exercise_set 1:N practice_session（一个习题集可被多次练习）
- practice_session 1:N answer_log（一次练习多条答题记录）
- question 1:N answer_log（一道题可被多次作答）

### 3NF 分析

- 所有表满足第三范式：非主属性完全函数依赖于主键，无传递依赖
- `question.correct_answer` 为冗余列（可由 operand_a+operator+operand_b 计算），属于物理优化
- `answer_log.correct_answer` 为批改快照，防止原题被修改导致历史失真

### 物理设计（DDL + 索引）

```sql
CREATE TABLE IF NOT EXISTS student (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    grade       TEXT    DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS exercise_set (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT    NOT NULL,
    problem_type TEXT    NOT NULL CHECK (problem_type IN ('addition', 'subtraction', 'mixed')),
    created_at   TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS question (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_set_id INTEGER NOT NULL REFERENCES exercise_set(id) ON DELETE CASCADE,
    operand_a       INTEGER NOT NULL CHECK (operand_a BETWEEN 0 AND 100),
    operator        TEXT    NOT NULL CHECK (operator IN ('+', '-')),
    operand_b       INTEGER NOT NULL CHECK (operand_b BETWEEN 0 AND 100),
    correct_answer  INTEGER NOT NULL,
    sort_order      INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_question_exercise_set ON question(exercise_set_id);

CREATE TABLE IF NOT EXISTS practice_session (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    student_name    TEXT    NOT NULL COLLATE NOCASE,
    exercise_set_id INTEGER REFERENCES exercise_set(id) ON DELETE SET NULL,
    status          TEXT    NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'graded')),
    total_score     REAL    DEFAULT 0.0,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
    graded_at       TEXT
);
CREATE INDEX IF NOT EXISTS idx_session_student ON practice_session(student_name);
CREATE INDEX IF NOT EXISTS idx_session_created ON practice_session(created_at);

CREATE TABLE IF NOT EXISTS answer_log (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id       INTEGER NOT NULL REFERENCES practice_session(id) ON DELETE CASCADE,
    question_id      INTEGER NOT NULL REFERENCES question(id) ON DELETE CASCADE,
    student_answer   INTEGER NOT NULL,
    correct_answer   INTEGER NOT NULL,
    is_correct       INTEGER NOT NULL DEFAULT 0 CHECK (is_correct IN (0, 1)),
    duration_seconds REAL    DEFAULT 0.0,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_answer_session ON answer_log(session_id);
CREATE INDEX IF NOT EXISTS idx_answer_correct ON answer_log(is_correct);
```

### 关键设计点

- **COLLATE NOCASE**：学生姓名不区分大小写
- **correct_answer 双存**：question 表供查询，answer_log 表是批改快照
- **ON DELETE CASCADE**：级联删除保证引用完整性
- **idx_answer_correct**：错题查询 `WHERE is_correct = 0` 的核心索引

---

## 3. 代码架构

### 新增文件

```
src/storage/
├── csv_storage.py          (现有，不动)
├── db_connection.py        (新增：单例连接管理，WAL+外键配置)
├── db_initializer.py       (新增：DDL自动建表)
└── dao/
    ├── __init__.py
    ├── base_dao.py         (新增：事务包装基类)
    ├── student_dao.py
    ├── exercise_set_dao.py
    ├── question_dao.py
    ├── session_dao.py
    └── answer_log_dao.py

src/interfaces/
├── storage.py              (现有，不动)
└── repository.py           (新增：IAnswerLogRepository 等抽象接口)

tests/
├── test_db_connection.py   (新增)
├── test_db_initializer.py  (新增)
└── dao/
    ├── __init__.py
    ├── conftest.py         (新增：内存数据库夹具)
    ├── test_student_dao.py
    ├── test_exercise_set_dao.py
    ├── test_question_dao.py
    ├── test_session_dao.py
    └── test_answer_log_dao.py
```

### DAO 类职责

| DAO | 核心方法 | 关键 SQL |
|-----|---------|---------|
| StudentDAO | get_or_create(name), find_by_name(name) | INSERT OR IGNORE / SELECT |
| ExerciseSetDAO | insert(set), find_by_id(id), list_all() | INSERT / SELECT |
| QuestionDAO | batch_insert(set_id, formulas) | executemany INSERT |
| SessionDAO | insert(session), update_grade(id, score), find_by_student(name) | INSERT / UPDATE / SELECT |
| AnswerLogDAO | batch_insert(entries), find_wrong_by_student(name) | INSERT many / SELECT JOIN WHERE is_correct=0 |

### 核心错题查询 SQL

```sql
SELECT DISTINCT q.id, q.operand_a, q.operator, q.operand_b, q.correct_answer
FROM answer_log al
JOIN practice_session ps ON al.session_id = ps.id
JOIN question q ON al.question_id = q.id
WHERE ps.student_name = ? COLLATE NOCASE
  AND al.is_correct = 0
ORDER BY q.operator, q.operand_a, q.operand_b;
```

---

## 4. 测试与异常处理

### 测试策略

- 使用 `sqlite3.connect(":memory:")` 内存数据库隔离测试
- `conftest.py` 提供 fixture 注入 DDL + 预置数据（含正常+脏数据）
- 覆盖：正常路径、边界条件、约束冲突、异常恢复

### 测试用例清单

| 测试类 | 用例 | 场景 |
|--------|------|------|
| TestDatabaseConnection | test_singleton_same_instance | 单例验证 |
| | test_foreign_keys_enabled | PRAGMA 确认 |
| | test_wal_mode_enabled | PRAGMA 确认 |
| TestStudentDAO | test_get_or_create_new / existing | 学生注册 |
| | test_name_case_insensitive | NOCASE 验证 |
| TestQuestionDAO | test_batch_insert / test_find_by_set_id | 题目 CRUD |
| TestSessionDAO | test_insert / test_update_grade | 会话生命周期 |
| TestAnswerLogDAO | test_find_wrong_by_student | **核心**：错题查询 |
| | test_find_wrong_empty_result | 全对场景 |
| | test_find_wrong_dedup | 跨会话去重 |
| TestExceptionHandling | test_duplicate_student | UNIQUE 约束 |
| | test_invalid_problem_type | CHECK 约束 |
| | test_foreign_key_violation | FK 约束 |

### 异常处理矩阵

| 异常类型 | 处理策略 | 抛出层级 |
|---------|---------|---------|
| sqlite3.OperationalError (表不存在) | 自动触发建表恢复 | DAO 内部 |
| sqlite3.IntegrityError (UNIQUE) | StudentDAO 内降级为 SELECT | DAO 内部 |
| sqlite3.IntegrityError (FK/CHECK) | 记录日志，抛 DataAccessException | 向上抛 |
| sqlite3.OperationalError (文件权限) | 抛 IOError | 向上抛 |
| 批量插入异常 | 事务回滚（全或全不） | BaseDAO 事务包装 |
