"""ExerciseSession -- concrete observable for interactive practice state."""

from typing import List, Optional

from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry, GradedResult
from src.services.grader import Grader
from src.observers.interfaces import IObserver, IObservable


class ExerciseSession(IObservable):
    """Manages interactive practice session state and notifies observers.

    Event types emitted:
        SESSION_STARTED   -- when start() is called
        QUESTION_CHANGED  -- after advancing to next question
        TIMER_TICK        -- on each timer pulse (external source)
        ANSWER_SUBMITTED  -- after submit_answer() processes the answer
        SESSION_COMPLETED -- when all questions are answered

    Lifecycle: create -> attach observers -> start() -> submit_answer() x N
               -> pause()/resume() (optional) -> get_graded_result()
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
