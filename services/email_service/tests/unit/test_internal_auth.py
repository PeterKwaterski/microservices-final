import pytest
from fastapi import HTTPException

from middleware.internal_auth import require_caller


pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_require_caller_trims_user_id():
    caller = await require_caller(
        x_user_id="  auth0|user-1  ",
        x_user_email="  user@example.com ",
        authorization="Bearer t",
    )
    assert caller.user_id == "auth0|user-1"
    assert caller.email == "user@example.com"


@pytest.mark.parametrize(
    "x_user_id",
    [None, "", "   "],
)
@pytest.mark.asyncio
async def test_require_caller_rejects_missing_user_id(x_user_id):
    with pytest.raises(HTTPException) as exc_info:
        await require_caller(x_user_id=x_user_id, x_user_email=None, authorization=None)
    assert exc_info.value.status_code == 401
