# GUI 软件构造 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将口算练习软件从 CLI 命令行交互全面升级为 CustomTkinter 图形用户界面，应用观察者模式实现交互式练习的实时反馈，底层业务逻辑层零改动。

**Architecture:** 新建 `src/gui/` 包（6 个 Page + MainWindow + GUIController + BasePage）和 `src/observers/` 包（IObserver/IObservable 接口 + ExerciseSession + SessionObserver 组件）。GUIController 聚合所有 Service 层依赖，Page 通过 GUIController 访问业务逻辑。观察者模式仅用于 PracticePage 的实时状态通知。

**Tech Stack:** Python 3, CustomTkinter, pytest, 现有 Service/Model/Storage 层零改动

---

## 文件清单

### 新建文件
```
src/observers/__init__.py
src/observers/interfaces.py
src/observers/exercise_session.py
src/observers/session_observers.py
src/gui/__init__.py
src/gui/base_page.py
src/gui/main_window.py
src/gui/gui_controller.py
src/gui/generate_page.py
src/gui/browse_page.py
src/gui/answer_entry_page.py
src/gui/grade_page.py
src/gui/practice_page.py
src/gui/stats_page.py
tests/test_exercise_session.py
tests/test_gui_controller.py
tests/test_practice_page.py
tests/test_generate_page.py
```

### 修改文件
```
src/main.py — 入口从 MenuController 改为 MainWindow
```

---

### Task 1: Observer 接口定义

**Files:**
- Create: `src/observers/__init__.py`
- Create: `src/observers/interfaces.py`
- Test: `tests/test_exercise_session.py` (第一部分)

- [ ] **Step 1: Write the failing test for IObserver/IObservable interfaces**

```python
# tests/test_exercise_session.py
"""Tests for observer interfaces and ExerciseSession."""

import pytest
from src.observers.interfaces import IObserver, IObservable


class MockObserver(IObserver):
    """Test double that records all received events."""

    def __init__(self):
        self.received_events = []

    def update(self, event_type: str, data: dict) -> None:
        self.received_events.append((event_type, data))


class MockObservable(IObservable):
    """Minimal concrete implementation for testing the interface."""

    def __init__(self):
        self._observers = []

    def attach(self, observer: IObserver) -> None:
        self._observers.append(observer)

    def detach(self, observer: IObserver) -> None:
        self._observers.remove(observer)

    def notify(self, event_type: str, data: dict) -> None:
        for o in self._observers:
            o.update(event_type, data)


class TestObserverInterfaces:
    """Test the IObserver/IObservable interfaces via mock implementations."""

    def test_attach_and_notify_single_observer(self):
        observable = MockObservable()
        observer = MockObserver()

        observable.attach(observer)
        observable.notify("TEST_EVENT", {"key": "value"})

        assert len(observer.received_events) == 1
        assert observer.received_events[0] == ("TEST_EVENT", {"key": "value"})

    def test_attach_and_notify_multiple_observers(self):
        observable = MockObservable()
        observer1 = MockObserver()
        observer2 = MockObserver()

        observable.attach(observer1)
        observable.attach(observer2)
        observable.notify("EVENT_X", {})

        assert len(observer1.received_events) == 1
        assert len(observer2.received_events) == 1

    def test_detach_stops_notifications(self):
        observable = MockObservable()
        observer = MockObserver()

        observable.attach(observer)
        observable.detach(observer)
        observable.notify("EVENT_Y", {})

        assert len(observer.received_events) == 0

    def test_notify_with_no_observers_does_not_crash(self):
        observable = MockObservable()
        observable.notify("NO_OBSERVERS", {})  # should not raise
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_exercise_session.py::TestObserverInterfaces -v
```
Expected: FAIL — module `src.observers.interfaces` not found

- [ ] **Step 3: Write the interfaces**

```python
# src/observers/__init__.py
"""Observer pattern interfaces and implementations."""
```

```python
# src/observers/interfaces.py
"""Observer pattern interfaces — IObserver and IObservable."""

from abc import ABC, abstractmethod


class IObserver(ABC):
    """Interface for objects that observe state changes."""

    @abstractmethod
    def update(self, event_type: str, data: dict) -> None:
        """Called by the observable when an event occurs.

        Args:
            event_type: One of SESSION_STARTED, QUESTION_CHANGED,
                        TIMER_TICK, ANSWER_SUBMITTED, SESSION_COMPLETED.
            data: Event-specific payload dictionary.
        """


class IObservable(ABC):
    """Interface for objects whose state changes can be observed."""

    @abstractmethod
    def attach(self, observer: IObserver) -> None:
        """Subscribe an observer to state change notifications."""

    @abstractmethod
    def detach(self, observer: IObserver) -> None:
        """Unsubscribe an observer from state change notifications."""

    @abstractmethod
    def notify(self, event_type: str, data: dict) -> None:
        """Notify all attached observers of a state change."""
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python3 -m pytest tests/test_exercise_session.py::TestObserverInterfaces -v
```
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/observers/__init__.py src/observers/interfaces.py tests/test_exercise_session.py
git commit -m "feat: add IObserver/IObservable interfaces with tests

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 2: ExerciseSession — 练习会话核心状态机

**Files:**
- Create: `src/observers/exercise_session.py`
- Modify: `tests/test_exercise_session.py` (追加测试)

- [ ] **Step 1: Write the failing tests for ExerciseSession**

Append to `tests/test_exercise_session.py`:

```python
from src.observers.exercise_session import ExerciseSession
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula


# Fixture: a small exercise book with 3 formulas
@pytest.fixture
def small_book():
    book = ExerciseBook(name="测试题集", problem_type="addition")
    book.add(Formula(1, 2, "+"))   # answer = 3
    book.add(Formula(5, 3, "+"))   # answer = 8
    book.add(Formula(10, 4, "-"))  # answer = 6
    return book


class TestExerciseSession:
    """Test the ExerciseSession observable state machine."""

    def test_session_initial_state(self, small_book):
        session = ExerciseSession(small_book, "小明")
        assert session.current_index == 0    # not started yet
        assert session.total_count == 3
        assert session.student_name == "小明"
        assert session.correct_count == 0
        assert session.wrong_count == 0
        assert session.elapsed_seconds == 0

    def test_start_notifies_observers(self, small_book):
        session = ExerciseSession(small_book, "小明")
        observer = MockObserver()
        session.attach(observer)

        session.start()

        assert session.current_index == 1
        assert observer.received_events[0][0] == "SESSION_STARTED"
        assert observer.received_events[0][1]["total"] == 3

    def test_submit_correct_answer_notifies(self, small_book):
        session = ExerciseSession(small_book, "小明")
        observer = MockObserver()
        session.attach(observer)
        session.start()

        observer.received_events.clear()
        session.submit_answer(3)  # 1+2 = 3, correct

        assert session.correct_count == 1
        assert session.wrong_count == 0
        submitted_events = [e for e in observer.received_events
                            if e[0] == "ANSWER_SUBMITTED"]
        assert len(submitted_events) == 1
        assert submitted_events[0][1]["is_correct"] is True

    def test_submit_wrong_answer_notifies(self, small_book):
        session = ExerciseSession(small_book, "小明")
        observer = MockObserver()
        session.attach(observer)
        session.start()

        observer.received_events.clear()
        session.submit_answer(999)  # wrong

        assert session.correct_count == 0
        assert session.wrong_count == 1
        submitted_events = [e for e in observer.received_events
                            if e[0] == "ANSWER_SUBMITTED"]
        assert len(submitted_events) == 1
        assert submitted_events[0][1]["is_correct"] is False
        assert submitted_events[0][1]["correct_answer"] == 3
        assert submitted_events[0][1]["student_answer"] == 999

    def test_submit_answer_advances_to_next_question(self, small_book):
        session = ExerciseSession(small_book, "小明")
        observer = MockObserver()
        session.attach(observer)
        session.start()

        observer.received_events.clear()
        session.submit_answer(3)  # answer Q1 correctly

        changed_events = [e for e in observer.received_events
                          if e[0] == "QUESTION_CHANGED"]
        assert len(changed_events) == 1
        assert changed_events[0][1]["index"] == 2

    def test_session_completes_after_last_question(self, small_book):
        session = ExerciseSession(small_book, "小明")
        observer = MockObserver()
        session.attach(observer)
        session.start()

        session.submit_answer(3)     # Q1
        session.submit_answer(8)     # Q2
        session.submit_answer(6)     # Q3

        completed_events = [e for e in observer.received_events
                            if e[0] == "SESSION_COMPLETED"]
        assert len(completed_events) == 1
        assert session.is_completed is True

    def test_submit_after_completion_raises(self, small_book):
        session = ExerciseSession(small_book, "小明")
        session.start()
        session.submit_answer(3)
        session.submit_answer(8)
        session.submit_answer(6)

        with pytest.raises(ValueError, match="already completed"):
            session.submit_answer(0)

    def test_cannot_submit_before_start(self, small_book):
        session = ExerciseSession(small_book, "小明")
        with pytest.raises(ValueError, match="not started"):
            session.submit_answer(3)

    def test_get_current_formula(self, small_book):
        session = ExerciseSession(small_book, "小明")
        session.start()
        f = session.get_current_formula()
        assert f.operand_a == 1
        assert f.operand_b == 2
        assert f.operator == "+"

    def test_get_graded_result(self, small_book):
        session = ExerciseSession(small_book, "小明")
        session.start()
        session.submit_answer(3)   # correct
        session.submit_answer(999) # wrong
        session.submit_answer(6)   # correct

        result = session.get_graded_result()
        assert result.total == 3
        assert result.correct == 2
        assert result.wrong == 1
        assert len(result.wrong_entries) == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_exercise_session.py::TestExerciseSession -v
```
Expected: FAIL — module `ExerciseSession` not found

- [ ] **Step 3: Write ExerciseSession implementation**

