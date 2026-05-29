# 口算练习软件 - 交互式算术题生成与答题工具

## 功能菜单

| # | 功能 | 说明 |
|---|------|------|
| 1 | 批量产生练习题 | 生成加法/减法/加减混合练习题集，自动保存为CSV |
| 2 | 选择并打印练习题 | 查看已保存的练习题集内容 |
| 3 | 编辑操练结果并保存 | 录入学生在纸上完成的答案，保存为操练记录(待批改) |
| 4 | 选择一次操练并批改 | 选择一个待批改记录，自动逐题判分 |
| 5 | 批量批改所有操练 | 一次性批改所有待批改的操练记录 |
| 6 | 在机器上完成练习 | 小明在屏幕上逐题作答，即时批改打分 |

## 数据流程

```
生成题集(1) -> 查看/选择(2) -> 录入答案(3) -> 批改(4/5)
                                            -> 机器练习(6) -> 即时批改 -> 保存记录
```

## 架构设计

采用分层架构，严格遵循面向对象设计原则：

```
CLI 层:      MenuController (表驱动菜单分发)
业务层:      ProblemGenerator / Grader / StatisticsAnalyzer / ErrorReviewGenerator
数据层:      CsvStorage (IStorage 实现)
领域层:      Formula / ExerciseBook / PracticeRecord
策略层:      AdditionStrategy / SubtractionStrategy (IProblemGenerator 实现)
```

**设计模式:** 策略模式、迭代器模式、表驱动编程、依赖倒转(DIP)、契约式编程

## 运行方式

```bash
# 启动交互式菜单
python3 -m src.main

# 运行全部单元测试
python3 -m pytest tests/ -v
```

## 项目结构

```
src/
  models/         - 领域模型 (Formula, ExerciseBook, PracticeRecord)
  interfaces/      - 抽象接口 (IProblemGenerator, IStorage)
  strategies/      - 策略实现 (AdditionStrategy, SubtractionStrategy)
  services/        - 业务服务 (ProblemGenerator, Grader, StatisticsAnalyzer)
  storage/         - 数据持久化 (CsvStorage)
  cli/             - 菜单控制器 (MenuController)
  main.py          - 组合根 (唯一入口)
tests/             - 单元测试 (104个)
data/
  exercise_books/  - 练习题集 CSV
  practice_records/ - 操练记录 CSV
```

## CSV 文件格式

### 习题集 (data/exercise_books/*.csv)
```csv
operand_a,operator,operand_b
45,+,23
67,-,15
```

### 操练记录 (data/practice_records/*.csv)
```csv
#,student,小明,exercise,加法练习题,timestamp,2026-05-29T...,status,pending
index,operand_a,operator,operand_b,student_answer,correct_answer,is_correct
1,45,+,23,68,,
2,67,-,15,52,,
```

批改后 `status` 变为 `graded`，`is_correct` 列填充 `✓` 或 `✗`。

---

## 一、交互设计原则

本程序遵循以下5项交互设计核心原则，确保用户（华经理等家庭成员）能够轻松使用：

### 1. 一致性原则 (Consistency)

所有交互提示采用统一的 `[标签]` 前缀格式，用户可快速识别信息类型。

| 标签 | 含义 | 出现位置 |
|------|------|----------|
| `[成功]` | 操作完成 | 生成、保存、批改完成后 |
| `[警告]` | 输入无效或状态不符 | 非法菜单选项、空数据提示 |
| `[错误]` | 操作失败 | 文件读写异常、生成失败 |
| `[提示]` | 前置条件不满足 | 无习题集时提示先生成 |
| `[保存]` | 自动持久化 | 习题集/操练记录保存后 |
| `[批改完成]` | 批改结果 | 批改成绩展示 |
| `[练习完成]` | 练习结束 | 小明交互练习完成 |
| `[真棒]` | 鼓励反馈 | 全部答对时 |

**代码证据:** `src/cli/menu_controller.py:51` — `f"  [警告] 无效选项 '{choice}'，请输入 0-6 之间的数字"`；`src/cli/menu_controller.py:138` — `"  [提示] 没有已保存的练习题集，请先生成"`

### 2. 反馈性原则 (Feedback)

对用户的每一个操作都提供即时的、明确的反馈:

