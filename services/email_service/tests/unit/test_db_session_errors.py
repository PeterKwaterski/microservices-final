from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import OperationalError

from db import session as db_session
from exceptions import UpstreamSQLError

pytestmark = pytest.mark.unit


def _fake_factory():
    session = MagicMock(commit=AsyncMock(), rollback=AsyncMock())
    cm = MagicMock(__aenter__=AsyncMock(return_value=session), __aexit__=AsyncMock(return_value=False))
    return MagicMock(return_value=cm), session


@pytest.mark.asyncio
async def test_http_errors_keep_their_status_and_roll_back():
    factory, session = _fake_factory()
    with patch.object(db_session, 'async_session_factory', factory):
        gen = db_session.get_db()
        await gen.__anext__()
        with pytest.raises(HTTPException) as exc:
            await gen.athrow(HTTPException(status_code=404, detail='Email not found'))
    assert exc.value.status_code == 404  # used to be turned into a 500 "SQL error"
    session.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_database_errors_become_upstream_sql_errors():
    factory, _ = _fake_factory()
    with patch.object(db_session, 'async_session_factory', factory):
        gen = db_session.get_db()
        await gen.__anext__()
        with pytest.raises(UpstreamSQLError):
            await gen.athrow(OperationalError('SELECT 1', {}, Exception('db down')))