```python
# src/observers/exercise_session.py
"""ExerciseSession — concrete observable for interactive practice state."""

import weakref
from typing import List, Optional

from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry, GradedResult
from src.services.grader import Grader
from src.observers.interfaces import IObserver, IObservable


class ExerciseSession(IObservable):
    """Manages interactive practice session state and notifies observers.

    Event types emitted:
        SESSION_STARTED   — when start() is called
        QUESTION_CHANGED  — after advancing to next question
        TIMER_TICK        — on each timer pulse (external source)
        ANSWER_SUBMITTED  — after submit_answer() processes the answer
        SESSION_COMPLETED — when all questions are answered

    Lifecycle: create → attach observers → start() → submit_answer() × N
               → pause()/resume() (optional) → get_graded_result()
    """

    def __init__(self, book: ExerciseBook, student_name: str) -> None:
        assert not book.is_empty(), "Require: book must not be empty"
        self._book = book
        self._student_name = student_name
        self._total = len(book)

        self._observers: List[IObserver] = []

        # State
        self.current_index: int = 0
        self.elapsed_seconds: int = 0
        self.correct_count: int = 0
        self.wrong_count: int = 0
        self.is_completed: bool = False
        self.is_paused: bool = False

        # Internal
        self._record: Optional[PracticeRecord] = None
        self._grader = Grader()

    # -- properties --

    @property
    def total_count(self) -> int:
        return self._total

    @property
    def student_name(self) -> str:
        return self._student_name

    @property
    def remaining_count(self) -> int:
        return self._total - self.current_index

    # -- lifecycle --

    def start(self) -> None:
        self.current_index = 1
        self._record = PracticeRecord(self._student_name, self._book.name)
        self.notify("SESSION_STARTED", {
            "total": self._total,
            "student_name": self._student_name,
            "book_name": self._book.name,
        })

    def submit_answer(self, answer: int) -> None:
        if self.is_completed:
            raise ValueError("Session is already completed")
        if self.current_index == 0:
            raise ValueError("Session has not started, call start() first")
        if self.is_paused:
            raise ValueError("Session is paused, call resume() first")

        formula = self._book[self.current_index - 1]
        correct_answer = formula.get_answer()
        is_correct = (answer == correct_answer)

        # Update counts
        if is_correct:
            self.correct_count += 1
        else:
            self.wrong_count += 1

        # Record entry
        entry = AnswerEntry(
            index=self.current_index,
            formula=formula,
            student_answer=answer,
            correct_answer=correct_answer,
            is_correct=is_correct,
        )
        self._record.add_entry(entry)

        self.notify("ANSWER_SUBMITTED", {
            "index": self.current_index,
            "is_correct": is_correct,
            "student_answer": answer,
            "correct_answer": correct_answer,
            "formula_text": str(formula),
        })

        # Advance
        if self.current_index >= self._total:
            self.is_completed = True
            self.notify("SESSION_COMPLETED", {
                "result": self.get_graded_result(),
            })
        else:
            self.current_index += 1
            self.notify("QUESTION_CHANGED", {
                "index": self.current_index,
                "formula_text": str(self._book[self.current_index - 1]),
            })

    def tick_timer(self) -> None:
        """Increment elapsed time and notify observers.
        Called externally (e.g., by PracticePage via root.after()).
        """
        if not self.is_completed and not self.is_paused:
            self.elapsed_seconds += 1
            self.notify("TIMER_TICK", {
                "elapsed_seconds": self.elapsed_seconds,
            })

    def pause(self) -> None:
        self.is_paused = True

    def resume(self) -> None:
        self.is_paused = False

    def get_current_formula(self) -> Formula:
        if self.current_index == 0:
            raise ValueError("Session has not started")
        return self._book[self.current_index - 1]

    def get_graded_result(self) -> GradedResult:
        correct = sum(1 for e in self._record if e.is_correct)
        wrong_entries = [e for e in self._record if not e.is_correct]
        return GradedResult(
            total=self._total,
            correct=correct,
            wrong_entries=wrong_entries,
        )

    def get_record(self) -> PracticeRecord:
        return self._record

    # -- IObservable implementation --

    def attach(self, observer: IObserver) -> None:
        self._observers.append(observer)

    def detach(self, observer: IObserver) -> None:
        self._observers.remove(observer)

    def detach_all(self) -> None:
        self._observers.clear()

    def notify(self, event_type: str, data: dict) -> None:
        for observer in self._observers:
            observer.update(event_type, data)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python3 -m pytest tests/test_exercise_session.py -v
```
Expected: ALL PASS (~12 tests)

- [ ] **Step 5: Commit**

```bash
git add src/observers/exercise_session.py tests/test_exercise_session.py
git commit -m "feat: add ExerciseSession observable state machine with tests

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 3: SessionObserver GUI 组件

**Files:**
- Create: `src/observers/session_observers.py`
- Modify: `tests/test_exercise_session.py` (追加 Observer 组件测试)

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_exercise_session.py`:

```python
from src.observers.session_observers import (
    ScoreCard, TimerTracker,
)


class TestSessionObservers:
    """Test the GUI observer components."""

    def test_score_card_implements_iobserver(self):
        from src.observers.interfaces import IObserver
        card = ScoreCard()
        assert isinstance(card, IObserver)

    def test_score_card_tracks_answer_submitted(self):
        card = ScoreCard()
        card.update("ANSWER_SUBMITTED", {"is_correct": True})
        assert card.correct == 1
        assert card.wrong == 0

        card.update("ANSWER_SUBMITTED", {"is_correct": False})
        assert card.correct == 1
        assert card.wrong == 1

    def test_score_card_reset_on_session_started(self):
        card = ScoreCard()
        card.update("ANSWER_SUBMITTED", {"is_correct": True})
        card.update("ANSWER_SUBMITTED", {"is_correct": False})
        card.update("SESSION_STARTED", {"total": 10, "student_name": "test"})
        assert card.correct == 0
        assert card.wrong == 0
        assert card.total == 10

    def test_timer_tracker_implements_iobserver(self):
        from src.observers.interfaces import IObserver
        timer = TimerTracker()
        assert isinstance(timer, IObserver)

    def test_timer_tracker_updates_elapsed(self):
        timer = TimerTracker()
        timer.update("TIMER_TICK", {"elapsed_seconds": 15})
        assert timer.elapsed_seconds == 15
        assert timer.formatted == "00:15"

    def test_timer_tracker_formatted_over_60_seconds(self):
        timer = TimerTracker()
        timer.update("TIMER_TICK", {"elapsed_seconds": 125})
        assert timer.formatted == "02:05"

    def test_timer_tracker_reset_on_session_started(self):
        timer = TimerTracker()
        timer.update("TIMER_TICK", {"elapsed_seconds": 30})
        timer.update("SESSION_STARTED", {"total": 10, "student_name": "test"})
        assert timer.elapsed_seconds == 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_exercise_session.py::TestSessionObservers -v
```
Expected: FAIL — module not found

- [ ] **Step 3: Write SessionObserver components**

```python
# src/observers/session_observers.py
"""GUI observer components that react to ExerciseSession events.

Each component implements IObserver and holds its display state.
The actual CTk widget rendering is done in PracticePage — these
components are pure state holders that PracticePage reads from.
"""

from src.observers.interfaces import IObserver


class ScoreCard(IObserver):
    """Tracks correct/wrong counts during a practice session."""

    def __init__(self) -> None:
        self.total: int = 0
        self.correct: int = 0
        self.wrong: int = 0
        self._last_feedback: dict = {}

    @property
    def last_feedback(self) -> dict:
        return self._last_feedback

    def update(self, event_type: str, data: dict) -> None:
        if event_type == "SESSION_STARTED":
            self.total = data.get("total", 0)
            self.correct = 0
            self.wrong = 0
            self._last_feedback = {}
        elif event_type == "ANSWER_SUBMITTED":
            if data.get("is_correct"):
                self.correct += 1
            else:
                self.wrong += 1
            self._last_feedback = {
                "is_correct": data.get("is_correct"),
                "student_answer": data.get("student_answer"),
                "correct_answer": data.get("correct_answer"),
            }


class TimerTracker(IObserver):
    """Tracks elapsed time with formatted display string."""

    def __init__(self) -> None:
        self.elapsed_seconds: int = 0
        self._paused: bool = False

    @property
    def formatted(self) -> str:
        mins = self.elapsed_seconds // 60
        secs = self.elapsed_seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def update(self, event_type: str, data: dict) -> None:
        if event_type == "SESSION_STARTED":
            self.elapsed_seconds = 0
            self._paused = False
        elif event_type == "TIMER_TICK":
            if not self._paused:
                self.elapsed_seconds = data.get("elapsed_seconds", self.elapsed_seconds)
        elif event_type == "SESSION_COMPLETED":
            self._paused = True


class ProgressTracker(IObserver):
    """Tracks current question index and total."""

    def __init__(self) -> None:
        self.total: int = 0
        self.current_index: int = 0

    @property
    def fraction(self) -> float:
        if self.total == 0:
            return 0.0
        return self.current_index / self.total

    @property
    def label(self) -> str:
        return f"{self.current_index}/{self.total}"

    def update(self, event_type: str, data: dict) -> None:
        if event_type == "SESSION_STARTED":
            self.total = data.get("total", 0)
            self.current_index = 1
        elif event_type == "QUESTION_CHANGED":
            self.current_index = data.get("index", self.current_index)


class QuestionDisplay(IObserver):
    """Holds the current formula text and index."""

    def __init__(self) -> None:
        self.index: int = 0
        self.formula_text: str = ""

    def update(self, event_type: str, data: dict) -> None:
        if event_type == "QUESTION_CHANGED":
            self.index = data.get("index", self.index)
            self.formula_text = data.get("formula_text", self.formula_text)
        elif event_type == "SESSION_STARTED":
            self.index = 1
            self.formula_text = ""
```
- [ ] **Step 4: Run test to verify it passes**

```bash
python3 -m pytest tests/test_exercise_session.py -v
```
Expected: ALL PASS (~18 tests)

- [ ] **Step 5: Commit**

```bash
git add src/observers/session_observers.py tests/test_exercise_session.py
git commit -m "feat: add GUI observer components (ScoreCard, TimerTracker, ProgressTracker, QuestionDisplay)

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 4: GUIController — GUI 编排器

**Files:**
- Create: `tests/test_gui_controller.py`
- Create: `src/gui/__init__.py`
- Create: `src/gui/gui_controller.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_gui_controller.py
"""Tests for GUIController orchestration logic."""

import pytest
import tempfile
import os

from src.gui.gui_controller import GUIController
from src.models.formula import Formula
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, AnswerEntry
from src.storage.csv_storage import CsvStorage