- **操作成功反馈**: 生成题集后显示题目数量和分布 (`src/cli/menu_controller.py:119-124`)
- **进度反馈**: 批量批改时逐条显示进度条 `[########--]` (`src/cli/menu_controller.py:344`)
- **错误定位反馈**: 判题后逐题列出错题及答案对比 (`src/cli/menu_controller.py:296-299`)
- **正向激励反馈**: 满分时显示 "[真棒] 全部正确! 满分! 继续保持!" (`src/cli/menu_controller.py:420`)

### 3. 容错性原则 (Error Tolerance)

用户输入错误时不会导致程序崩溃，而是给予修正机会:

- **菜单容错**: 输入非0-6数字时提示无效选项并返回主菜单 (`src/cli/menu_controller.py:50-51`)
- **数字输入容错**: 题目数量输入非数字时使用默认值50 (`src/cli/menu_controller.py:108-111`)
- **答案输入容错**: `while True` 循环 + `try/except ValueError` 确保逐题录入答案时必须输入合法整数 (`src/cli/menu_controller.py:216-227`)
- **文件编号容错**: 编号越界或非数字时给出明确提示 (`src/cli/menu_controller.py:148-153`)

### 4. 简洁性原则 (Simplicity)

- **数字驱动**: 所有功能通过单键数字(0-6)触发，无需记忆命令 (`src/cli/menu_controller.py:27-35` 的 `_MENU_ACTIONS` 字典)
- **默认值**: 题目数量提供默认值50，减少输入负担 (`src/cli/menu_controller.py:107-108`)
- **自动保存**: 生成题集和批改后自动保存，无需手动操作 (`src/cli/menu_controller.py:126-127`, `:425-426`)

### 5. 可见性原则 (Visibility)

- **状态可见**: 菜单始终显示全部可用功能 (`src/cli/menu_controller.py:61-67` 动态渲染)
- **数据可见**: 选择文件时列出所有可用文件及内容预览 (`src/cli/menu_controller.py:141-143`)
- **结果可见**: 判题后显示完整成绩单、错题详情 (`src/cli/menu_controller.py:291-300`)

---

## 二、静态程序分析：五维故障防范

### 2.1 数据故障 (Data Faults)

> 防御目标: 非法算式、越界数值、空数据、格式错误

| 防御手段 | 代码位置 | 机制说明 |
|----------|----------|----------|
| **操作数范围校验** | `src/models/formula.py:18-22` | `__post_init__` 中 `assert 0 <= operand_a <= 100` 和 `assert 0 <= operand_b <= 100`，构造时立即拒绝越界值 |
| **运算结果合法性** | `src/models/formula.py:27-32` | 加法 `assert answer <= 100`，减法 `assert answer >= 0`，防止溢出和负数 |
| **运算符合法性** | `src/models/formula.py:23-24` | `assert operator in ("+", "-")`，拒绝乘法/除法等不支持的操作 |
| **策略层预约束** | `src/strategies/addition_strategy.py:12` | `b = random.randint(0, 100 - a)` 在生成阶段保证加法不越界 |
| **策略层预约束** | `src/strategies/subtraction_strategy.py:12` | `b = random.randint(0, a)` 在生成阶段保证减法非负 |
| **空数据拒绝** | `src/storage/csv_storage.py:36-37` | `save_exercise_book` 检查 `book.is_empty()` → `ValueError("不能保存空的习题集")` |
| **空数据拒绝** | `src/storage/csv_storage.py:97-98` | `save_practice_record` 检查 `record.total_count == 0` → `ValueError("不能保存空的操练记录")` |
| **CSV表头校验** | `src/storage/csv_storage.py:71-72` | `load_exercise_book` 检查 `reader.fieldnames is None` → `ValueError("CSV 文件表头为空")` |
| **CSV行级错误** | `src/storage/csv_storage.py:79-82` | 逐行捕获 `KeyError`/`ValueError`，抛出带行号和文件名的明确异常 |
| **正则解析失败** | `src/models/formula.py:45-49` | `from_string` 匹配失败抛出带格式示例的 `ValueError("无法解析算式")` |

### 2.2 控制故障 (Control Faults)

> 防御目标: 菜单输入非数字、死循环防范、状态不一致

