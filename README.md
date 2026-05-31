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

采用分层架构 + MVC/MVP 分离原则，严格遵循面向对象设计原则：

```
GUI 层（新建）:   MainWindow → 6 Pages + GUIController
观察者层（新建）: IObserver/IObservable + ExerciseSession + SessionObservers
────────────────── 零改动边界 ──────────────────
业务层（不变）:   ProblemGenerator / Grader / ErrorReviewGenerator / StatisticsAnalyzer / ScoreCalculator
数据层（不变）:   CsvStorage (IStorage 实现)
领域层（不变）:   Formula / ExerciseBook / PracticeRecord / AnswerEntry / GradedResult
策略层（不变）:   AdditionStrategy / SubtractionStrategy (IProblemGenerator 实现)
```

**设计模式:** 策略模式、观察者模式、迭代器模式、表驱动编程、依赖倒转(DIP)、契约式编程、MVC/MVP 分离

## 运行方式

```bash
# 安装依赖
pip install customtkinter

# 启动 GUI 图形界面
python3 -m src.main

# 运行全部单元测试
python3 -m pytest tests/ -v
```

## 项目结构

```
src/
  models/         - 领域模型 (Formula, ExerciseBook, PracticeRecord, AnswerEntry, GradedResult)
  interfaces/      - 抽象接口 (IProblemGenerator, IStorage, IConsole)
  strategies/      - 策略实现 (AdditionStrategy, SubtractionStrategy)
  services/        - 业务服务 (ProblemGenerator, Grader, StatisticsAnalyzer, ErrorReviewGenerator, ScoreCalculator)
  storage/         - 数据持久化 (CsvStorage)
  observers/       - 观察者模式 (IObserver/IObservable, ExerciseSession, ScoreCard, TimerTracker, ProgressTracker, QuestionDisplay)
  gui/             - GUI 图形界面 (MainWindow, GUIController, BasePage, GeneratePage, BrowsePage, AnswerEntryPage, GradePage, PracticePage, StatsPage)
  cli/             - CLI 命令行界面 (MenuController, ConsoleUI, FileSelector, InteractiveSession, ResultPresenter) [已废弃]
  main.py          - 组合根 (唯一入口)
tests/             - 单元测试 (169个)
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

![UML 类结构图](diagrams/class_diagram.png)

> 源文件: [diagrams/class_diagram.mmd](diagrams/class_diagram.mmd) — 可使用 `npx @mermaid-js/mermaid-cli --input diagrams/class_diagram.mmd --output diagrams/class_diagram.png` 重新生成。

**关系符号说明:**

| 关系 | 符号 | 示例 |
|------|------|------|
| 实现 (Realization) | `..▷` | `AdditionStrategy ..▷ IProblemGenerator` |
| 组合 (Composition) | `◆--` | `ExerciseBook ◆-- Formula` |
| 聚合 (Aggregation) | `◇--` | `MenuController ◇-- ProblemGenerator` |
| 依赖 (Dependency) | `..>` | `AdditionStrategy ..> Formula` |

---

## 四、菜单状态转换 UML 图

![菜单状态转换图](diagrams/state_diagram.png)

> 源文件: [diagrams/state_diagram.mmd](diagrams/state_diagram.mmd) — 可使用 `npx @mermaid-js/mermaid-cli --input diagrams/state_diagram.mmd --output diagrams/state_diagram.png` 重新生成。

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

---

## 五、任务6：软件重构与交付

### 5.1 重构动机 — 代码异味分析

在对任务5代码进行静态扫描后，识别出以下 **10 项关键代码异味**，驱动力本次重构：

| # | 异味类型 | 位置 | 问题描述 |
|---|----------|------|----------|
| 1 | **God Class** | `MenuController` (440行) | 承担7种职责：菜单渲染、用户输入、6功能编排、输入校验、结果格式化、服务实例化、状态管理 |
| 2 | **Duplicated Code** | 功能2/3/4/6 | 文件选择模式 `list→prompt→validate→load` 重复4次；答题循环重复2次；成绩展示重复2次 |
| 3 | **Tight Coupling** | `MenuController.__init__` | 硬编码 `new` 5个具体类，无法Mock测试，违反DIP |
| 4 | **I/O与逻辑耦合** | `MenuController` 全文件 | `input()`/`print()` 散布各处，无抽象层，无法替换GUI |
| 5 | **Dead Code** | `Grader` (48行) | `parse_answers_text()` 和 `parse_answers_csv()` 全代码库零调用 |
| 6 | **Missing Abstraction** | 功能3和功能6 | 相同的交互式问答循环，无共享抽象 |
| 7 | **Implicit State** | `_current_book`/`_current_record` | 以副作用方式设置但从未被读取，误导性状态假象 |
| 8 | **No Packaging** | 项目根目录 | 缺少打包配置，无法在未配置Python环境的机器上运行 |
| 9 | **Inconsistent Error Handling** | 全局 | `assert`（Design by Contract）与 `try/except` 混用 |
| 10 | **No UI Interface** | CLI层 | `IStorage` 已抽象持久化，但缺少等价的 `IUserInterface` |

### 5.2 重构前类图结构

![重构前类图](../../docs/diagrams/class_diagram_before.png)

> 源文件: [docs/diagrams/class_diagram_before.mmd](../../docs/diagrams/class_diagram_before.mmd)

**重构前核心问题：**

- `MenuController` 作为**上帝类**直接依赖于所有服务和领域对象（7条 `..>` 依赖线）
- 没有 I/O 抽象层，`print()`/`input()` 直接嵌入控制器
- `Grader` 中包含48行死代码（`parse_answers_text`/`parse_answers_csv`）
- 文件选择、答题循环、成绩展示逻辑在多个方法中重复
- 得分计算逻辑在 `ErrorReviewGenerator` 和 `StatisticsAnalyzer` 中重复
- 紧耦合导致无法进行单元测试的依赖注入

### 5.3 重构后 UML 类图结构

![重构后UML类图](../../docs/diagrams/class_diagram_after.png)

> 源文件: [docs/diagrams/class_diagram_after.mmd](../../docs/diagrams/class_diagram_after.mmd)

**重构后架构分层：**

```
┌─────────────────────────────────────────────────────┐
│  CLI 层                                              │
│  MenuController → ConsoleUI, FileSelector,           │
│  InteractiveSession, ResultPresenter                 │
├─────────────────────────────────────────────────────┤
│  接口层                                              │
│  IConsole, IStorage, IProblemGenerator               │
├─────────────────────────────────────────────────────┤
│  业务服务层                                          │
│  ProblemGenerator, Grader, StatisticsAnalyzer,       │
│  ErrorReviewGenerator, ScoreCalculator               │
├─────────────────────────────────────────────────────┤
│  策略层           │  存储层                           │
│  AdditionStrategy │  CsvStorage                      │
│  SubtractionStrategy │                               │
├─────────────────────────────────────────────────────┤
│  领域模型层                                          │
│  Formula, ExerciseBook, PracticeRecord,              │
│  AnswerEntry, GradedResult                           │
└─────────────────────────────────────────────────────┘
```

### 5.4 重构前后对比分析

| 维度 | 重构前 | 重构后 | 提升 |
|------|--------|--------|------|
| **MenuController 行数** | 440行 | 235行 | ↓ 47% |
| **MenuController 职责数** | 7种（渲染、输入、6功能、校验、格式化、实例化、状态） | 2种（菜单分发 + 功能编排） | SRP 合规 |
| **类/接口总数** | 14个 | 20个（+6个新类） | 高内聚低耦合 |
| **新增接口** | 2个（IStorage, IProblemGenerator） | 3个（+IConsole） | I/O层可替换 |
| **依赖关系** | 硬编码 `new` 具体类 | 构造函数注入 + 接口依赖 | DIP 合规 |
| **可测试性** | 需 Mock `builtins.input/print` | 注入 `MockConsole` 即可 | 质的飞跃 |
| **I/O 耦合** | `input()`/`print()` 散布控制器 | 全部通过 `IConsole` 接口 | 可替换为 GUI/Web |
| **重复代码** | 4处文件选择 + 2处答题循环 + 2处成绩展示 | 统一为 FileSelector / InteractiveSession / ResultPresenter | DRY 原则 |
| **死代码** | `Grader` 中48行未使用方法 | 0行 | 已清理 |
| **得分计算** | 2处重复的内联lambda | `ScoreCalculator.calculate_score` 单一来源 | 单一真理来源 |
| **打包交付** | 无 | `pyproject.toml` + PyInstaller `.spec` + `build.sh` | 一键构建 |
| **测试用例数** | 83个 | 123个（+40个，+48%） | 回归测试全覆盖 |
| **测试文件数** | 7个 | 12个（+5个新文件） | 新增类100%覆盖 |

**可扩展性提升：**
- 新增题型策略：实现 `IProblemGenerator` 接口，注册到 `_STRATEGY_FACTORY`，无需修改 `ProblemGenerator`
- 替换存储方式：实现 `IStorage` 接口（如 `SqliteStorage`），注入 `MenuController`，无需修改业务层
- 替换用户界面：实现 `IConsole` 接口（如 `GuiUI`, `WebUI`），注入 `MenuController`，无需修改任何业务代码
- 新增菜单功能：在 `_MENU_ACTIONS` 字典中添加条目 + 编写 handler 方法

**可维护性提升：**
- 每个类职责单一，修改一个功能不影响其他功能
- `FileSelector` 统一文件选择逻辑，修复只需改一处
- `ResultPresenter` 统一展示格式，UI调整只需改一处
- `MockConsole` 测试替身使CLI层可自动化测试

**低耦合度提升：**
- `MenuController` 从依赖7个具体类变为依赖3个接口 + 6个可注入服务
- 业务服务层（ProblemGenerator, Grader等）不依赖任何CLI类
- 领域模型层完全不依赖任何外部层

### 5.5 使用的重构手法

本次重构严格遵循 Martin Fowler《重构：改善既有代码的设计》中的经典手法：

| 重构手法 | 英文名称 | 应用位置 | 具体改动 | 代码实现位置 |
|----------|----------|----------|----------|--------------|
| **提炼接口** | Extract Interface | `IConsole` | 从 `MenuController` 中提取 I/O 抽象，创建 `ConsoleUI` 实现 | `src/interfaces/console.py:5` (IConsole), `src/cli/console_ui.py:8` (ConsoleUI) |
| **提炼类** | Extract Class | `InteractiveSession` | 从功能3/6中提取交互式答题循环为独立类 | `src/cli/interactive_session.py:8` (InteractiveSession), `:18` (run_session) |
| **提炼类** | Extract Class | `ResultPresenter` | 从功能4/6中提取成绩展示格式化为独立类 | `src/cli/result_presenter.py:8` (ResultPresenter), `:14` (show_grading_result), `:37` (show_practice_completed) |
| **提炼类** | Extract Class | `FileSelector` | 从功能2/3/4/6中提取文件选择模式为独立类 | `src/cli/file_selector.py:12` (FileSelector), `:19` (select_exercise_book), `:29` (select_practice_record), `:40` (_select_from_files) |
| **提炼函数** | Extract Method | `MenuController` | `_prompt_count()` — 提取题目数量输入逻辑 | `src/cli/menu_controller.py:263` |
| **提炼函数** | Extract Method | `MenuController` | `_find_book_by_name()` — 提取习题集查找逻辑 | `src/cli/menu_controller.py:271` |
| **提炼函数** | Extract Method | `MenuController` | `_build_books_cache()` — 提取批量加载逻辑 | `src/cli/menu_controller.py:295` |
| **移除死代码** | Remove Dead Code | `Grader` | 移除无调用的 `parse_answers_text`/`parse_answers_csv` 方法 | `src/services/grader.py:1-51`（方法已删除，从98行精简至51行） |
| **以函数取代内联代码** | Replace Inline Code with Function Call | `ErrorReviewGenerator`, `StatisticsAnalyzer` | 提取 `calculate_score` 替代两处重复的评分lambda | `src/services/score_calculator.py:5` (定义), `src/services/error_review.py:78` (调用), `src/services/statistics_analyzer.py:81` (调用) |
| **依赖注入** | Dependency Injection | `MenuController.__init__` | 将硬编码 `new` 改为可选的构造函数参数，支持Mock替换 | `src/cli/menu_controller.py:22-40`（6个可选参数 + `or` 默认值） |
| **引入参数对象** | Introduce Parameter Object | `FileSelector._select_from_files` | 将文件列表、提示信息、加载函数、格式化函数封装为统一选择流程 | `src/cli/file_selector.py:40-74`（5个参数统一控制选择流程） |

**应用的面向对象设计原则：**

| 原则 | 缩写 | 体现 |
|------|------|------|
| 单一职责原则 | SRP | `MenuController` 从7职责缩减为2职责；每个新类各司一职 |
| 开放封闭原则 | OCP | `IProblemGenerator` 策略接口支持扩展新题型而无需修改 `ProblemGenerator` |
| 里氏替换原则 | LSP | `AdditionStrategy`/`SubtractionStrategy` 可完全替换 `IProblemGenerator`，已有LSP测试验证 |
| 接口隔离原则 | ISP | `IConsole`（4方法）、`IStorage`（7方法）、`IProblemGenerator`（2方法）各自精简 |
| 依赖倒转原则 | DIP | `MenuController` 依赖 `IConsole`/`IStorage` 抽象而非 `ConsoleUI`/`CsvStorage` 具体类 |
| 最少知识原则 | LoD | `MenuController` 仅与直接注入的服务交互，不穿透访问其内部对象 |

### 5.6 打包与交付

```bash
# 一键构建独立可执行文件
bash build.sh