@pytest.fixture
def temp_storage():
    """CsvStorage with temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield CsvStorage(data_dir=tmpdir)


@pytest.fixture
def sample_book():
    book = ExerciseBook(name="测试加法", problem_type="addition")
    for _ in range(5):
        book.add(Formula(1, 2, "+"))
    return book


class TestGUIController:
    """Test GUIController business logic orchestration."""

    def test_generate_exercise_book(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        book = controller.on_generate(count=10, problem_type="addition")
        assert len(book) == 10
        assert book.problem_type == "addition"

    def test_generate_and_save(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        filepath = controller.on_generate_and_save(
            count=5, problem_type="addition",
        )
        assert os.path.isfile(filepath)
        assert filepath.endswith(".csv")

    def test_list_exercise_books_empty(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        files = controller.list_exercise_books()
        assert files == []

    def test_list_exercise_books_after_save(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        controller.on_generate_and_save(count=5, problem_type="addition")
        files = controller.list_exercise_books()
        assert len(files) == 1

    def test_grade_practice(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)

        record = PracticeRecord("小明", sample_book.name)
        for i, formula in enumerate(sample_book, start=1):
            record.add_entry(AnswerEntry(
                index=i, formula=formula,
                student_answer=formula.get_answer(),
            ))

        result = controller.on_grade(record, sample_book)
        assert result.total == 5
        assert result.correct == 5
        assert result.score_percent == 100.0

    def test_grade_practice_with_wrong_answers(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)

        record = PracticeRecord("小红", sample_book.name)
        for i, formula in enumerate(sample_book, start=1):
            record.add_entry(AnswerEntry(
                index=i, formula=formula,
                student_answer=999,  # all wrong
            ))

        result = controller.on_grade(record, sample_book)
        assert result.correct == 0
        assert result.wrong == 5
        assert len(result.wrong_entries) == 5

    def test_get_supported_types(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        types = controller.get_problem_types()
        assert "addition" in types
        assert "subtraction" in types
        assert "mixed" in types

    def test_get_type_labels(self, temp_storage):
        controller = GUIController(storage=temp_storage)
        labels = controller.get_type_labels()
        assert labels["addition"] == "加法练习题"
        assert labels["subtraction"] == "减法练习题"
        assert labels["mixed"] == "加减混合练习题"

    def test_create_exercise_session(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)
        session = controller.create_exercise_session(sample_book, "小明")
        assert session is not None
        assert session.student_name == "小明"
        assert session.total_count == 5

    def test_save_practice_record(self, temp_storage, sample_book):
        controller = GUIController(storage=temp_storage)
        record = PracticeRecord("小明", sample_book.name)
        for i, f in enumerate(sample_book, start=1):
            record.add_entry(AnswerEntry(index=i, formula=f, student_answer=3))

        filepath = controller.save_record(record)
        assert os.path.isfile(filepath)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_gui_controller.py -v
```
Expected: FAIL — module not found

- [ ] **Step 3: Write GUIController**

```python
# src/gui/__init__.py
"""GUI layer — CustomTkinter-based graphical user interface."""
```

```python
# src/gui/gui_controller.py
"""GUIController — GUI-side orchestrator, replaces MenuController for GUI mode."""

from typing import Dict, List, Optional

from src.interfaces.storage import IStorage
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, GradedResult
from src.observers.exercise_session import ExerciseSession
from src.services.problem_generator import ProblemGenerator
from src.services.grader import Grader
from src.services.statistics_analyzer import StatisticsAnalyzer
from src.services.error_review import ErrorReviewGenerator
from src.storage.csv_storage import CsvStorage


class GUIController:
    """Orchestrates GUI interactions with the business logic layer.

    Thin controller — delegates all real work to Service/Storage layers.
    GUI Pages call these methods in response to user events.
    """

    def __init__(
        self,
        storage: Optional[IStorage] = None,
        generator: Optional[ProblemGenerator] = None,
        grader: Optional[Grader] = None,
        analyzer: Optional[StatisticsAnalyzer] = None,
        error_review: Optional[ErrorReviewGenerator] = None,
        data_dir: str = "data",
    ) -> None:
        self._storage = storage or CsvStorage(data_dir=data_dir)
        self._generator = generator or ProblemGenerator()
        self._grader = grader or Grader()
        self._analyzer = analyzer or StatisticsAnalyzer()
        self._error_review = error_review or ErrorReviewGenerator()

        self._active_session: Optional[ExerciseSession] = None

    # -- Exercise generation --

    def on_generate(
        self, count: int, problem_type: str, ensure_unique: bool = True,
    ) -> ExerciseBook:
        return self._generator.generate_exercise_book(
            count=count, problem_type=problem_type,
            ensure_unique=ensure_unique,
        )

    def on_generate_and_save(
        self, count: int, problem_type: str,
    ) -> str:
        book = self.on_generate(count, problem_type)
        return self._storage.save_exercise_book(book)

    # -- Exercise book management --

    def list_exercise_books(self) -> List[str]:
        return self._storage.list_exercise_books()

    def load_exercise_book(self, filename: str) -> ExerciseBook:
        return self._storage.load_exercise_book(filename)

    # -- Practice records --

    def list_practice_records(self, status: str = "") -> List[str]:
        return self._storage.list_practice_records(status=status)

    def load_practice_record(self, filename: str) -> PracticeRecord:
        return self._storage.load_practice_record(filename)

    def save_record(self, record: PracticeRecord) -> str:
        return self._storage.save_practice_record(record)

    def update_record(self, record: PracticeRecord, filename: str) -> str:
        return self._storage.update_practice_record(record, filename)

    # -- Grading --

    def on_grade(self, record: PracticeRecord, book: ExerciseBook) -> GradedResult:
        return self._grader.grade_practice(record, book)

    # -- Interactive session --

    def create_exercise_session(
        self, book: ExerciseBook, student_name: str,
    ) -> ExerciseSession:
        self._active_session = ExerciseSession(book, student_name)
        return self._active_session

    def get_active_session(self) -> Optional[ExerciseSession]:
        return self._active_session

    # -- Statistics --

    def get_student_stats(self, records: List[PracticeRecord]) -> Dict:
        return self._analyzer.analyze(records)

    def generate_error_review(self, record: PracticeRecord) -> ExerciseBook:
        return self._error_review.generate_from_record(record)

    # -- Problem type info --

    @staticmethod
    def get_problem_types() -> List[str]:
        return ProblemGenerator.get_supported_types()

    @staticmethod
    def get_type_labels() -> Dict[str, str]:
        return {
            "addition": ProblemGenerator.get_type_label("addition"),
            "subtraction": ProblemGenerator.get_type_label("subtraction"),
            "mixed": ProblemGenerator.get_type_label("mixed"),
        }
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python3 -m pytest tests/test_gui_controller.py -v
```
Expected: ALL PASS (~10 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gui/__init__.py src/gui/gui_controller.py tests/test_gui_controller.py
git commit -m "feat: add GUIController orchestrator with tests

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 5: BasePage 抽象基类

**Files:**
- Create: `src/gui/base_page.py`
- Test: 无独立测试（抽象类，在后续 Page 测试中验证）

- [ ] **Step 1: Write BasePage**

```python
# src/gui/base_page.py
"""BasePage — abstract base for all GUI pages."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import customtkinter as ctk

if TYPE_CHECKING:
    from src.gui.gui_controller import GUIController