| 防御手段 | 代码位置 | 机制说明 |
|----------|----------|----------|
| **菜单白名单校验** | `src/cli/menu_controller.py:45` | `if choice in self._MENU_ACTIONS` — 仅字典中存在的键可执行，无效输入仅打印警告 |
| **死循环防护** | `src/services/problem_generator.py:29,66-70` | `MAX_GENERATION_ATTEMPTS = 5000`，去重生成超过上限抛 `RuntimeError` |
| **题型合法性断言** | `src/services/problem_generator.py:36-37` | `assert problem_type in _VALID_TYPES` — 非法题型在开发/运行期即刻暴露 |
| **前置状态守卫** | `src/cli/menu_controller.py:136-139` | 功能2/3/4/5/6 均先检查 `files/pending` 非空，否则打印提示并返回主菜单 |
| **学生姓名非空校验** | `src/cli/menu_controller.py:204-207` | 功能3检查 `if not student` → 防止产生无名记录 |
| **文件索引边界检查** | `src/cli/menu_controller.py:148-149` | `if idx < 0 or idx >= len(files)` → 防止索引越界 |
| **判题前数量匹配** | `src/services/grader.py:22-25` | `assert len(record) == len(book)` — 答案数≠题目数时立即断言失败 |
| **记录存在性验证** | `src/services/error_review.py:30-31` | `if not records: raise ValueError("历史记录列表为空")` |
| **学生存在性验证** | `src/services/error_review.py:37-38` | `if not target: raise ValueError(f"未找到学生 '{student_name}' 的历史记录")` |

### 2.3 输入/输出故障 (Input/Output Faults)

> 防御目标: CSV 文件不存在、读写权限受限、格式损坏

| 防御手段 | 代码位置 | 机制说明 |
|----------|----------|----------|
| **文件存在性检查** | `src/storage/csv_storage.py:59-61` | `os.path.isfile(filepath)` 检查后抛出 `FileNotFoundError` |
| **OSError→IOError包装** | `src/storage/csv_storage.py:53-54` | `try/except OSError as e: raise IOError(...)` 带文件路径上下文 |
| **CSV行数校验** | `src/storage/csv_storage.py:157-158` | `if len(rows) < 2: raise ValueError(f"数据行不足")` |
| **损坏文件跳过** | `src/storage/csv_storage.py:205-211` | `list_practice_records` 遍历时 `except (ValueError, KeyError, FileNotFoundError): pass` |
| **损坏文件跳过** | `src/cli/menu_controller.py:250-255` | 列出待批改记录时 `except Exception: print("(无法读取)")` |
| **目录自动创建** | `src/storage/csv_storage.py:29-31` | `os.makedirs(exist_ok=True)` 确保数据目录始终存在 |
| **批量批改容错** | `src/cli/menu_controller.py:329-347` | 单条记录批改失败不影响其他记录，最后汇总错误列表 |
| **答案文本解析** | `src/services/grader.py:65-83` | 逐行解析，无法解析时抛出带行号的 `ValueError` |
| **非数字输入容错** | `src/services/grader.py:100-106` | `parse_answers_csv` 中 `try/except ValueError` 捕获非法CSV值 |
| **时间戳解析容错** | `src/storage/csv_storage.py:171-174` | `datetime.fromisoformat` 失败时静默跳过 `pass` |

### 2.4 接口故障 (Interface Faults)

> 防御目标: 模块间参数传递类型不匹配、前置条件违反

| 防御手段 | 代码位置 | 机制说明 |
|----------|----------|----------|
| **抽象接口契约** | `src/interfaces/problem_generator.py:9-15` | `@abstractmethod` 强制子类实现 `generate()` 和 `get_operator_symbol()` |
| **抽象接口契约** | `src/interfaces/storage.py:11-37` | 7个 `@abstractmethod` 强制实现完整存储接口 |
| **类型注解全覆盖** | 全部源文件 | 所有方法参数和返回值均有类型注解（`int`, `str`, `Formula`, `ExerciseBook` 等） |
| **判题入口前置断言** | `src/services/grader.py:21-22` | `assert not book.is_empty()` — 防止传入空习题集 |
| **判题数量匹配断言** | `src/services/grader.py:22-25` | `assert len(record) == len(book)` — 答案与题目数量必须一致 |
| **生成入口前置断言** | `src/services/problem_generator.py:35-37` | `assert count > 0` + `assert problem_type in _VALID_TYPES` |
| **CLI层异常捕获** | `src/cli/menu_controller.py:128-129` | `except (ValueError, RuntimeError) as e` — 业务层异常在CLI层被捕获并友好展示 |
| **CLI层异常捕获** | `src/cli/menu_controller.py:301-302` | `except (FileNotFoundError, ValueError, IOError)` — 存储层异常在CLI层被捕获 |
| **错题重练后置断言** | `src/services/error_review.py:55-63` | 双重遍历验证每道错题在源数据中确实答错过 |
| **统计分析后置断言** | `src/services/statistics_analyzer.py:59-67` | 验证每个学生的统计练习次数与原始记录数一致 |
| **LSP验证测试** | `tests/test_strategies.py:37-48` | `test_addition_lsp` 和 `test_subtraction_lsp` 显式验证子类可替换基类 |

