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
