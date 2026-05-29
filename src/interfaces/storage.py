# src/interfaces/storage.py
from abc import ABC, abstractmethod
from typing import List
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord


class IStorage(ABC):
    """Abstract interface for data persistence."""

    @abstractmethod
    def save_exercise_book(self, book: ExerciseBook, filename: str = "") -> str:
        """Save an exercise book, return file path."""

    @abstractmethod
    def load_exercise_book(self, filename: str) -> ExerciseBook:
        """Load an exercise book from file."""

    @abstractmethod
    def list_exercise_books(self) -> List[str]:
        """List all saved exercise book filenames."""

    @abstractmethod
    def save_practice_record(self, record: PracticeRecord, filename: str = "") -> str:
        """Save a practice record, return file path."""

    @abstractmethod
    def load_practice_record(self, filename: str) -> PracticeRecord:
        """Load a single practice record from file."""

    @abstractmethod
    def list_practice_records(self, status: str = "") -> List[str]:
        """List practice record filenames, optionally filtered by status."""

    @abstractmethod
    def update_practice_record(self, record: PracticeRecord, filename: str) -> str:
        """Update an existing practice record (re-write to same file)."""