# 构建产物位置
dist/oral-math-practice/oral-math-practice   # arm64 原生可执行文件 (~938KB)
dist/oral-math-practice/_internal/            # Python运行时 + 依赖

# 交付方式：将整个 dist/oral-math-practice/ 文件夹拷贝到目标机器
# 目标机器无需安装 Python 或任何依赖，直接运行即可
```

### 5.7 测试覆盖

```
重构前: 83个测试用例 (7个测试文件)
重构后: 123个测试用例 (12个测试文件, +48%)

新增测试文件:
  tests/test_console_ui.py           -- IConsole接口 + ConsoleUI实现
  tests/test_interactive_session.py  -- 答题会话（含MockConsole）
  tests/test_result_presenter.py     -- 成绩展示格式化
  tests/test_file_selector.py        -- 文件选择器（含MockConsole）
  tests/test_score_calculator.py     -- 得分计算工具函数

运行: python3 -m pytest tests/ -v
```

---

## 六、任务7：GUI 软件构造 — CustomTkinter 图形界面升级

### 6.1 GUI 架构核心定义

本阶段将 CLI 命令行交互**全面升级为 CustomTkinter 图形用户界面（GUI）**。底层 Model/Service/Storage 层代码**零改动**。

#### 视图与逻辑分离（MVC/MVP 思想）

| 层级 | 职责 | 文件 |
|------|------|------|
| **View (视图)** | CTk 组件布局、样式、事件绑定 | `MainWindow`, `BasePage`, 6 个 Page 类 |
| **Controller (控制器)** | GUI 事件响应编排、调用 Service 层 | `GUIController` |
| **Model (模型)** | 领域对象、业务逻辑（零改动） | `Formula`, `ExerciseBook`, `PracticeRecord` 等 |
| **Observer (观察者)** | 练习会话状态变化 → 自动刷新 UI | `ExerciseSession`, `ScoreCard`, `TimerTracker` 等 |

**关键代码证据：**
- `src/gui/gui_controller.py:29-64` — `GUIController` 聚合所有 Service 依赖，Page 通过它访问业务逻辑
- `src/gui/base_page.py:21-28` — `BasePage` 持有 `controller: GUIController` 引用，子类仅负责 UI 渲染
- `src/gui/practice_page.py:226-232` — `PracticePage._on_submit()` 调用 `self._session.submit_answer(answer)`，业务逻辑全在 `ExerciseSession` 中

#### 事件驱动编程（Event-Driven Programming）

| 事件类型 | 触发源 | 处理方式 | 代码位置 |
|----------|--------|----------|----------|
| **按钮点击 (Click Event)** | `CTkButton` | `command=self._on_generate` | `generate_page.py:89` |
| **菜单选择 (OptionMenu Change)** | `CTkOptionMenu` | `command=self._on_book_selected` | `browse_page.py:71` |
| **键盘回车 (Return Key)** | `CTkEntry` | `bind("<Return>", lambda e: self._on_submit())` | `practice_page.py:107` |
| **窗口加载 (on_enter)** | `MainWindow._show_page()` | `page.on_enter()` 刷新数据 | `main_window.py:127` |
| **窗口关闭 (on_leave)** | `MainWindow._show_page()` | `page.on_leave()` 清理 Timer/Observer | `main_window.py:122` |
| **定时器 (Timer Tick)** | `self.after(1000, self._tick)` | `session.tick_timer()` → `notify("TIMER_TICK")` | `practice_page.py:195-200` |
| **错误对话框 (Error Dialog)** | `BasePage.show_error()` | `CTkToplevel` 模态弹窗 | `base_page.py:45-56` |

### 6.2 GUI 框架选择

**选定:** **CustomTkinter** (`customtkinter==5.2.2`)

| 评估维度 | CustomTkinter | Tkinter (原生) | PyQt5 |
|----------|---------------|---------------|-------|
| 视觉风格 | 现代圆角 + 主题色彩 + Dark/Light 模式 | 1990年代原生控件 | 原生系统风格 |
| 依赖大小 | ~2MB | 0（Python内置） | ~80MB |
| 学习曲线 | 低（与 Tkinter API 完全兼容） | 低 | 高 |
| 组件丰富度 | 按钮/输入框/下拉/进度条/滚动帧 | 基础完整 | 非常丰富 |
| 跨平台 | macOS/Windows/Linux | 原生跨平台 | macOS/Windows/Linux |

### 6.3 窗口结构设计

#### MainWindow（主窗口）

```
┌──────────────────────────────────────────────────┐
│  ┌──────────┐  ┌────────────────────────────────┐ │
│  │  口算练习  │  │       Content Area              │ │
│  │  小学数学  │  │   (CTkFrame, 动态切换 Page)       │ │
│  │  ──────── │  │                                │ │
│  │  ⚡ ① 生成 │  │   [当前显示的页面组件]             │ │
│  │  📋 ② 浏览 │  │                                │ │
│  │  ✏️ ③ 录入 │  │                                │ │
│  │  ✓  ④ 批改 │  │                                │ │
│  │  🎮 ⑤ 练习 │  │                                │ │
│  │  📊 ⑥ 统计 │  │                                │ │
│  └──────────┘  └────────────────────────────────┘ │
│  Sidebar (200px)      Content (自适应)              │
└──────────────────────────────────────────────────┘
```

**代码位置:** `src/gui/main_window.py:37-131`

#### 6 个功能页面

| # | 页面类 | 核心 GUI 组件 | 对应功能 |
|---|--------|-------------|---------|
| ① | `GeneratePage` | `CTkOptionMenu`(题型), `CTkEntry`(数量), `CTkButton`(生成), `CTkLabel`(状态) | 批量生成练习题 |
| ② | `BrowsePage` | `CTkScrollableFrame`(文件列表), `CTkTextbox`(预览), `CTkButton`(刷新) | 浏览已保存习题集 |
| ③ | `AnswerEntryPage` | `CTkOptionMenu`(选习题), `CTkEntry`(姓名), 动态 `CTkEntry` 列表(逐题答案), `CTkButton`(保存) | 录入学生答案 |
| ④ | `GradePage` | `CTkScrollableFrame`(待批改列表), `CTkButton`(逐个/全部批改), `CTkTextbox`(结果) | 批改操练记录 |
| ⑤ | `PracticePage` | `CTkOptionMenu`(选习题), `CTkLabel`(题目+倒计时), `CTkProgressBar`(进度), `CTkEntry`(答案), `CTkButton`(提交) | 交互式练习 |
| ⑥ | `StatsPage` | `CTkOptionMenu`(选学生), 统计卡片, `CTkScrollableFrame`(错题), `CTkButton`(导出) | 统计&错题重练 |

### 6.4 GUI 交互设计原则应用

在 GUI 环境下，重新审视并应用 5 项核心交互设计原则：

#### 1. 一致性原则 (Consistency)

| 应用点 | 具体体现 | 代码位置 |
|--------|----------|----------|
| **统一字体层级** | 标题 22px bold、标签 13-14px、正文 11-12px | `generate_page.py:30-36` |
| **统一间距系统** | 所有页面使用 `padx=24, pady=8/16` 标准间距 | 各 Page 的 `.grid()` 调用 |
| **统一色彩语义** | 成功=green/lightgreen, 错误=red/lightcoral, 提示=gray50/gray60 | `generate_page.py:117-126` |
| **统一对话框** | 所有错误/信息提示使用 `BasePage.show_error()`/`show_info()` | `base_page.py:45-56` |

#### 2. 反馈性原则 (Feedback)

| 反馈类型 | 触发场景 | GUI 表现形式 | 代码位置 |
|----------|----------|-------------|----------|
| **操作成功反馈** | 生成题集完成 | 绿色状态标签 "✅ 成功！已生成 50 道题目" | `generate_page.py:117-120` |
| **即时判题反馈** | 提交答案后 | 绿色 "✅ 正确！" 或红色 "❌ 错误！正确答案是..." | `practice_page.py:261-268` |
| **进度反馈** | 练习进行中 | `CTkProgressBar` + "进度: 3/10" 标签 | `practice_page.py:249-254` |
| **倒计时反馈** | 练习每秒更新 | "⏱ 02:35" 格式计时器 | `practice_page.py:258` |
| **操作中状态** | 生成/批改进行中 | 按钮变为 disabled + "生成中..." / "批改中..." | `generate_page.py:113-114` |
| **错误定位反馈** | 答案格式非法 | 红色提示"请输入有效的整数"，不清空输入框 | `practice_page.py:228-232` |
| **正向激励反馈** | 全部答对 | "🎉 练习完成！" 大标题 + 满分展示 | `practice_page.py:286-292` |

#### 3. 容错性原则 (Error Tolerance)

| 容错机制 | GUI 实现方式 | 代码位置 |
|----------|-------------|----------|
| **数字输入校验** | `CTkEntry` 输入时实时检查，非整数弹出错误对话框 | `practice_page.py:226-232` |
| **数量范围限制** | 1-200 范围检查，非法值弹出 `show_error()` | `generate_page.py:109-111` |
| **空输入防护** | 答案为空时提示"请输入答案"（橙色警告），不提交 | `practice_page.py:224-227` |
| **习题集选择防护** | 未选择习题集时按钮 disabled，`on_enter` 自动刷新列表 | `answer_entry_page.py:92` |
| **学生姓名默认值** | 姓名为空时默认使用"小明" | `practice_page.py:177` |
| **对话框防护** | 错误对话框 `grab_set()` 强制用户点击确定后才能继续操作 | `base_page.py:49` |
| **部分提交容错** | 录入答案时跳过空题继续保存，提示"⚠️ 有部分题目未作答" | `answer_entry_page.py:155-157` |

#### 4. 简洁性原则 (Simplicity)

| 简化手段 | GUI 实现 | 代码位置 |
|----------|---------|----------|
| **侧边栏一键导航** | 6 个导航按钮 + 图标，点击即切换页面 | `main_window.py:99-115` |
| **下拉菜单替代记忆** | `CTkOptionMenu` 列出所有可用习题集/题型 | `generate_page.py:64-72` |
| **默认值减少输入** | 题目数量默认50、学生姓名默认"小明" | `generate_page.py:76`, `practice_page.py:177` |
| **自动保存** | 生成题集和练习完成后自动调用 `save_record()` | `generate_page.py:115`, `practice_page.py:303` |
| **结果一目了然** | 批改结果在右侧 `CTkTextbox` 清晰展示 | `grade_page.py:164-179` |

#### 5. 可见性原则 (Visibility)

| 可见性要素 | GUI 实现 | 代码位置 |
|-----------|---------|----------|
| **状态栏实时刷新** | 答题时顶部信息栏持续更新进度/计时/得分 | `practice_page.py:246-259` |
| **侧边栏高亮当前页** | 当前活动导航按钮高亮显示（灰色背景） | `main_window.py:121-129` |
| **统计数据可视化** | 4 个统计卡片（总练习次数/平均分/总错题数/学生数） | `stats_page.py:131-143` |
| **文件预加载** | `on_enter()` 自动刷新文件列表 | `browse_page.py:84-85` |

### 6.5 观察者模式在本项目中的具体落地方案

#### 接口定义

```python
# src/observers/interfaces.py
class IObserver(ABC):
    def update(self, event_type: str, data: dict) -> None: ...

