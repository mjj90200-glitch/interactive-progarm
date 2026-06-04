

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

