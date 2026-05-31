"""GUI observer components that react to ExerciseSession events.

Each component implements IObserver and holds its display state.
The actual CTk widget rendering is done in PracticePage -- these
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