class IObservable(ABC):
    def attach(self, observer: IObserver) -> None: ...
    def detach(self, observer: IObserver) -> None: ...
    def notify(self, event_type: str, data: dict) -> None: ...
```

#### 具体实现关系

```
IObservable                  IObserver
    ▲                           ▲
    │                           │
ExerciseSession ──notify──► ScoreCard
    │                    ► TimerTracker
    │                    ► ProgressTracker
    │                    ► QuestionDisplay
    │
    └── 5种事件类型:
        SESSION_STARTED  → {total, student_name, book_name}
        QUESTION_CHANGED → {index, formula_text}
        TIMER_TICK       → {elapsed_seconds}
        ANSWER_SUBMITTED → {index, is_correct, student_answer, correct_answer, formula_text}
        SESSION_COMPLETED → {result: GradedResult}
```

#### 事件流转流程（以答题为例）

```
用户输入答案 → 按回车
    │
    ▼
PracticePage._on_submit()
    │ 调用
    ▼
ExerciseSession.submit_answer(15)
    │ 1. 判题（correct_answer vs student_answer）
    │ 2. 更新 correct_count / wrong_count
    │ 3. 创建 AnswerEntry 记录
    │ 4. notify("ANSWER_SUBMITTED", {...})
    │      ├──► ScoreCard.update()    → correct/wrong 计数更新
    │      └──► (其他 Observer 忽略此事件)
    │ 5. notify("QUESTION_CHANGED", {...})
    │      ├──► ProgressTracker.update() → current_index 更新
    │      └──► QuestionDisplay.update()  → formula_text 更新
    │
    ▼
