# GUI 软件构造 — 设计规格说明书

**日期:** 2026-05-31  
**任务:** 任务7 — CLI 升级为 GUI  
**GUI 框架:** CustomTkinter

---

## 1. 架构概览

遵循 MVC/MVP 分离原则，新建 `gui/` 和 `observers/` 两个包承载 GUI 表现层。底层 Model、Service、Strategy、Storage 层代码**零改动**，仅通过 GUIController 聚合调用。

```
GUI 层（新建）:   MainWindow → 6 Pages + GUIController
观察者层（新建）: IObserver/IObservable + ExerciseSession + SessionObservers
────────────────── 零改动边界 ──────────────────
业务层（不变）:   ProblemGenerator / Grader / ErrorReviewGenerator / StatisticsAnalyzer
数据层（不变）:   CsvStorage (IStorage)
领域层（不变）:   Formula / ExerciseBook / PracticeRecord / AnswerEntry / GradedResult
策略层（不变）:   AdditionStrategy / SubtractionStrategy (IProblemGenerator)
```

## 2. GUI 框架

**选定:** CustomTkinter  
**理由:** 现代化圆角组件 + 主题色彩 + 轻量依赖(~2MB) + 与 Tkinter 标准库完全兼容  
**安装:** `pip install customtkinter`

## 3. 窗口结构

### MainWindow
- 继承 `CTk`，应用程序唯一顶层窗口
- 左侧边栏（180px 固定宽度）：6 个导航按钮 + Logo 区域
- 右侧内容区（自适应）：`CTkFrame` 容器，动态切换 Page

### 6 个功能页面（均继承 BasePage → CTkFrame）

| # | 页面类 | 核心组件 | 对应 CLI 功能 |
|---|--------|---------|-------------|
| ① | GeneratePage | CTkOptionMenu(题型), CTkEntry(数量), CTkButton(生成), CTkProgressBar | 菜单 [1] |
| ② | BrowsePage | CTkScrollableFrame(文件列表), CTkTextbox(预览), CTkButton(打印) | 菜单 [2] |
| ③ | AnswerEntryPage | CTkOptionMenu(选习题), CTkEntry(姓名), 动态 CTkEntry 列表(逐题答案) | 菜单 [3] |
| ④ | GradePage | CTkScrollableFrame(待批改列表), CTkButton(逐个/全部批改), 结果表格 | 菜单 [4][5] |
| ⑤ | PracticePage | CTkOptionMenu(选习题), CTkLabel(题目+倒计时), CTkEntry(答案), ScoreBoard | 菜单 [6] |
| ⑥ | StatsPage | CTkOptionMenu(选学生), CTkLabel(统计数字), 错题列表, CTkButton(导出错题) | 扩展 |

### BasePage 抽象基类
```python
class BasePage(CTkFrame, ABC):
    controller: "GUIController"
    def on_enter(self) -> None: ...   # 页面显示时调用
    def on_leave(self) -> None: ...   # 页面隐藏时调用（清理 Observer/Timer）
```

## 4. 观察者模式设计

### 接口定义

```python
class IObserver(ABC):
    def update(self, event_type: str, data: dict) -> None: ...

class IObservable(ABC):
    def attach(self, observer: IObserver) -> None: ...
    def detach(self, observer: IObserver) -> None: ...
    def notify(self, event_type: str, data: dict) -> None: ...
```

### 具体实现

**ExerciseSession** (IObservable) — 管理一次交互练习的完整状态：
- 状态：current_index, formula, elapsed_seconds, correct_count, wrong_count
- 方法：start(), submit_answer(int), next_question(), pause(), resume()
- Timer 使用 `root.after(1000, callback)` 而非独立线程

**5 种事件类型**：

| 事件 | 触发时机 | 数据 |
|------|---------|------|
| SESSION_STARTED | 练习开始 | total, student_name |
| QUESTION_CHANGED | 切换到下一题 | index, formula_text |
| TIMER_TICK | 每秒触发 | elapsed_seconds |
| ANSWER_SUBMITTED | 提交答案后 | is_correct, correct_answer, student_answer |
| SESSION_COMPLETED | 全部完成 | GradedResult |

**GUI Observer 组件**（均实现 IObserver，仅更新自身）：
- QuestionDisplay — 更新题目文本
- TimerLabel — 更新倒计时
- ProgressBar — 更新进度
- ScoreBoard — 更新正确/错误计数
- FeedbackToast — 显示临时正确/错误提示