### 2.5 存储管理故障 (Storage Management Faults)

> 防御目标: 内存泄漏、无效引用、数据意外修改

| 防御手段 | 代码位置 | 机制说明 |
|----------|----------|----------|
| **不可变值对象** | `src/models/formula.py:10` | `@dataclass(frozen=True)` — Formula 创建后无法修改，线程安全 |
| **防御性拷贝** | `src/models/exercise_book.py:33-34` | `get_formulas()` 返回 `list(self._formulas)` 副本，外部修改不影响内部状态 |
| **防御性拷贝** | `src/models/practice_record.py:88-89` | `get_entries()` 返回 `list(self._entries)` 副本 |
| **私有属性封装** | `src/models/exercise_book.py:16` | `_formulas` 前缀下划线，防止外部直接访问内部列表 |
| **私有属性封装** | `src/models/practice_record.py:56` | `_entries` 前缀下划线 |
| **私有属性封装** | `src/storage/csv_storage.py:24-26` | `_data_dir`, `_exercise_dir`, `_record_dir` 均为私有 |
| **自动目录创建** | `src/storage/csv_storage.py:29-31` | `_ensure_dirs()` 使用 `os.makedirs(exist_ok=True)` |
| **无全局状态** | `src/main.py:9` | 所有状态均在 `MenuController` 实例中管理 (`_current_book`, `_current_record`) |
| **会话状态隔离** | `src/cli/menu_controller.py:23-24` | 状态变量初始化为 `None`，每次操作显式设置 |
| **零除保护** | `src/models/practice_record.py:105-107` | `score_percent` 中 `if self.total == 0: return 0.0` |
| **零除保护** | `src/services/statistics_analyzer.py:19-20` | `avg_score` 中 `if not self.scores: return 0.0` |

---

## 三、程序类结构 UML 图