PracticePage._refresh_all_widgets()
    ├── _refresh_question()   → 更新题目标签
    ├── _refresh_progress()   → 更新进度条
    ├── _refresh_score()      → 更新正确/错误计数
    └── _refresh_feedback()   → 显示 ✅/❌ 反馈
```

**关键代码位置：**
- 会话创建与 Observer 挂载：`src/gui/practice_page.py:182-189`
- `submit_answer` 通知流程：`src/observers/exercise_session.py:68-101`
- UI 刷新方法集：`src/gui/practice_page.py:246-268`

#### 适用范围

观察者模式**仅用于交互练习页面（⑤ PracticePage）**。其他页面（生成、浏览、录入、批改、统计）的操作是同步的（点击 → 执行 → 显示结果），使用直接方法调用即可，无需引入观察者。

### 6.6 案例构造的 UML 类图（Mermaid）

```mermaid
classDiagram
    direction TB

    %% ── 接口层 ──
    class IObserver {
        <<interface>>
        +update(event_type, data) None
    }
    class IObservable {
        <<interface>>
        +attach(observer) None
        +detach(observer) None
        +notify(event_type, data) None
    }

    %% ── 观察者层 ──
    class ExerciseSession {
        +current_index: int
        +elapsed_seconds: int
        +correct_count: int
        +wrong_count: int
        +is_completed: bool
        +start() None
        +submit_answer(answer) None
        +tick_timer() None
        +get_current_formula() Formula
        +get_graded_result() GradedResult
    }
    class ScoreCard {
        +correct: int
        +wrong: int
        +update(event_type, data) None
    }
    class TimerTracker {
        +elapsed_seconds: int
        +formatted: str
        +update(event_type, data) None
    }
    class ProgressTracker {
        +current_index: int
        +fraction: float
        +update(event_type, data) None
    }
    class QuestionDisplay {
        +formula_text: str
        +update(event_type, data) None
    }

    %% ── GUI 层 ──
    class MainWindow {
        -_controller: GUIController
        -_pages: Dict
        +run() None
    }
    class BasePage {
        <<abstract>>
        +controller: GUIController
        +build_ui()* None
        +on_enter() None
        +on_leave() None
    }
    class GUIController {
        +on_generate(count, type) ExerciseBook
        +load_exercise_book(filename) ExerciseBook
        +on_grade(record, book) GradedResult
        +create_exercise_session(book, name) ExerciseSession
    }
    class GeneratePage { +build_ui() }
    class BrowsePage { +build_ui() }
    class AnswerEntryPage { +build_ui() }
    class GradePage { +build_ui() }
    class PracticePage {
        -_session: ExerciseSession
        -_score: ScoreCard
        +on_enter() +on_leave()
    }
    class StatsPage { +build_ui() }

    %% ── 业务层（不变）──
    class ProblemGenerator
    class Grader
    class CsvStorage

    %% ── 继承/实现关系 ──
    IObservable <|.. ExerciseSession : implements
    IObserver <|.. ScoreCard : implements
    IObserver <|.. TimerTracker : implements
    IObserver <|.. ProgressTracker : implements
    IObserver <|.. QuestionDisplay : implements
    BasePage <|-- GeneratePage
    BasePage <|-- BrowsePage
    BasePage <|-- AnswerEntryPage
    BasePage <|-- GradePage
    BasePage <|-- PracticePage
    BasePage <|-- StatsPage

    %% ── 组合/聚合关系 ──
    MainWindow *-- BasePage : pages
    MainWindow --> GUIController
    BasePage --> GUIController : controller
    PracticePage --> ExerciseSession : creates & observes
    PracticePage *-- ScoreCard : observer
    PracticePage *-- TimerTracker : observer
    PracticePage *-- ProgressTracker : observer
    PracticePage *-- QuestionDisplay : observer
    GUIController --> ProblemGenerator
    GUIController --> Grader
    GUIController --> CsvStorage