class BasePage(ctk.CTkFrame, ABC):
    """Abstract base class for all application pages.

    Each page is a CTkFrame that fills the content area of MainWindow.
    Subclasses must implement build_ui().
    """

    def __init__(self, master, controller: "GUIController", **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.controller = controller
        self._observers_attached = False

    @abstractmethod
    def build_ui(self) -> None:
        """Build the page's widget tree. Called once during __init__."""

    def on_enter(self) -> None:
        """Called when this page becomes visible.

        Override in subclasses to refresh data, attach observers, etc.
        """

    def on_leave(self) -> None:
        """Called when this page is hidden.

        Override in subclasses to detach observers, cancel timers, etc.
        Subclasses must call super().on_leave().
        """
        self._observers_attached = False

    def show_error(self, title: str, message: str) -> None:
        """Show an error dialog."""
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("360x160")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        lbl = ctk.CTkLabel(dialog, text=message, wraplength=300)
        lbl.pack(pady=(30, 10))

        btn = ctk.CTkButton(
            dialog, text="确定", width=80,
            command=dialog.destroy,
        )
        btn.pack(pady=10)

    def show_info(self, title: str, message: str) -> None:
        """Show an information dialog."""
        self.show_error(title, message)  # same dialog structure, different semantic
```

- [ ] **Step 2: Verify import works**

```bash
python3 -c "from src.gui.base_page import BasePage; print('BasePage imported OK')"
```
Expected: `BasePage imported OK`

- [ ] **Step 3: Commit**

```bash
git add src/gui/base_page.py
git commit -m "feat: add BasePage abstract class for GUI pages

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 6: MainWindow — 主窗口 + 侧边栏导航

**Files:**
- Create: `src/gui/main_window.py`

- [ ] **Step 1: Write MainWindow**

```python
# src/gui/main_window.py
"""MainWindow — application shell with sidebar navigation and page container."""

from typing import Dict, Optional, Type

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController
from src.gui.generate_page import GeneratePage
from src.gui.browse_page import BrowsePage
from src.gui.answer_entry_page import AnswerEntryPage
from src.gui.grade_page import GradePage
from src.gui.practice_page import PracticePage
from src.gui.stats_page import StatsPage

# Navigation items: (key, label, icon_char, page_class)
NAV_ITEMS = [
    ("generate",      "① 生成练习题",   "⚡", GeneratePage),
    ("browse",        "② 浏览习题集",   "📋", BrowsePage),
    ("answer_entry",  "③ 录入答案",     "✏️", AnswerEntryPage),
    ("grade",         "④ 批改操练",     "✓",  GradePage),
    ("practice",      "⑤ 交互练习",     "🎮", PracticePage),
    ("stats",         "⑥ 统计 & 错题",  "📊", StatsPage),
]

SIDEBAR_WIDTH = 200
APP_TITLE = "口算练习软件"
APP_GEOMETRY = "1100x700"


class MainWindow(ctk.CTk):
    """Top-level application window with sidebar + content area."""

    def __init__(
        self,
        controller: Optional[GUIController] = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)

        self.title(APP_TITLE)
        self.geometry(APP_GEOMETRY)
        self.minsize(900, 600)

        # Set appearance
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")

        self._controller = controller or GUIController()
        self._pages: Dict[str, BasePage] = {}
        self._active_page_key: Optional[str] = None
        self._nav_buttons: Dict[str, ctk.CTkButton] = {}

        self._build_sidebar()
        self._build_content_area()
        self._show_page("generate")

    # -- Sidebar --

    def _build_sidebar(self) -> None:
        self._sidebar = ctk.CTkFrame(self, width=SIDEBAR_WIDTH, corner_radius=0)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        # Logo area
        logo_frame = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=12, pady=(20, 16))

        ctk.CTkLabel(
            logo_frame, text="口算练习",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=("gray10", "gray90"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            logo_frame, text="小学数学口算工具",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).pack(anchor="w")

        # Separator
        ctk.CTkFrame(
            self._sidebar, height=1, fg_color=("gray75", "gray25"),
        ).pack(fill="x", padx=16, pady=(0, 8))

        # Nav buttons
        for key, label, icon, _ in NAV_ITEMS:
            btn = ctk.CTkButton(
                self._sidebar,
                text=f"  {icon}  {label}",
                anchor="w",
                height=40,
                corner_radius=6,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray75", "gray30"),
                font=ctk.CTkFont(size=13),
                command=lambda k=key: self._show_page(k),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._nav_buttons[key] = btn

        # Bottom spacer
        ctk.CTkFrame(
            self._sidebar, fg_color="transparent",
        ).pack(fill="both", expand=True)

    # -- Content area --

    def _build_content_area(self) -> None:
        self._content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self._content_frame.pack(side="right", fill="both", expand=True)

    # -- Page management --

    def _show_page(self, key: str) -> None:
        # Deactivate previous
        if self._active_page_key and self._active_page_key in self._pages:
            self._pages[self._active_page_key].on_leave()
            self._pages[self._active_page_key].pack_forget()

        # Highlight active nav button
        for btn_key, btn in self._nav_buttons.items():
            if btn_key == key:
                btn.configure(
                    fg_color=("gray75", "gray30"),
                    text_color=("gray10", "gray90"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=("gray10", "gray90"),
                )

        # Lazy-load page
        if key not in self._pages:
            page_class = None
            for item_key, _, _, cls in NAV_ITEMS:
                if item_key == key:
                    page_class = cls
                    break
            if page_class is None:
                return

            page = page_class(self._content_frame, self._controller)
            page.build_ui()
            self._pages[key] = page

        self._pages[key].pack(fill="both", expand=True)
        self._pages[key].on_enter()
        self._active_page_key = key

    # -- Public API --

    def navigate_to(self, key: str) -> None:
        """Navigate to a specific page by key."""
        self._show_page(key)

    def get_controller(self) -> GUIController:
        return self._controller

    def run(self) -> None:
        """Start the Tkinter main loop."""
        self.mainloop()
```

- [ ] **Step 2: Verify import works (will fail due to missing page imports)**

```bash
python3 -c "
import customtkinter as ctk
print('CustomTkinter available')
ctk.set_appearance_mode('system')
print('CTk config OK')
"
```
Expected: Success (no ImportError for customtkinter)

- [ ] **Step 3: Commit**

```bash
git add src/gui/main_window.py
git commit -m "feat: add MainWindow with sidebar navigation and page container

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 7: GeneratePage — 批量生成练习题

**Files:**
- Create: `src/gui/generate_page.py`
- Create: `tests/test_generate_page.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_generate_page.py
"""Tests for GeneratePage."""

import pytest
import tempfile

from src.gui.gui_controller import GUIController
from src.storage.csv_storage import CsvStorage


@pytest.fixture
def controller():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield GUIController(storage=CsvStorage(data_dir=tmpdir))


class TestGeneratePageLogic:
    """Test GeneratePage business logic (controller calls, no CTk widgets)."""

    def test_generate_valid_addition(self, controller):
        book = controller.on_generate(count=10, problem_type="addition")
        assert len(book) == 10
        for f in book:
            assert f.operator == "+"

    def test_generate_valid_subtraction(self, controller):
        book = controller.on_generate(count=10, problem_type="subtraction")
        assert len(book) == 10
        for f in book:
            assert f.operator == "-"

    def test_generate_valid_mixed(self, controller):
        book = controller.on_generate(count=20, problem_type="mixed")
        assert len(book) == 20
        ops = {f.operator for f in book}
        assert "+" in ops or "-" in ops

    def test_generate_and_save_creates_file(self, controller):
        filepath = controller.on_generate_and_save(
            count=5, problem_type="addition",
        )
        import os
        assert os.path.isfile(filepath)
        assert filepath.endswith(".csv")

    def test_generate_invalid_count_raises(self, controller):
        with pytest.raises(AssertionError):
            controller.on_generate(count=0, problem_type="addition")

    def test_generate_invalid_type_raises(self, controller):
        with pytest.raises(AssertionError):
            controller.on_generate(count=10, problem_type="invalid")

    def test_get_supported_types(self, controller):
        types = controller.get_problem_types()
        assert "addition" in types
        assert "subtraction" in types
        assert "mixed" in types
```

- [ ] **Step 2: Run test to verify it passes (logic already exists)**

```bash
python3 -m pytest tests/test_generate_page.py -v
```
Expected: ALL PASS (7 tests — these test the controller, which already works)

- [ ] **Step 3: Write GeneratePage**

```python
# src/gui/generate_page.py
"""GeneratePage — batch generate exercise books."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class GeneratePage(BasePage):
    """Page for batch generating arithmetic exercise books.

    UI: type dropdown + count entry + generate button + status label.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 16))

        ctk.CTkLabel(
            title_frame, text="批量生成练习题",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="选择题型与数量，一键生成练习题集并自动保存为 CSV 文件",
            font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        ).pack(anchor="w")

        # Options card
        card = ctk.CTkFrame(self)
        card.grid(row=1, column=0, sticky="ew", padx=24, pady=8)
        card.grid_columnconfigure(1, weight=1)

        # Problem type
        ctk.CTkLabel(
            card, text="题目类型", font=ctk.CTkFont(size=14),
        ).grid(row=0, column=0, sticky="w", padx=(16, 8), pady=(16, 4))

        type_labels = self.controller.get_type_labels()
        self._type_var = ctk.StringVar(value="addition")
        self._type_menu = ctk.CTkOptionMenu(
            card,
            values=[type_labels["addition"], type_labels["subtraction"], type_labels["mixed"]],
            variable=self._type_var,
            width=200,
        )
        self._type_menu.grid(row=0, column=1, sticky="w", padx=(8, 16), pady=(16, 4))

        # Count
        ctk.CTkLabel(
            card, text="题目数量", font=ctk.CTkFont(size=14),
        ).grid(row=1, column=0, sticky="w", padx=(16, 8), pady=(4, 4))

        count_frame = ctk.CTkFrame(card, fg_color="transparent")
        count_frame.grid(row=1, column=1, sticky="w", padx=(8, 16), pady=(4, 4))

        self._count_var = ctk.StringVar(value="50")

        def validate_count(char: str) -> bool:
            return char.isdigit() or char == ""

        self._count_entry = ctk.CTkEntry(
            count_frame,
            width=100,
            textvariable=self._count_var,
        )
        self._count_entry.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            count_frame, text="(1-200)", font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
        ).pack(side="left")

        # Generate button
        self._generate_btn = ctk.CTkButton(
            card,
            text="⚡ 生成练习题集",
            height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_generate,
        )
        self._generate_btn.grid(row=2, column=0, columnspan=2, sticky="ew",
                                padx=16, pady=(16, 20))

        # Status area
        self._status_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        )
        self._status_label.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 8))

    # -- Event handlers --

    def _on_generate(self) -> None:
        try:
            count = int(self._count_var.get())
        except ValueError:
            self.show_error("输入错误", "题目数量必须是整数")
            return

        if count < 1 or count > 200:
            self.show_error("输入错误", "题目数量必须在 1-200 之间")
            return

        type_label = self._type_var.get()
        # Map display label back to type key
        type_labels = self.controller.get_type_labels()
        problem_type = "addition"
        for key, label in type_labels.items():
            if label == type_label:
                problem_type = key
                break

        self._generate_btn.configure(state="disabled", text="生成中...")
        self._status_label.configure(text="正在生成...")
        self.update_idletasks()

        try:
            filepath = self.controller.on_generate_and_save(
                count=count, problem_type=problem_type,
            )
            book = self.controller.load_exercise_book(
                filepath.split("/")[-1],
            )
            self._status_label.configure(
                text=f"✅ 成功！已生成 {len(book)} 道题目 → {filepath}",
                text_color=("green", "lightgreen"),
            )
        except Exception as e:
            self._status_label.configure(
                text=f"❌ 生成失败: {e}",
                text_color=("red", "lightcoral"),
            )
            self.show_error("生成失败", str(e))
        finally:
            self._generate_btn.configure(state="normal", text="⚡ 生成练习题集")
```

- [ ] **Step 4: Verify the module imports**

```bash
python3 -c "from src.gui.generate_page import GeneratePage; print('GeneratePage imported OK')"
```
Expected: `GeneratePage imported OK`

- [ ] **Step 5: Commit**

```bash
git add src/gui/generate_page.py tests/test_generate_page.py
git commit -m "feat: add GeneratePage for batch exercise generation

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 8: BrowsePage — 浏览习题集

**Files:**
- Create: `src/gui/browse_page.py`

- [ ] **Step 1: Write BrowsePage**