### 适用范围
观察者模式**仅用于交互练习页面（⑤ PracticePage）**。其他页面（生成、浏览、录入、批改、统计）的操作是同步的（点击→执行→显示结果），使用直接方法调用即可，无需引入观察者。

## 5. GUIController

替代原有 MenuController，作为 GUI 下的编排器：

```
GUIController
  ├── _generator: ProblemGenerator
  ├── _grader: Grader
  ├── _analyzer: StatisticsAnalyzer
  ├── _error_review: ErrorReviewGenerator
  ├── _storage: IStorage (CsvStorage)
  ├── _session: Optional[ExerciseSession]
  ├── show_page(name) → None
  ├── on_generate(type, count) → ExerciseBook
  ├── on_start_practice(book, student) → None
  ├── on_submit_answer(answer) → bool
  └── on_grade(record, book) → GradedResult
```

## 6. 防御性编程

### 输入故障防护
- CTkEntry 设置 `validate="digit"` 限制数字输入（题目数量、答案字段）
- 自定义 `validatecommand` 正则过滤，仅允许数字和负号
- 必填字段为空时弹出 `CTkToplevel` 错误 Dialog
- "开始"按钮在未满足前置条件时 disabled=True（如未选习题集）

### 存储管理故障防护
- Observer 持有 Observable 的弱引用（`weakref.ref`），防止循环引用
- Timer 的 `after_id` 在 `stop()`/页面切换时调用 `after_cancel()`
- BasePage.on_leave() 中强制清理 Observer 绑定
- 窗口关闭事件中遍历清理 CTkImage/CTkFont 资源

### 控制故障防护
- 批量操作（生成、批改）使用 `after()` 分片执行，保持 UI 响应
- 所有文件 I/O 包裹 try/except，异常通过 Dialog 展示
- Service 层保持原有 Design by Contract（assert 前置/后置条件）

## 7. 测试策略

### L1: 单元测试（保持不变）
- 现有 14 个测试文件 ~100 用例
- 覆盖 Model、Service、Strategy、Storage
- pytest 运行，无 GUI 依赖，CI 友好

### L2: Presenter 测试（新增）
- 测试 GUIController 编排逻辑
- 测试 ExerciseSession 通知链（Mock IObserver 验证事件序列）
- 测试 Observer 绑定/解绑/通知正确性
- 无 GUI 依赖，pytest 运行

### L3: GUI 驱动测试（新增）
- 直接实例化 CTk Widget（无需 X Server）
- 模拟用户交互：插入文本、点击按钮、触发事件
- 验证：输入验证规则、按钮 enable/disable 状态、Dialog 弹出
- 验证：页面切换时 Observer/Timer 的正确清理

## 8. Mermaid UML 类图