```

**关系符号说明：**
- `..▷` (实现) — 接口实现
- `--▷` (继承) — 类继承
- `◆--` (组合) — 生命周期绑定
- `◇--` (聚合) — 弱依赖

### 6.7 静态程序分析与防御性编程（GUI 环境）

在 GUI 环境下重新审视五维故障防范：

#### 6.7.1 控制故障 (Control Faults) — GUI 组件级防护

| 防御手段 | 具体实现 | 代码位置 |
|----------|---------|----------|
| **按钮状态锁** | 生成/批改进行中设置 `state="disabled"`，防止重复点击触发 | `generate_page.py:113` |
| **输入合法校验** | 答案输入 `try/except ValueError`，非整数弹出错误对话框 | `practice_page.py:226-232` |
| **数量范围限制** | 1-200 范围检查，非法值拒绝并提示 | `generate_page.py:109-111` |
| **空选择防护** | 下拉菜单未选择时按钮 disabled，防止空操作 | `answer_entry_page.py:92` |
| **会话状态机校验** | `submit_answer` 前检查 `is_completed`/`current_index`/`is_paused` | `exercise_session.py:73-77` |
| **未开始/已完成/暂停防护** | 状态机三重检查：not started / already completed / paused | `exercise_session.py:73-77` |

#### 6.7.2 输入/输出故障 (Input/Output Faults) — GUI 对话框防护

| 防御手段 | 具体实现 | 代码位置 |
|----------|---------|----------|
| **模态错误对话框** | `CTkToplevel` + `grab_set()` + `transient()` 锁住父窗口 | `base_page.py:45-56` |
| **文件加载失败提示** | `try/except` 捕获异常后调 `show_error("加载失败", str(e))` | `browse_page.py:106-108` |
| **保存失败提示** | 存储层异常在 Page 层被捕获并以对话框展示 | `answer_entry_page.py:160-164` |
| **习题集不存在提示** | 下拉菜单为空时显示"(无习题集)" | `browse_page.py:90-93` |

#### 6.7.3 存储管理故障 (Storage Management Faults) — 组件生命周期

| 防御手段 | 具体实现 | 代码位置 |
|----------|---------|----------|
| **Timer 清理** | `on_leave()` 中调用 `_stop_timer()` 取消 `after()` 回调 | `practice_page.py:144-147` |
| **Observer 解绑** | `on_leave()` 中调用 `session.detach_all()` 清理观察者引用 | `practice_page.py:145-146` |
| **Session 释放** | `on_leave()` 中 `self._session = None` 防止悬垂引用 | `practice_page.py:147` |
| **页面懒加载** | `MainWindow._show_page()` 中仅首次访问时创建 Page | `main_window.py:143` |
| **旧页面遗忘** | 切换页面时 `pack_forget()` 而非 `destroy()`，保持页面状态 | `main_window.py:123` |
| **子组件递归清理** | `_build_answer_grid()` 等重建方法中 `for child in ...winfo_children(): child.destroy()` | `answer_entry_page.py:105-106` |

### 6.8 GUI 自动化/单元测试策略

#### 测试分层策略

```
┌─────────────────────────────────────────────┐
│  L3: GUI 集成测试 (手动/截图对比)              │
│  验证: 窗口正常显示、交互流程完整               │
├─────────────────────────────────────────────┤
│  L2: 观察者/Observer 集成测试 (pytest)         │
│  验证: ExerciseSession + Observer 事件流      │
│  文件: test_exercise_session.py (23 tests)    │
│        test_practice_page.py (6 tests)       │
├─────────────────────────────────────────────┤
│  L1: 控制器/业务逻辑测试 (pytest)               │
│  验证: GUIController 编排逻辑、Service 层      │
│  文件: test_gui_controller.py (10 tests)      │
│        test_generate_page.py (7 tests)        │
│        test_grader.py, test_formula.py 等     │
└─────────────────────────────────────────────┘
```

#### L1: 控制器逻辑测试（白盒）

```python
# tests/test_gui_controller.py
# 通过注入 Mock Storage 验证 GUIController 编排逻辑
def test_generate_and_save(self, temp_storage):
    controller = GUIController(storage=temp_storage)  # 注入临时目录 CsvStorage
    filepath = controller.on_generate_and_save(count=5, problem_type="addition")
    assert os.path.isfile(filepath)
