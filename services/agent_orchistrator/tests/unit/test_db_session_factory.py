import db.session as db_session
from db.session import get_async_session_factory


def test_get_async_session_factory_returns_live_global(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(db_session, 'async_session_factory', sentinel)
    monkeypatch.setattr(db_session, '_ensure_engine', lambda: None)

    assert get_async_session_factory() is sentinel