```python
# src/gui/browse_page.py
"""BrowsePage — view and inspect saved exercise books."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class BrowsePage(BasePage):
    """Page for browsing saved exercise books.

    UI: file list on left, preview/details on right.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="浏览习题集",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # File list + Preview split
        paned = ctk.CTkFrame(self, fg_color="transparent")
        paned.grid(row=1, column=0, rowspan=2, sticky="nsew", padx=24, pady=8)
        paned.grid_columnconfigure(0, weight=0)
        paned.grid_columnconfigure(1, weight=1)
        paned.grid_rowconfigure(0, weight=1)

        # Left: File list
        list_card = ctk.CTkFrame(paned)
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        list_card.grid_rowconfigure(1, weight=1)
        list_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            list_card, text="已保存的习题集",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))

        self._file_listbox = ctk.CTkScrollableFrame(list_card, width=280)
        self._file_listbox.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))

        self._refresh_btn = ctk.CTkButton(
            list_card, text="刷新列表", width=100,
            command=self._on_refresh,
        )
        self._refresh_btn.grid(row=2, column=0, pady=(0, 12))

        # Right: Preview
        preview_card = ctk.CTkFrame(paned)
        preview_card.grid(row=0, column=1, sticky="nsew")
        preview_card.grid_rowconfigure(1, weight=1)
        preview_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            preview_card, text="习题集详情",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))

        self._preview_text = ctk.CTkTextbox(preview_card, font=ctk.CTkFont(size=13))
        self._preview_text.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))

        self._selected_file: str = ""

    def on_enter(self) -> None:
        self._refresh_file_list()

    def _refresh_file_list(self) -> None:
        for child in self._file_listbox.winfo_children():
            child.destroy()

        files = self.controller.list_exercise_books()
        if not files:
            ctk.CTkLabel(
                self._file_listbox,
                text="暂无习题集\n请先生成",
                text_color=("gray50", "gray60"),
            ).pack(pady=20)
            return

        for fname in files:
            btn = ctk.CTkButton(
                self._file_listbox,
                text=fname,
                anchor="w",
                height=32,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray75", "gray30"),
                command=lambda f=fname: self._on_file_select(f),
            )
            btn.pack(fill="x", padx=4, pady=1)

    def _on_file_select(self, filename: str) -> None:
        self._selected_file = filename
        try:
            book = self.controller.load_exercise_book(filename)
            self._preview_text.delete("1.0", "end")
            lines = [
                f"文件名: {filename}",
                f"题型: {book.name}",
                f"问题类型: {book.problem_type}",
                f"题目数量: {len(book)}",
                f"创建时间: {book.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
                f"",
                f"题目分布: {book.count_by_operator()}",
                f"",
                f"{'─' * 50}",
                f"",
            ]
            for i, formula in enumerate(book, start=1):
                lines.append(
                    f"  {i:3d}. {str(formula)}(答案: {formula.get_answer()})",
                )
            self._preview_text.insert("1.0", "\n".join(lines))
        except Exception as e:
            self._preview_text.delete("1.0", "end")
            self._preview_text.insert("1.0", f"加载失败: {e}")

    def _on_refresh(self) -> None:
        self._preview_text.delete("1.0", "end")
        self._refresh_file_list()
```

- [ ] **Step 2: Verify import**

```bash
python3 -c "from src.gui.browse_page import BrowsePage; print('BrowsePage imported OK')"
```
Expected: `BrowsePage imported OK`

- [ ] **Step 3: Commit**

