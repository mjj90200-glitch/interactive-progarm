"""GUIController -- GUI-side orchestrator, replaces MenuController for GUI mode."""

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

    Thin controller -- delegates all real work to Service/Storage layers.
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

    def generate_error_review_from_records(
        self, records, student_name: str = "",
    ):
        """Generate an error review book from historical records."""
        return self._error_review.generate_from_records(
            records, student_name=student_name,
        )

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