```

**特点：** 不依赖 CTk 组件，直接测试业务编排层。

#### L2: 观察者集成测试（白盒）

```python
# tests/test_exercise_session.py
# 验证 ExerciseSession + 4 个 Observer 组件的事件流
def test_full_session_flow_with_observers(self, session, small_book):
    score = ScoreCard()
    session.attach(score)
    session.attach(TimerTracker())
    session.attach(ProgressTracker())
    session.start()
    session.submit_answer(3)  # correct
    assert score.correct == 1
```

**特点：** 测试 Observer 模式的事件通知机制，无需启动 GUI。

#### L3: GUI 交互行为测试（黑盒/驱动测试）

| 测试方案 | 适用场景 | 工具 |
|----------|---------|------|
| **手动冒烟测试** | 核心流程验证（生成→浏览→录入→批改→练习→统计） | 人工操作 |
| **Tkinter 事件驱动测试** | 模拟按钮点击、键盘输入、菜单选择 | `widget.event_generate()` / `widget.invoke()` |
| **截图对比测试** | 验证页面布局无回归 | `PIL.ImageGrab` |
| **CI 跳过 GUI 测试** | 无显示器服务器环境 | `@pytest.mark.skipif(not os.environ.get("DISPLAY"))` |

#### 测试覆盖统计

```
任务6重构后: 127 个测试用例 (12 个测试文件)
任务7 GUI后: 169 个测试用例 (15 个测试文件, +33%)

新增测试:
  tests/test_exercise_session.py    -- 观察者接口 + ExerciseSession + SessionObserver (23 tests)
  tests/test_gui_controller.py      -- GUIController 编排逻辑 (10 tests)
  tests/test_generate_page.py       -- 生成页面业务逻辑 (7 tests)
  tests/test_practice_page.py       -- 观察者集成 + 会话流程 (6 tests)

原有业务逻辑测试零退化: 全部保持绿条
```

### 6.9 工程规范与 Git 管理

#### 命名规范

| 类别 | 规范 | 示例 |
|------|------|------|
| **GUI Page 类** | `XxxPage` 后缀 | `GeneratePage`, `PracticePage` |
| **事件处理方法** | `_on_xxx` 前缀 | `_on_generate()`, `_on_submit()` |
| **UI 构建方法** | `_build_xxx` 前缀 | `_build_sidebar()`, `_build_answer_grid()` |
| **刷新方法** | `_refresh_xxx` 前缀 | `_refresh_file_list()`, `_refresh_all_widgets()` |
| **私有组件** | `_xxx` 下划线前缀 | `self._generate_btn`, `self._status_label` |
| **Observer 组件** | 名词短语 | `ScoreCard`, `TimerTracker`, `ProgressTracker` |

