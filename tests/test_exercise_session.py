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


# ── ExerciseSession tests ────────────────────────────────────────────

from src.observers.exercise_session import ExerciseSession
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula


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
        assert session.current_index == 0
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


# ── SessionObserver tests ────────────────────────────────────────────

from src.observers.session_observers import (
    ScoreCard, TimerTracker, ProgressTracker, QuestionDisplay,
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

    def test_progress_tracker_updates(self):
        progress = ProgressTracker()
        progress.update("SESSION_STARTED", {"total": 10})
        assert progress.total == 10
        assert progress.current_index == 1
        assert progress.label == "1/10"

        progress.update("QUESTION_CHANGED", {"index": 5})
        assert progress.current_index == 5
        assert progress.label == "5/10"

    def test_question_display_updates(self):
        qd = QuestionDisplay()
        qd.update("SESSION_STARTED", {"total": 10, "student_name": "test"})
        assert qd.index == 1

        qd.update("QUESTION_CHANGED", {"index": 3, "formula_text": "5 + 3 = "})
        assert qd.index == 3
        assert qd.formula_text == "5 + 3 = "