```mermaid
classDiagram
    direction TB

    %% ── Interfaces ──
    class IProblemGenerator {
        <<interface>>
        +generate() Formula
        +get_operator_symbol() str
    }
    class IStorage {
        <<interface>>
        +save_exercise_book(book, filename) str
        +load_exercise_book(filename) ExerciseBook
        +list_exercise_books() List~str~
        +save_practice_record(record, filename) str
        +load_practice_record(filename) PracticeRecord
        +list_practice_records(status) List~str~
        +update_practice_record(record, filename) str
    }

    %% ── Models ──
    class Formula {
        <<dataclass frozen>>
        +operand_a: int
        +operand_b: int
        +operator: str
        +get_answer() int
        +__str__() str
        +from_string(text) Formula$
        +from_csv_row(a,b,op) Formula$
        +to_csv_row() str
        +is_valid() bool
    }

    class ExerciseBook {
        -_formulas: List~Formula~
        +name: str
        +problem_type: str
        +created_at: datetime
        +add(formula) None
        +add_batch(formulas) None
        +__iter__() Iterator~Formula~
        +__len__() int
        +__getitem__(index) Formula
        +get_formulas() List~Formula~
        +is_empty() bool
        +count_by_operator() dict
    }

    class PracticeRecord {
        -_entries: List~AnswerEntry~
        +student_name: str
        +exercise_name: str
        +timestamp: datetime
        +status: str
        +add_entry(entry) None
        +add_entries(entries) None
        +add_entry_from_answer(index, formula, answer) None
        +__iter__() Iterator~AnswerEntry~
        +__len__() int
        +total_count: int
        +answers: List~int~
        +get_entries() List~AnswerEntry~
    }

    class AnswerEntry {
        <<dataclass>>
        +index: int
        +formula: Formula
        +student_answer: int
        +correct_answer: int
        +is_correct: bool
        +to_csv_row() str
        +from_csv_row(row) AnswerEntry$
    }

    class GradedResult {
        <<dataclass>>
        +total: int
        +correct: int
        +wrong_entries: List~AnswerEntry~
        +wrong: int
        +score_percent: float
    }

    class StudentStats {
        +name: str
        +total_exercises: int
        +scores: List~float~
        +all_wrong_entries: List~AnswerEntry~
        +avg_score: float
        +max_score: float
        +min_score: float
        +total_wrong: int
        +add_record(record) None
    }

    %% ── Strategies ──
    class AdditionStrategy {
        +generate() Formula
        +get_operator_symbol() str
    }
    class SubtractionStrategy {
        +generate() Formula
        +get_operator_symbol() str
    }

    %% ── Services ──
    class ProblemGenerator {
        +MAX_GENERATION_ATTEMPTS: int$
        +generate_exercise_book(count, type, unique) ExerciseBook
        +get_supported_types() List~str~$
        +get_type_label(type) str$
        -_generate_with_strategy(book, count, strategy, unique) None
        -_generate_mixed(book, count, unique) None
    }
    class Grader {
        +grade_practice(record, book) GradedResult
        +parse_answers_text(text, count) List~int~$
        +parse_answers_csv(text) List~int~$
    }
    class StatisticsAnalyzer {
        +analyze(records) Dict~str,StudentStats~
        +find_weakest_exercise(records, name) PracticeRecord?
        +get_wrong_formulas_by_operator(records) Dict~str,int~
    }
    class ErrorReviewGenerator {
        +generate_from_record(record) ExerciseBook
        +generate_from_records(records, name) ExerciseBook
        +generate_from_weakest(records, name) ExerciseBook?
    }

    %% ── Storage ──
    class CsvStorage {
        -_data_dir: str
        -_exercise_dir: str
        -_record_dir: str
        +save_exercise_book(book, filename) str
        +load_exercise_book(filename) ExerciseBook
        +list_exercise_books() List~str~
        +save_practice_record(record, filename) str
        +load_practice_record(filename) PracticeRecord
        +list_practice_records(status) List~str~
        +update_practice_record(record, filename) str
        -_ensure_dirs() None
        -_write_record_csv(filepath, record) None
        -_guess_type_from_filename(filename) str$
    }

    %% ── CLI ──
    class MenuController {
        -_generator: ProblemGenerator
        -_grader: Grader
        -_storage: CsvStorage
        -_analyzer: StatisticsAnalyzer
        -_error_review: ErrorReviewGenerator
        -_current_book: ExerciseBook?
        -_current_record: PracticeRecord?
        -_MENU_ACTIONS: Dict
        +run() None
        -_do_generate() bool
        -_do_select_and_print() bool
        -_do_edit_and_save() bool
        -_do_grade_one() bool
        -_do_grade_all() bool
        -_do_interactive_practice() bool
        -_do_exit() bool
    }

    %% ── Relationships ──
    IProblemGenerator <|.. AdditionStrategy : 实现 (implements)
    IProblemGenerator <|.. SubtractionStrategy : 实现 (implements)
    IStorage <|.. CsvStorage : 实现 (implements)

    ExerciseBook o-- Formula : 组合 (N)
    PracticeRecord o-- AnswerEntry : 组合 (N)
    AnswerEntry --> Formula : 引用 (1)

    AdditionStrategy ..> Formula : 创建
    SubtractionStrategy ..> Formula : 创建

    ProblemGenerator --> IProblemGenerator : 依赖 (使用)
    ProblemGenerator ..> AdditionStrategy : 创建
    ProblemGenerator ..> SubtractionStrategy : 创建
    ProblemGenerator ..> ExerciseBook : 创建

    Grader ..> GradedResult : 创建
    Grader --> PracticeRecord : 修改 (grade)

    StatisticsAnalyzer ..> StudentStats : 创建
    StatisticsAnalyzer --> PracticeRecord : 读取
    ErrorReviewGenerator --> PracticeRecord : 读取
    ErrorReviewGenerator ..> ExerciseBook : 创建

    CsvStorage ..> ExerciseBook : 读写
    CsvStorage ..> PracticeRecord : 读写

    MenuController --> ProblemGenerator : 聚合
    MenuController --> Grader : 聚合
    MenuController --> CsvStorage : 聚合
    MenuController --> StatisticsAnalyzer : 聚合
    MenuController --> ErrorReviewGenerator : 聚合
    MenuController --> ExerciseBook : 持有 (current)
    MenuController --> PracticeRecord : 持有 (current)

    main.py ..> MenuController : 创建并调用 run()
```

