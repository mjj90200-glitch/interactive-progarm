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