```mermaid
classDiagram
    %% ── GUI Layer ──
    class MainWindow {
        +sidebar_frame: CTkFrame
        +content_frame: CTkFrame
        +navigate_to(name)
    }
    class BasePage {
        <<abstract>>
        +controller: GUIController
        +on_enter()
        +on_leave()
    }
    class GeneratePage {
        +on_generate_click()
    }
    class BrowsePage {
        +on_file_select()
    }
    class AnswerEntryPage {
        +on_submit_answers()
    }
    class GradePage {
        +on_grade_one()
        +on_grade_all()
    }
    class PracticePage {
        +on_start_practice()
        +on_submit_answer()
    }
    class StatsPage {
        +on_export_wrong()
    }
    class GUIController {
        -_generator: ProblemGenerator
        -_grader: Grader
        -_storage: IStorage
        -_session: ExerciseSession
        +show_page(name)
        +on_generate(type, count)
        +on_start_practice(book, student)
        +on_submit_answer(answer)
        +on_grade(record, book)
    }

    %% ── Observer Layer ──
    class IObserver {
        <<interface>>
        +update(event_type, data)
    }
    class IObservable {
        <<interface>>
        +attach(observer)
        +detach(observer)
        +notify(event_type, data)
    }
    class ExerciseSession {
        +current_index: int
        +elapsed_seconds: int
        +correct_count: int
        +wrong_count: int
        +start()
        +submit_answer(ans)
        +next_question()
        +pause()
        +resume()
    }
    class QuestionDisplay {
        +update(event_type, data)
    }
    class TimerLabel {
        +update(event_type, data)
    }
    class ProgressBar {
        +update(event_type, data)
    }
    class ScoreBoard {
        +update(event_type, data)
    }

    %% ── Service Layer (unchanged) ──
    class ProblemGenerator {
        +generate_exercise_book(count, type, unique)
    }
    class Grader {
        +grade_practice(record, book)
    }
    class ErrorReviewGenerator {
        +generate_from_record(record)
        +generate_from_records(records, name)
    }
    class StatisticsAnalyzer {
        +analyze(records)
        +find_weakest_exercise(records, name)
    }
    class IProblemGenerator {
        <<interface>>
        +generate()
    }
    class AdditionStrategy
    class SubtractionStrategy
    class IStorage {
        <<interface>>
        +save_exercise_book()
        +load_exercise_book()
        +save_practice_record()
        +load_practice_record()
        +list_exercise_books()
        +list_practice_records()
    }
    class CsvStorage

    %% ── Model Layer (unchanged) ──
    class Formula {
        +operand_a: int
        +operand_b: int
        +operator: str
        +get_answer()
    }
    class ExerciseBook {
        +name: str
        +problem_type: str
        +add(formula)
        +__iter__()
    }
    class PracticeRecord {
        +student_name: str
        +status: str
        +add_entry(entry)
    }
    class AnswerEntry {
        +index: int
        +formula: Formula
        +student_answer: int
        +is_correct: bool
    }
    class GradedResult {
        +total: int
        +correct: int
        +wrong_entries: list
        +score_percent: float
    }

    %% ── Relationships ──
    MainWindow "1" *-- "1" GUIController : composition
    MainWindow "1" *-- "6" BasePage : composition
    BasePage <|-- GeneratePage : inherits
    BasePage <|-- BrowsePage : inherits
    BasePage <|-- AnswerEntryPage : inherits
    BasePage <|-- GradePage : inherits
    BasePage <|-- PracticePage : inherits
    BasePage <|-- StatsPage : inherits

    IObservable <|.. ExerciseSession : implements
    IObserver <|.. QuestionDisplay : implements
    IObserver <|.. TimerLabel : implements
    IObserver <|.. ProgressBar : implements
    IObserver <|.. ScoreBoard : implements
    ExerciseSession "1" --> "*" IObserver : notifies
    PracticePage "1" *-- "5" IObserver : composition
    PracticePage ..> ExerciseSession : creates/uses

    GUIController --> ProblemGenerator : uses
    GUIController --> Grader : uses
    GUIController --> StatisticsAnalyzer : uses
    GUIController --> ErrorReviewGenerator : uses
    GUIController --> IStorage : uses
    GUIController --> ExerciseSession : manages

    IStorage <|.. CsvStorage : implements
    IProblemGenerator <|.. AdditionStrategy : implements
    IProblemGenerator <|.. SubtractionStrategy : implements
    ProblemGenerator --> IProblemGenerator : uses

    ExerciseBook *-- Formula : contains
    PracticeRecord *-- AnswerEntry : contains
    AnswerEntry --> Formula : references
    Grader ..> GradedResult : returns
    Grader ..> PracticeRecord : mutates
    PracticeRecord ..> ExerciseBook : matched against
```

## 9. 文件变更清单（调整后）

### 新建文件
```
src/gui/__init__.py
src/gui/main_window.py
src/gui/base_page.py
src/gui/generate_page.py
src/gui/browse_page.py
src/gui/answer_entry_page.py
src/gui/grade_page.py
src/gui/practice_page.py
src/gui/stats_page.py
src/gui/gui_controller.py
src/observers/__init__.py
src/observers/interfaces.py
src/observers/exercise_session.py
src/observers/session_observers.py
tests/test_exercise_session.py
tests/test_gui_controller.py
tests/test_practice_page.py
tests/test_generate_page.py
```

### 修改文件
```
src/main.py              — 入口改为启动 MainWindow
```

### 不再使用（保留但不加载）
```
src/cli/*                — CLI 层整体废弃，保留作为历史参考
src/interfaces/console.py — IConsole 接口随 CLI 废弃
```

## 9. 运行方式

```bash
# 安装依赖
pip install customtkinter

# 启动 GUI 应用
python3 -m src.main

# 运行全部测试
python3 -m pytest tests/ -v

# 仅运行非 GUI 单元测试
python3 -m pytest tests/ --ignore=tests/test_practice_page.py --ignore=tests/test_generate_page.py -v
```