**关系符号说明:**

| 关系 | 符号 | 示例 |
|------|------|------|
| 实现 (Realization) | `..▷` | `AdditionStrategy ..▷ IProblemGenerator` |
| 组合 (Composition) | `◆--` | `ExerciseBook ◆-- Formula` |
| 聚合 (Aggregation) | `◇--` | `MenuController ◇-- ProblemGenerator` |
| 依赖 (Dependency) | `..>` | `AdditionStrategy ..> Formula` |

---

## 四、菜单状态转换 UML 图

```mermaid
stateDiagram-v2
    [*] --> 主菜单_启动

    state 主菜单_启动 {
        [*] --> 显示Banner
        显示Banner --> 进入主循环
    }

    state "主循环 while True" as MainLoop {
        state "显示7项功能菜单" as ShowMenu
        state "等待用户输入 [0-6]" as WaitInput
        state "表驱动分发: _MENU_ACTIONS[choice]" as Dispatch

        ShowMenu --> WaitInput
        WaitInput --> Dispatch : 合法输入
        WaitInput --> ShowMenu : 非法输入 → 显示警告
    }

    主菜单_启动 --> MainLoop

    Dispatch --> 功能1_批量产生练习题 : choice = "1"
    Dispatch --> 功能2_选择并打印练习题 : choice = "2"
    Dispatch --> 功能3_编辑操练结果并保存 : choice = "3"
    Dispatch --> 功能4_选择一次操练并批改 : choice = "4"
    Dispatch --> 功能5_批量批改所有操练 : choice = "5"
    Dispatch --> 功能6_在机器上完成练习 : choice = "6"
    Dispatch --> 退出系统 : choice = "0"

    state 功能1_批量产生练习题 {
        [*] --> F1_选择题型
        F1_选择题型 --> F1_校验选择
        F1_校验选择 --> F1_返回主菜单 : 无效选择
        F1_校验选择 --> F1_输入数量 : 有效选择
        F1_输入数量 --> F1_容错处理
        F1_容错处理 --> F1_生成题集 : 合法数量
        F1_容错处理 --> F1_生成题集 : 非法数量 → 使用默认50
        F1_生成题集 --> F1_异常处理
        F1_异常处理 --> F1_显示结果并自动保存 : 成功
        F1_异常处理 --> F1_打印错误 : 失败(RuntimeError/ValueError)
        F1_显示结果并自动保存 --> [*]
        F1_打印错误 --> [*]
        F1_返回主菜单 --> [*]
    }

    state 功能2_选择并打印练习题 {
        [*] --> F2_列题集文件
        F2_列题集文件 --> F2_校验文件存在
        F2_校验文件存在 --> F2_返回主菜单 : 无文件
        F2_校验文件存在 --> F2_用户选择编号 : 有文件
        F2_用户选择编号 --> F2_校验编号
        F2_校验编号 --> F2_返回主菜单 : 无效编号/非数字
        F2_校验编号 --> F2_加载文件 : 有效编号
        F2_加载文件 --> F2_异常处理
        F2_异常处理 --> F2_打印题目列表 : 成功
        F2_异常处理 --> F2_打印错误 : 失败(FileNotFoundError/IOError)
        F2_打印题目列表 --> [*]
        F2_打印错误 --> [*]
        F2_返回主菜单 --> [*]
    }

    state 功能3_编辑操练结果并保存 {
        [*] --> F3_列题集文件
        F3_列题集文件 --> F3_校验文件存在
        F3_校验文件存在 --> F3_返回主菜单 : 无文件
        F3_校验文件存在 --> F3_选择并加载题集 : 有文件
        F3_选择并加载题集 --> F3_输入学生姓名
        F3_输入学生姓名 --> F3_校验姓名非空
        F3_校验姓名非空 --> F3_返回主菜单 : 姓名为空
        F3_校验姓名非空 --> F3_逐题录入循环 : 姓名有效
        F3_逐题录入循环 --> F3_单题重试循环 : 输入非整数
        F3_单题重试循环 --> F3_逐题录入循环 : 重新输入
        F3_逐题录入循环 --> F3_保存操练记录 : 全部录入完成
        F3_保存操练记录 --> F3_异常处理
        F3_异常处理 --> F3_打印成功 : 状态=pending
        F3_异常处理 --> F3_打印错误 : 失败(IOError)
        F3_打印成功 --> [*]
        F3_打印错误 --> [*]
        F3_返回主菜单 --> [*]
    }

    state 功能4_选择一次操练并批改 {
        [*] --> F4_列待批改记录
        F4_列待批改记录 --> F4_校验有待批改
        F4_校验有待批改 --> F4_返回主菜单 : 无待批改
        F4_校验有待批改 --> F4_用户选择编号 : 有待批改
        F4_用户选择编号 --> F4_校验编号
        F4_校验编号 --> F4_返回主菜单 : 无效编号
        F4_校验编号 --> F4_加载操练记录 : 有效编号
        F4_加载操练记录 --> F4_匹配对应题集
        F4_匹配对应题集 --> F4_返回主菜单 : 题集不存在
        F4_匹配对应题集 --> F4_执行批改 : 题集存在
        F4_执行批改 --> F4_更新CSV状态
        F4_更新CSV状态 --> F4_显示成绩单
        F4_显示成绩单 --> [*]
        F4_返回主菜单 --> [*]
    }

    state 功能5_批量批改所有操练 {
        [*] --> F5_列待批改记录
        F5_列待批改记录 --> F5_校验有待批改
        F5_校验有待批改 --> F5_返回主菜单 : 无待批改
        F5_校验有待批改 --> F5_缓存所有题集 : 有待批改
        F5_缓存所有题集 --> F5_逐条批改循环
        F5_逐条批改循环 --> F5_单条异常处理
        F5_单条异常处理 --> F5_逐条批改循环 : 成功 → 下一条
        F5_单条异常处理 --> F5_收集错误 : 失败 → 继续下一条
        F5_逐条批改循环 --> F5_汇总报告 : 全部处理完成
        F5_汇总报告 --> [*]
        F5_返回主菜单 --> [*]
    }

    state 功能6_在机器上完成练习 {
        [*] --> F6_列题集文件
        F6_列题集文件 --> F6_校验文件存在
        F6_校验文件存在 --> F6_返回主菜单 : 无文件
        F6_校验文件存在 --> F6_选择并加载题集 : 有文件
        F6_选择并加载题集 --> F6_打印准备提示
        F6_打印准备提示 --> F6_逐题屏幕显示
        F6_逐题屏幕显示 --> F6_小明输入答案
        F6_小明输入答案 --> F6_单题重试 : 非整数
        F6_单题重试 --> F6_小明输入答案 : 重新输入
        F6_小明输入答案 --> F6_下一题 : 是
        F6_小明输入答案 --> F6_即时批改 : 全部完成
        F6_即时批改 --> F6_显示成绩
        F6_显示成绩 --> F6_自动保存
        F6_自动保存 --> [*]
        F6_返回主菜单 --> [*]
    }

    state 退出系统 {
        [*] --> 打印告别语
        打印告别语 --> [*]
    }

    功能1_批量产生练习题 --> MainLoop
    功能2_选择并打印练习题 --> MainLoop
    功能3_编辑操练结果并保存 --> MainLoop
    功能4_选择一次操练并批改 --> MainLoop
    功能5_批量批改所有操练 --> MainLoop
    功能6_在机器上完成练习 --> MainLoop
    退出系统 --> 程序结束

    程序结束 --> [*]
```

**状态转换说明:**

| 源状态 | 触发事件 | 目标状态 | 代码位置 |
|--------|----------|----------|----------|
| 主菜单 | 输入 `1` | 功能1 批量产生练习题 | `menu_controller.py:45-46` |
| 主菜单 | 输入 `2` | 功能2 选择并打印练习题 | `menu_controller.py:45-46` |
| 主菜单 | 输入 `3` | 功能3 编辑操练结果并保存 | `menu_controller.py:45-46` |
| 主菜单 | 输入 `4` | 功能4 选择一次操练并批改 | `menu_controller.py:45-46` |
| 主菜单 | 输入 `5` | 功能5 批量批改所有操练 | `menu_controller.py:45-46` |
| 主菜单 | 输入 `6` | 功能6 在机器上完成练习 | `menu_controller.py:45-46` |
| 主菜单 | 输入 `0` | 退出系统 | `menu_controller.py:48-49` |
| 主菜单 | 非法输入 | 主菜单 (警告后) | `menu_controller.py:50-51` |
| 任意功能 | 操作完成/失败 | 主菜单 | 各 handler 返回 `False` |
