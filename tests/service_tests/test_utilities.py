import types
import app.services.utilities as time_service

# time tests
def test_greeting_morning(monkeypatch):
    class FakeNow:
        hour = 8
        def strftime(self, fmt):
            return "Monday"

    monkeypatch.setattr(time_service, 'datetime', types.SimpleNamespace(now=lambda: FakeNow()))
    assert "Good Morning" in time_service.get_greeting_message()

def test_greeting_afternoon(monkeypatch):
    class FakeNow:
        hour = 13
        def strftime(self, fmt):
            return "Tuesday"

    monkeypatch.setattr(time_service, 'datetime', types.SimpleNamespace(now=lambda: FakeNow()))
    assert "Good Afternoon" in time_service.get_greeting_message()

def test_greeting_evening(monkeypatch):
    class FakeNow:
        hour = 22
        def strftime(self, fmt):
            return "Wednesday"
    monkeypatch.setattr(time_service, 'datetime', types.SimpleNamespace(now=lambda: FakeNow()))
    assert "Good Evening" in time_service.get_greeting_message()


def test_greeting_midnight(monkeypatch):
    class FakeNow:
        hour = 0
        def strftime(self, fmt):
            return "Thursday"

    monkeypatch.setattr(time_service, 'datetime', types.SimpleNamespace(now=lambda: FakeNow()))
    assert "Good Morning" in time_service.get_greeting_message()
