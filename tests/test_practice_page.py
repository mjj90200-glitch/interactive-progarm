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

        # Answer Q3 correctly -- session complete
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

        session.submit_answer(3)     # correct
        session.submit_answer(999)   # wrong
        session.submit_answer(6)     # correct

        assert "SESSION_STARTED" in recorder.events
        assert "ANSWER_SUBMITTED" in recorder.events
        assert "QUESTION_CHANGED" in recorder.events
        assert "SESSION_COMPLETED" in recorder.events

        assert recorder.events[0] == "SESSION_STARTED"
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
        assert timer.elapsed_seconds == 0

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