```bash
git add src/gui/browse_page.py
git commit -m "feat: add BrowsePage for viewing saved exercise books

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 9: AnswerEntryPage — 录入学生答案

**Files:**
- Create: `src/gui/answer_entry_page.py`

- [ ] **Step 1: Write AnswerEntryPage**

```python
# src/gui/answer_entry_page.py
"""AnswerEntryPage — enter student answers for a selected exercise book."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController
from src.models.practice_record import PracticeRecord, AnswerEntry


class AnswerEntryPage(BasePage):
    """Page for entering student answers against a chosen exercise book.

    UI: book selector + student name + dynamic answer entry grid + save button.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._book = None
        self._answer_entries = []

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="录入答案",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # Top bar: book selector + name
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.grid(row=1, column=0, sticky="ew", padx=24, pady=4)
        top_bar.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            top_bar, text="选择习题集:", font=ctk.CTkFont(size=13),
        ).grid(row=0, column=0, sticky="w", padx=(0, 6))

        self._book_var = ctk.StringVar(value="请选择...")
        self._book_menu = ctk.CTkOptionMenu(
            top_bar, values=["请先刷新..."], variable=self._book_var,
            command=self._on_book_selected, width=220,
        )
        self._book_menu.grid(row=0, column=1, sticky="w", padx=(0, 12))

        self._refresh_books_btn = ctk.CTkButton(
            top_bar, text="刷新", width=60, command=self._on_refresh_books,
        )
        self._refresh_books_btn.grid(row=0, column=2, sticky="w", padx=(0, 16))

        ctk.CTkLabel(
            top_bar, text="学生姓名:", font=ctk.CTkFont(size=13),
        ).grid(row=0, column=3, sticky="e", padx=(0, 6))

        self._name_entry = ctk.CTkEntry(top_bar, width=140, placeholder_text="输入姓名")
        self._name_entry.grid(row=0, column=4, sticky="e")

        # Divider
        ctk.CTkFrame(
            self, height=1, fg_color=("gray80", "gray30"),
        ).grid(row=2, column=0, sticky="ew", padx=24, pady=(8, 4))

        # Scrollable answer area
        self._scroll_frame = ctk.CTkScrollableFrame(self, height=380)
        self._scroll_frame.grid(row=3, column=0, sticky="nsew", padx=24, pady=8)
        self._scroll_frame.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Bottom bar: save button
        bottom_bar = ctk.CTkFrame(self, fg_color="transparent")
        bottom_bar.grid(row=4, column=0, sticky="ew", padx=24, pady=(4, 16))

        self._save_btn = ctk.CTkButton(
            bottom_bar, text="💾 保存操练记录", height=38,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._on_save,
            state="disabled",
        )
        self._save_btn.pack(side="right")

        self._status_label = ctk.CTkLabel(
            bottom_bar, text="", font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        )
        self._status_label.pack(side="right", padx=(0, 16))

    def on_enter(self) -> None:
        self._on_refresh_books()

    def _on_refresh_books(self) -> None:
        files = self.controller.list_exercise_books()
        if not files:
            files = ["(无习题集)"]
        self._book_menu.configure(values=files)
        if files and files[0] != "(无习题集)":
            self._book_var.set(files[0])
            self._on_book_selected(files[0])

    def _on_book_selected(self, filename: str) -> None:
        if not filename or filename in ("请选择...", "(无习题集)"):
            return
        try:
            self._book = self.controller.load_exercise_book(filename)
            self._build_answer_grid()
            self._save_btn.configure(state="normal")
        except Exception as e:
            self.show_error("加载失败", str(e))

    def _build_answer_grid(self) -> None:
        for child in self._scroll_frame.winfo_children():
            child.destroy()
        self._answer_entries.clear()

        if not self._book:
            return

        header = ctk.CTkFrame(self._scroll_frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        header.grid_columnconfigure(2, weight=1)
        ctk.CTkLabel(header, text="#", width=30, font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0)
        ctk.CTkLabel(header, text="题目", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=1, padx=(8, 16))
        ctk.CTkLabel(header, text="你的答案", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=2)

        for i, formula in enumerate(self._book, start=1):
            row_frame = ctk.CTkFrame(self._scroll_frame, fg_color="transparent")
            row_frame.grid(row=i, column=0, sticky="ew", pady=1)

            ctk.CTkLabel(row_frame, text=str(i), width=30, font=ctk.CTkFont(size=13)).pack(side="left", padx=(4, 8))
            ctk.CTkLabel(row_frame, text=str(formula), font=ctk.CTkFont(size=14)).pack(side="left", padx=(0, 16))

            entry = ctk.CTkEntry(row_frame, width=100, placeholder_text="?")
            entry.pack(side="left")
            entry.bind("<Return>", lambda e, idx=i: self._focus_next(idx))
            self._answer_entries.append(entry)

    def _focus_next(self, current_idx: int) -> None:
        if current_idx < len(self._answer_entries):
            self._answer_entries[current_idx].focus()

    def _on_save(self) -> None:
        if not self._book:
            self.show_error("保存失败", "请先选择习题集")
            return

        student_name = self._name_entry.get().strip()
        if not student_name:
            self.show_error("保存失败", "请输入学生姓名")
            return

        record = PracticeRecord(student_name, self._book.name)
        has_empty = False

        for i, (formula, entry) in enumerate(
            zip(self._book, self._answer_entries), start=1,
        ):
            answer_str = entry.get().strip()
            if not answer_str:
                has_empty = True
                continue
            try:
                answer = int(answer_str)
            except ValueError:
                self.show_error("输入错误", f"第 {i} 题答案 '{answer_str}' 不是有效整数")
                return
            record.add_entry(AnswerEntry(
                index=i, formula=formula,
                student_answer=answer,
                correct_answer=0, is_correct=False,
            ))

        if record.total_count == 0:
            self.show_error("保存失败", "至少需要填写一道题的答案")
            return

        try:
            filepath = self.controller.save_record(record)
            msg = f"✅ 已保存！学生: {student_name}, 共 {record.total_count} 题"
            if has_empty:
                msg += f"\n⚠️ 有部分题目未作答"
            self._status_label.configure(
                text=msg,
                text_color=("green", "lightgreen"),
            )
        except Exception as e:
            self._status_label.configure(
                text=f"❌ 保存失败: {e}",
                text_color=("red", "lightcoral"),
            )
```

- [ ] **Step 2: Verify import**

```bash
python3 -c "from src.gui.answer_entry_page import AnswerEntryPage; print('AnswerEntryPage imported OK')"
```
Expected: `AnswerEntryPage imported OK`

- [ ] **Step 3: Commit**

```bash
git add src/gui/answer_entry_page.py
git commit -m "feat: add AnswerEntryPage for recording student answers

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 10: GradePage — 批改操练

**Files:**
- Create: `src/gui/grade_page.py`

- [ ] **Step 1: Write GradePage**

```python
# src/gui/grade_page.py
"""GradePage — grade pending practice records."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class GradePage(BasePage):
    """Page for grading pending practice records.

    UI: pending records list + grade-one/grade-all buttons + result display.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._pending_files = []

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="批改操练",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # Action bar
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, sticky="ew", padx=24, pady=4)

        self._refresh_btn = ctk.CTkButton(
            action_bar, text="刷新列表", width=100,
            command=self._on_refresh,
        )
        self._refresh_btn.pack(side="left", padx=(0, 8))

        self._grade_all_btn = ctk.CTkButton(
            action_bar, text="⚡ 批量批改全部", height=34,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._on_grade_all,
        )
        self._grade_all_btn.pack(side="left")

        self._status_label = ctk.CTkLabel(
            action_bar, text="", font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        )
        self._status_label.pack(side="right")

        # Records list + Results split
        paned = ctk.CTkFrame(self, fg_color="transparent")
        paned.grid(row=2, column=0, sticky="nsew", padx=24, pady=8)
        paned.grid_columnconfigure(0, weight=0)
        paned.grid_columnconfigure(1, weight=1)
        paned.grid_rowconfigure(0, weight=1)

        # Left: pending records
        list_card = ctk.CTkFrame(paned)
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        list_card.grid_rowconfigure(0, weight=1)

        self._records_frame = ctk.CTkScrollableFrame(list_card, width=280)
        self._records_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        # Right: result
        result_card = ctk.CTkFrame(paned)
        result_card.grid(row=0, column=1, sticky="nsew")
        result_card.grid_rowconfigure(0, weight=1)

        self._result_text = ctk.CTkTextbox(result_card, font=ctk.CTkFont(size=13))
        self._result_text.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    def on_enter(self) -> None:
        self._on_refresh()

    def _on_refresh(self) -> None:
        self._pending_files = self.controller.list_practice_records(status="pending")
        for child in self._records_frame.winfo_children():
            child.destroy()

        if not self._pending_files:
            ctk.CTkLabel(
                self._records_frame, text="没有待批改的记录",
                text_color=("gray50", "gray60"),
            ).pack(pady=20)
            self._grade_all_btn.configure(state="disabled")
        else:
            self._grade_all_btn.configure(state="normal")
            for fname in self._pending_files:
                try:
                    r = self.controller.load_practice_record(fname)
                    label_text = f"{r.student_name} - {r.exercise_name} ({r.total_count}题)"
                except Exception:
                    label_text = fname

                row_frame = ctk.CTkFrame(self._records_frame, fg_color="transparent")
                row_frame.pack(fill="x", padx=4, pady=2)

                ctk.CTkLabel(row_frame, text=label_text, font=ctk.CTkFont(size=12)).pack(side="left", padx=4)

                btn = ctk.CTkButton(
                    row_frame, text="批改", width=50, height=26,
                    command=lambda f=fname: self._on_grade_one(f),
                )
                btn.pack(side="right", padx=4)

    def _on_grade_one(self, filename: str) -> None:
        try:
            record = self.controller.load_practice_record(filename)
        except Exception as e:
            self.show_error("加载失败", str(e))
            return

        # Find matching book
        book = self._find_book(record.exercise_name)
        if book is None:
            self.show_error("批改失败", f"找不到习题集 '{record.exercise_name}'")
            return

        try:
            result = self.controller.on_grade(record, book)
            self.controller.update_record(record, filename)
            self._show_result(record.student_name, record.exercise_name, result)
            self._on_refresh()
        except Exception as e:
            self.show_error("批改失败", str(e))

    def _on_grade_all(self) -> None:
        self._grade_all_btn.configure(state="disabled", text="批改中...")
        self.update_idletasks()

        graded_count = 0
        errors = []
        results_text = []

        for fname in self._pending_files:
            try:
                record = self.controller.load_practice_record(fname)
                book = self._find_book(record.exercise_name)
                if book is None:
                    errors.append(f"{fname}: 找不到习题集")
                    continue
                result = self.controller.on_grade(record, book)
                self.controller.update_record(record, fname)
                graded_count += 1
                results_text.append(
                    f"[{record.student_name}] {record.exercise_name}: "
                    f"{result.correct}/{result.total} ({result.score_percent:.0f}%)",
                )
            except Exception as e:
                errors.append(f"{fname}: {e}")

        self._result_text.delete("1.0", "end")
        self._result_text.insert("1.0", f"=== 批量批改完成 ===\n\n")
        self._result_text.insert("end", f"成功批改: {graded_count} 条\n")
        for line in results_text:
            self._result_text.insert("end", f"  {line}\n")
        if errors:
            self._result_text.insert("end", f"\n失败: {len(errors)} 条\n")
            for err in errors:
                self._result_text.insert("end", f"  {err}\n")

        self._status_label.configure(
            text=f"✅ 批改完成: {graded_count} 条",
            text_color=("green", "lightgreen"),
        )
        self._grade_all_btn.configure(state="normal", text="⚡ 批量批改全部")
        self._on_refresh()

    def _show_result(self, student: str, exercise: str, result) -> None:
        self._result_text.delete("1.0", "end")
        lines = [
            f"=== 批改结果 ===",
            f"学生: {student}",
            f"习题集: {exercise}",
            f"得分: {result.correct}/{result.total} ({result.score_percent:.0f}%)",
            f"正确: {result.correct} 题 | 错误: {result.wrong} 题",
            f"",
        ]
        if result.wrong_entries:
            lines.append("--- 错题 ---")
            for e in result.wrong_entries:
                lines.append(
                    f"  第{e.index:2d}题: {e.formula}"
                    f"你的答案={e.student_answer}, 正确答案={e.correct_answer}",
                )
        self._result_text.insert("1.0", "\n".join(lines))

    def _find_book(self, name: str):
        for ef in self.controller.list_exercise_books():
            try:
                b = self.controller.load_exercise_book(ef)
                if b.name == name:
                    return b
            except Exception:
                continue
        return None
```

- [ ] **Step 2: Verify import**

```bash
python3 -c "from src.gui.grade_page import GradePage; print('GradePage imported OK')"
```
Expected: `GradePage imported OK`

- [ ] **Step 3: Commit**

```bash
git add src/gui/grade_page.py
git commit -m "feat: add GradePage for single and batch grading

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 11: PracticePage — 交互式练习（含 Observer 集成）

**Files:**
- Create: `tests/test_practice_page.py`
- Create: `src/gui/practice_page.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_practice_page.py
"""Tests for PracticePage logic (observer integration, session flow)."""

import pytest

from src.observers.exercise_session import ExerciseSession
from src.observers.session_observers import (
    ScoreCard, TimerTracker, ProgressTracker, QuestionDisplay,
)
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula


@pytest.fixture
def small_book():
    book = ExerciseBook(name="测试", problem_type="addition")
    book.add(Formula(1, 2, "+"))   # answer = 3
    book.add(Formula(5, 3, "+"))   # answer = 8
    book.add(Formula(10, 4, "-"))  # answer = 6
    return book


@pytest.fixture
def session(small_book):
    return ExerciseSession(small_book, "测试学生")


class TestPracticePageObservers:
    """Test observer integration for interactive practice."""

    def test_full_session_flow_with_observers(self, session, small_book):
        score = ScoreCard()
        timer = TimerTracker()
        progress = ProgressTracker()
        question = QuestionDisplay()

        session.attach(score)
        session.attach(timer)
        session.attach(progress)
        session.attach(question)

        # Start
        session.start()
        assert score.total == 3
        assert score.correct == 0
        assert progress.current_index == 1
        assert timer.elapsed_seconds == 0

        # Answer Q1 correctly
        session.submit_answer(3)
        assert score.correct == 1
        assert progress.current_index == 2

        # Answer Q2 correctly
        session.submit_answer(8)
        assert score.correct == 2
        assert progress.current_index == 3

        # Answer Q3 correctly — session complete
        session.submit_answer(6)
        assert score.correct == 3
        assert session.is_completed

    def test_observers_receive_all_events_in_order(self, session):
        """Verify event sequence during a session."""
        from src.observers.interfaces import IObserver

        class EventRecorder(IObserver):
            def __init__(self):
                self.events = []

            def update(self, event_type, data):
                self.events.append(event_type)

        recorder = EventRecorder()
        session.attach(recorder)
        session.start()

        session.submit_answer(3)  # correct
        session.submit_answer(999)  # wrong
        session.submit_answer(6)  # correct

        # Expected sequence
        assert "SESSION_STARTED" in recorder.events
        assert "ANSWER_SUBMITTED" in recorder.events
        assert "QUESTION_CHANGED" in recorder.events
        assert "SESSION_COMPLETED" in recorder.events

        # SESSION_STARTED must be first
        assert recorder.events[0] == "SESSION_STARTED"
        # SESSION_COMPLETED must be last
        assert recorder.events[-1] == "SESSION_COMPLETED"

    def test_timer_ticks(self, session):
        timer = TimerTracker()
        session.attach(timer)
        session.start()

        for _ in range(5):
            session.tick_timer()

        assert timer.elapsed_seconds == 5
        assert timer.formatted == "00:05"

    def test_timer_stops_after_completion(self, session):
        timer = TimerTracker()
        session.attach(timer)
        session.start()

        session.submit_answer(3)
        session.submit_answer(8)
        session.submit_answer(6)  # completes

        session.tick_timer()  # should not increment
        assert timer.elapsed_seconds == 0  # never received timer tick while in session

    def test_wrong_answer_recorded(self, session):
        score = ScoreCard()
        session.attach(score)
        session.start()

        session.submit_answer(999)  # wrong
        assert score.correct == 0
        assert score.wrong == 1
        assert score.last_feedback["is_correct"] is False
        assert score.last_feedback["correct_answer"] == 3

    def test_get_current_formula_updates_with_question(self, session):
        session.start()
        f1 = session.get_current_formula()
        assert f1.operand_a == 1 and f1.operand_b == 2

        session.submit_answer(3)  # move to Q2
        f2 = session.get_current_formula()
        assert f2.operand_a == 5 and f2.operand_b == 3
```

- [ ] **Step 2: Run test to verify it passes (logic already implemented)**

```bash
python3 -m pytest tests/test_practice_page.py -v
```
Expected: ALL PASS (7 tests)

- [ ] **Step 3: Write PracticePage**

```python
# src/gui/practice_page.py
"""PracticePage — interactive Q&A practice with real-time observer feedback."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController
from src.observers.exercise_session import ExerciseSession
from src.observers.session_observers import (
    ScoreCard, TimerTracker, ProgressTracker, QuestionDisplay,
)


class PracticePage(BasePage):
    """Interactive practice page — students answer questions one by one.

    Integrates Observer pattern: ExerciseSession notifies ScoreCard,
    TimerTracker, ProgressTracker, QuestionDisplay which update the CTk widgets.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._session: ExerciseSession = None
        self._score = ScoreCard()
        self._timer = TimerTracker()
        self._progress = ProgressTracker()
        self._question = QuestionDisplay()
        self._timer_after_id = None
        self._book = None

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="交互式练习",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 4))

        # Setup bar (only shown before session starts)
        self._setup_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._setup_frame.grid(row=1, column=0, sticky="ew", padx=24, pady=4)

        ctk.CTkLabel(
            self._setup_frame, text="选择习题集:", font=ctk.CTkFont(size=13),
        ).pack(side="left", padx=(0, 6))

        self._book_var = ctk.StringVar(value="请选择...")
        self._book_menu = ctk.CTkOptionMenu(
            self._setup_frame, values=["请先刷新..."], variable=self._book_var,
            width=200,
        )
        self._book_menu.pack(side="left", padx=(0, 8))

        self._refresh_books_btn = ctk.CTkButton(
            self._setup_frame, text="刷新", width=60,
            command=self._on_refresh_books,
        )
        self._refresh_books_btn.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            self._setup_frame, text="学生姓名:", font=ctk.CTkFont(size=13),
        ).pack(side="left", padx=(0, 6))

        self._name_entry = ctk.CTkEntry(self._setup_frame, width=120, placeholder_text="小明")
        self._name_entry.pack(side="left", padx=(0, 12))

        self._start_btn = ctk.CTkButton(
            self._setup_frame, text="▶ 开始练习", height=32,
            command=self._on_start,
        )
        self._start_btn.pack(side="left")

        # Session info bar (shown during session)
        self._info_bar = ctk.CTkFrame(self, fg_color="transparent")
        self._info_bar.grid_columnconfigure(1, weight=1)

        self._progress_label = ctk.CTkLabel(
            self._info_bar, text="进度: 0/0",
            font=ctk.CTkFont(size=14),
        )
        self._progress_label.grid(row=0, column=0, sticky="w", padx=(0, 24))

        self._progress_bar = ctk.CTkProgressBar(self._info_bar, width=200)
        self._progress_bar.grid(row=0, column=1, sticky="ew", padx=(0, 12))
        self._progress_bar.set(0)

        self._timer_label = ctk.CTkLabel(
            self._info_bar, text="⏱ 00:00",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        self._timer_label.grid(row=0, column=2, sticky="e", padx=(0, 12))

        self._score_label = ctk.CTkLabel(
            self._info_bar, text="✓ 0  ✗ 0",
            font=ctk.CTkFont(size=14),
        )
        self._score_label.grid(row=0, column=3, sticky="e")

        # Question card
        self._question_card = ctk.CTkFrame(self)
        self._question_card.grid(row=3, column=0, sticky="ew", padx=24, pady=8)
        self._question_card.grid_columnconfigure(0, weight=1)

        self._question_index_label = ctk.CTkLabel(
            self._question_card, text="",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60"),
        )

        self._question_label = ctk.CTkLabel(
            self._question_card, text="",
            font=ctk.CTkFont(size=40, weight="bold"),
        )

        self._answer_entry = ctk.CTkEntry(
            self._question_card, width=180, height=45,
            font=ctk.CTkFont(size=24),
            placeholder_text="输入答案...",
            justify="center",
        )
        self._answer_entry.bind("<Return>", lambda e: self._on_submit())

        self._submit_btn = ctk.CTkButton(
            self._question_card, text="确认提交", height=38, width=120,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_submit,
        )

        # Feedback
        self._feedback_label = ctk.CTkLabel(
            self, text="",
            font=ctk.CTkFont(size=15, weight="bold"),
        )

        # Result area (shown after completion)
        self._result_frame = ctk.CTkFrame(self)

    def on_enter(self) -> None:
        self._on_refresh_books()
        self._show_setup()

    def on_leave(self) -> None:
        self._stop_timer()
        if self._session:
            self._session.detach_all()
            self._session = None

    # -- Setup phase --

    def _show_setup(self) -> None:
        self._setup_frame.grid()
        self._info_bar.grid_forget()
        self._question_card.grid_forget()
        self._feedback_label.grid_forget()
        self._result_frame.grid_forget()
        self._start_btn.configure(state="normal")

    def _on_refresh_books(self) -> None:
        files = self.controller.list_exercise_books()
        if not files:
            files = ["(无习题集)"]
        self._book_menu.configure(values=files)
        if files and files[0] != "(无习题集)":
            self._book_var.set(files[0])

    def _on_start(self) -> None:
        filename = self._book_var.get()
        if not filename or filename in ("请选择...", "(无习题集)"):
            self.show_error("无法开始", "请先选择习题集")
            return

        student_name = self._name_entry.get().strip() or "小明"

        try:
            self._book = self.controller.load_exercise_book(filename)
        except Exception as e:
            self.show_error("加载失败", str(e))
            return

        # Create session and attach observers
        self._session = self.controller.create_exercise_session(self._book, student_name)
        self._session.attach(self._score)
        self._session.attach(self._timer)
        self._session.attach(self._progress)
        self._session.attach(self._question)

        # Switch to session UI
        self._setup_frame.grid_forget()
        self._show_session_ui()

        # Start
        self._session.start()
        self._refresh_all_widgets()
        self._start_timer()
        self._answer_entry.focus()

    # -- Session UI --

    def _show_session_ui(self) -> None:
        self._info_bar.grid(row=1, column=0, sticky="ew", padx=24, pady=(8, 4))

        self._question_card.grid(row=3, column=0, sticky="ew", padx=24, pady=8)
        self._question_index_label.pack(pady=(16, 4))
        self._question_label.pack(pady=(4, 16))
        self._answer_entry.pack(pady=(0, 8))
        self._answer_entry.delete(0, "end")
        self._submit_btn.pack(pady=(4, 16))

        self._feedback_label.grid(row=4, column=0, padx=24, pady=4)

    # -- Timer --

    def _start_timer(self) -> None:
        self._tick()

    def _tick(self) -> None:
        if self._session and not self._session.is_completed:
            self._session.tick_timer()
            self._refresh_timer()
            self._timer_after_id = self.after(1000, self._tick)

    def _stop_timer(self) -> None:
        if self._timer_after_id is not None:
            self.after_cancel(self._timer_after_id)
            self._timer_after_id = None

    # -- Answer submission --

    def _on_submit(self) -> None:
        if not self._session or self._session.is_completed:
            return

        answer_str = self._answer_entry.get().strip()
        if not answer_str:
            self._feedback_label.configure(
                text="请输入答案", text_color=("orange", "orange"),
            )
            self._feedback_label.grid(row=4, column=0, padx=24, pady=4)
            return

        try:
            answer = int(answer_str)
        except ValueError:
            self._feedback_label.configure(
                text="请输入有效的整数", text_color=("red", "lightcoral"),
            )
            self._feedback_label.grid(row=4, column=0, padx=24, pady=4)
            return

        self._session.submit_answer(answer)
        self._refresh_all_widgets()

        if self._session.is_completed:
            self._on_session_complete()
        else:
            self._answer_entry.delete(0, "end")
            self._answer_entry.focus()

    # -- Widget refresh (called after observer notification) --

    def _refresh_all_widgets(self) -> None:
        self._refresh_question()
        self._refresh_progress()
        self._refresh_score()
        self._refresh_feedback()

    def _refresh_question(self) -> None:
        if self._session.is_completed:
            return
        self._question_index_label.configure(
            text=f"第 {self._progress.current_index} 题 / 共 {self._progress.total} 题",
        )
        formula = self._session.get_current_formula()
        self._question_label.configure(text=str(formula))

    def _refresh_progress(self) -> None:
        self._progress_label.configure(
            text=f"进度: {self._progress.label}",
        )
        self._progress_bar.set(self._progress.fraction)

    def _refresh_timer(self) -> None:
        self._timer_label.configure(text=f"⏱ {self._timer.formatted}")

    def _refresh_score(self) -> None:
        self._score_label.configure(
            text=f"✓ {self._score.correct}  ✗ {self._score.wrong}",
        )

    def _refresh_feedback(self) -> None:
        fb = self._score.last_feedback
        if not fb:
            return
        if fb.get("is_correct"):
            self._feedback_label.configure(
                text="✅ 正确！", text_color=("green", "lightgreen"),
            )
        else:
            self._feedback_label.configure(
                text=f"❌ 错误！正确答案是 {fb.get('correct_answer', '?')}",
                text_color=("red", "lightcoral"),
            )
        self._feedback_label.grid(row=4, column=0, padx=24, pady=4)

    # -- Completion --

    def _on_session_complete(self) -> None:
        self._stop_timer()

        # Hide question card
        self._question_card.grid_forget()
        self._feedback_label.grid_forget()

        # Show result
        result = self._session.get_graded_result()
        self._result_frame.grid(row=3, column=0, sticky="ew", padx=24, pady=8)
        self._result_frame.grid_columnconfigure(0, weight=1)

        for child in self._result_frame.winfo_children():
            child.destroy()

        ctk.CTkLabel(
            self._result_frame,
            text="🎉 练习完成！",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(pady=(20, 8))

        ctk.CTkLabel(
            self._result_frame,
            text=f"得分: {result.correct}/{result.total} ({result.score_percent:.0f}%)",
            font=ctk.CTkFont(size=20),
        ).pack(pady=4)

        ctk.CTkLabel(
            self._result_frame,
            text=f"用时: {self._timer.formatted}",
            font=ctk.CTkFont(size=16),
        ).pack(pady=4)

        if result.wrong_entries:
            ctk.CTkLabel(
                self._result_frame,
                text=f"错题: {result.wrong} 道",
                font=ctk.CTkFont(size=14),
                text_color=("red", "lightcoral"),
            ).pack(pady=4)

        # Save record
        try:
            record = self._session.get_record()
            for entry in record:
                entry.correct_answer = entry.formula.get_answer()
            filepath = self.controller.save_record(record)
            ctk.CTkLabel(
                self._result_frame,
                text=f"已保存至: {filepath}",
                font=ctk.CTkFont(size=11),
                text_color=("gray50", "gray60"),
            ).pack(pady=(8, 4))
        except Exception as e:
            ctk.CTkLabel(
                self._result_frame,
                text=f"保存失败: {e}",
                font=ctk.CTkFont(size=11),
                text_color=("red", "lightcoral"),
            ).pack(pady=(8, 4))

        # New session button
        ctk.CTkButton(
            self._result_frame, text="再来一次", height=36, width=120,
            font=ctk.CTkFont(size=14),
            command=self._on_restart,
        ).pack(pady=(12, 20))

    def _on_restart(self) -> None:
        self._stop_timer()
        if self._session:
            self._session.detach_all()
            self._session = None
        self._result_frame.grid_forget()
        self._show_setup()
```

- [ ] **Step 4: Verify import**

```bash
python3 -c "from src.gui.practice_page import PracticePage; print('PracticePage imported OK')"
```
Expected: `PracticePage imported OK`

- [ ] **Step 5: Run all tests**

```bash
python3 -m pytest tests/test_practice_page.py tests/test_exercise_session.py -v
```
Expected: ALL PASS (~25 tests)

- [ ] **Step 6: Commit**

```bash
git add src/gui/practice_page.py tests/test_practice_page.py
git commit -m "feat: add PracticePage with Observer pattern integration for interactive practice

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 12: StatsPage — 统计 & 错题重练

**Files:**
- Create: `src/gui/stats_page.py`

- [ ] **Step 1: Write StatsPage**

```python
# src/gui/stats_page.py
"""StatsPage — viewing statistics and generating error review."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController


class StatsPage(BasePage):
    """Page for viewing student stats and generating error review sets.

    UI: student filter + stats cards + error review generation.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._all_records = []

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="统计 & 错题",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 8))

        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", padx=24, pady=4)

        self._refresh_btn = ctk.CTkButton(
            toolbar, text="刷新数据", width=100,
            command=self._on_refresh,
        )
        self._refresh_btn.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            toolbar, text="筛选学生:", font=ctk.CTkFont(size=13),
        ).pack(side="left", padx=(12, 6))

        self._student_var = ctk.StringVar(value="全部学生")
        self._student_menu = ctk.CTkOptionMenu(
            toolbar, values=["全部学生"], variable=self._student_var,
            command=self._on_student_filter, width=140,
        )
        self._student_menu.pack(side="left", padx=(0, 8))

        self._export_btn = ctk.CTkButton(
            toolbar, text="📝 导出错题集", height=32,
            command=self._on_export_wrong,
        )
        self._export_btn.pack(side="right")

        # Content: stats cards + wrong list
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=2, column=0, sticky="nsew", padx=24, pady=8)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)

        # Stats cards row
        self._stats_row = ctk.CTkFrame(content, fg_color="transparent")
        self._stats_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self._stats_cards = {}

        # Wrong list
        self._wrong_frame = ctk.CTkScrollableFrame(content)
        self._wrong_frame.grid(row=1, column=0, sticky="nsew")
        self._wrong_frame.grid_columnconfigure(0, weight=1)

    def on_enter(self) -> None:
        self._on_refresh()

    def _on_refresh(self) -> None:
        all_files = self.controller.list_practice_records(status="graded")
        self._all_records = []
        for fname in all_files:
            try:
                r = self.controller.load_practice_record(fname)
                self._all_records.append(r)
            except Exception:
                continue

        # Update student filter
        students = sorted(set(
            r.student_name for r in self._all_records if r.student_name
        ))
        self._student_menu.configure(values=["全部学生"] + students)

        self._display_stats()

    def _display_stats(self) -> None:
        # Filter records
        selected = self._student_var.get()
        records = self._all_records
        if selected != "全部学生":
            records = [r for r in records if r.student_name == selected]

        # Clear stats cards
        for card in self._stats_cards.values():
            card.destroy()
        self._stats_cards.clear()

        if not records:
            ctk.CTkLabel(
                self._stats_row, text="暂无批改完成的记录",
                text_color=("gray50", "gray60"),
                font=ctk.CTkFont(size=14),
            ).pack(pady=20)
            return

        # Compute stats
        stats = self.controller.get_student_stats(records)

        labels_data = {
            "总练习次数": sum(s.total_exercises for s in stats.values()),
            "平均分": f"{sum(s.avg_score for s in stats.values()) / max(len(stats), 1):.1f}%",
            "总错题数": sum(s.total_wrong for s in stats.values()),
            "学生数": len(stats),
        }

        for i, (label, value) in enumerate(labels_data.items()):
            card = ctk.CTkFrame(self._stats_row)
            card.pack(side="left", padx=(0 if i == 0 else 12, 0), ipadx=16, ipady=12)
            ctk.CTkLabel(
                card, text=label, font=ctk.CTkFont(size=11),
                text_color=("gray50", "gray60"),
            ).pack(pady=(8, 0))
            ctk.CTkLabel(
                card, text=str(value), font=ctk.CTkFont(size=20, weight="bold"),
            ).pack(pady=(0, 8))
            self._stats_cards[label] = card

        # Per-student breakdown
        self._populate_wrong_list(records, stats)

    def _populate_wrong_list(self, records, stats) -> None:
        for child in self._wrong_frame.winfo_children():
            child.destroy()

        ctk.CTkLabel(
            self._wrong_frame, text="学生成绩明细",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", pady=(4, 8))

        row_idx = 1
        for name, stat in stats.items():
            # Header
            header = ctk.CTkFrame(self._wrong_frame, fg_color="transparent")
            header.grid(row=row_idx, column=0, sticky="ew", pady=(4, 2))
            ctk.CTkLabel(
                header, text=name, font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side="left", padx=(4, 12))
            ctk.CTkLabel(
                header,
                text=f"平均: {stat.avg_score:.1f}% | 最高: {stat.max_score:.1f}% | 最低: {stat.min_score:.1f}% | 错题: {stat.total_wrong}",
                font=ctk.CTkFont(size=12),
                text_color=("gray50", "gray60"),
            ).pack(side="left")
            row_idx += 1

            # Wrong formulas
            if stat.all_wrong_entries:
                wrong_text = "错题: "
                seen = set()
                unique_wrong = []
                for e in stat.all_wrong_entries:
                    key = str(e.formula)
                    if key not in seen:
                        seen.add(key)
                        unique_wrong.append(
                            f"{e.formula}(正确答案: {e.correct_answer})",
                        )
                wrong_text += ", ".join(unique_wrong[:15])
                if len(unique_wrong) > 15:
                    wrong_text += f" ... 等{len(unique_wrong)}题"

                ctk.CTkLabel(
                    self._wrong_frame, text=wrong_text,
                    font=ctk.CTkFont(size=11),
                    text_color=("gray40", "gray60"),
                    wraplength=700,
                ).grid(row=row_idx, column=0, sticky="w", padx=(20, 0), pady=(0, 4))
                row_idx += 1

    def _on_student_filter(self, choice: str) -> None:
        self._display_stats()

    def _on_export_wrong(self) -> None:
        selected = self._student_var.get()
        try:
            book = (
                self.controller.generate_error_review_from_records(
                    self._all_records, student_name=selected,
                )
                if selected != "全部学生"
                else self.controller.generate_error_review_from_records(
                    self._all_records,
                )
            )

            if book.is_empty():
                self.show_info("提示", "所选学生没有错题")
                return

            filepath = self.controller._storage.save_exercise_book(book)
            self.show_info(
                "导出成功",
                f"错题集已保存至:\n{filepath}\n\n共 {len(book)} 道错题",
            )
        except Exception as e:
            self.show_error("导出失败", str(e))
```

Note: GUIController needs two helper methods. We'll add them in the integration step.

- [ ] **Step 2: Add GUIController helper methods**

Edit `src/gui/gui_controller.py` — add these methods to the GUIController class:

```python
    def generate_error_review_from_records(
        self, records, student_name: str = "",
    ):
        """Generate an error review book from historical records."""
        return self._error_review.generate_from_records(
            records, student_name=student_name,
        )
```

- [ ] **Step 3: Verify import**

```bash
python3 -c "from src.gui.stats_page import StatsPage; print('StatsPage imported OK')"
```
Expected: `StatsPage imported OK`

- [ ] **Step 4: Commit**

```bash
git add src/gui/stats_page.py src/gui/gui_controller.py
git commit -m "feat: add StatsPage for student statistics and error review export

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 13: 入口更新 — main.py 切换到 GUI

**Files:**
- Modify: `src/main.py`

- [ ] **Step 1: Update main.py**

```python
"""Composition Root -- single entry point for the application."""

from src.gui.main_window import MainWindow


def main() -> None:
    """Create the GUI main window and start the event loop."""
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify the app can be imported without crashing**

```bash
python3 -c "from src.main import main; print('Main entry point imports OK')"
```
Expected: `Main entry point imports OK`

- [ ] **Step 3: Commit**

```bash
git add src/main.py
git commit -m "feat: switch entry point from CLI MenuController to GUI MainWindow

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

### Task 14: 运行全部测试验证 & 最终集成检查

- [ ] **Step 1: Run all tests**

```bash
python3 -m pytest tests/ -v
```
Expected: ALL PASS (~130+ tests)

- [ ] **Step 2: Verify full import chain**

```bash
python3 -c "
from src.observers.interfaces import IObserver, IObservable
from src.observers.exercise_session import ExerciseSession
from src.observers.session_observers import ScoreCard, TimerTracker, ProgressTracker, QuestionDisplay
from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController
from src.gui.main_window import MainWindow
from src.gui.generate_page import GeneratePage
from src.gui.browse_page import BrowsePage
from src.gui.answer_entry_page import AnswerEntryPage
from src.gui.grade_page import GradePage
from src.gui.practice_page import PracticePage
from src.gui.stats_page import StatsPage
print('All imports successful')
"
```
Expected: `All imports successful`

- [ ] **Step 3: Run business logic tests to confirm zero regression**

```bash
python3 -m pytest tests/test_formula.py tests/test_exercise_book.py tests/test_practice_record.py tests/test_grader.py tests/test_problem_generator.py tests/test_csv_storage.py tests/test_statistics_analyzer.py tests/test_error_review.py tests/test_score_calculator.py tests/test_strategies.py -v
```
Expected: ALL PASS (existing ~100 tests)

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "feat: complete GUI construction — all 6 pages, observer pattern, tests pass

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```
