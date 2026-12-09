import pytest
from fastapi import HTTPException

from middleware.internal_auth import require_caller, require_service

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_require_caller_trims_user_id():
    caller = await require_caller(
        x_user_id="  auth0|user-1  ",
        x_user_email="user@example.com",
    )
    assert caller.user_id == "auth0|user-1"
    assert caller.email == "user@example.com"


@pytest.mark.parametrize("x_user_id", [None, "", "   "])
@pytest.mark.asyncio
async def test_require_caller_rejects_missing_user_id(x_user_id):
    with pytest.raises(HTTPException) as exc_info:
        await require_caller(x_user_id=x_user_id, x_user_email=None)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_require_service_accepts_valid_secret(monkeypatch):
    monkeypatch.setattr("middleware.internal_auth.INTERNAL_SERVICE_SECRET", "secret-1")
    service_id = await require_service(
        x_service_id="teams-service",
        x_internal_secret="secret-1",
    )
    assert service_id == "teams-service"


@pytest.mark.asyncio
async def test_require_service_rejects_bad_secret(monkeypatch):
    monkeypatch.setattr("middleware.internal_auth.INTERNAL_SERVICE_SECRET", "secret-1")
    with pytest.raises(HTTPException) as exc_info:
        await require_service(x_service_id="x", x_internal_secret="wrong")
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_require_service_requires_service_id(monkeypatch):
    monkeypatch.setattr("middleware.internal_auth.INTERNAL_SERVICE_SECRET", "secret-1")
    with pytest.raises(HTTPException) as exc_info:
        await require_service(x_service_id=None, x_internal_secret="secret-1")
    assert exc_info.value.status_code == 400
