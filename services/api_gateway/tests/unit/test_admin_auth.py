import pytest
from fastapi import HTTPException

from config import ADMIN_STATISTICS_PERMISSION
from middleware.authentication import _user_has_admin_permission, require_admin
from schemas.emails import UserContext

pytestmark = pytest.mark.unit


def test_user_has_admin_permission_from_list():
    user = UserContext(
        user_id='u1',
        email='a@b.com',
        access_token='t',
        permissions=[ADMIN_STATISTICS_PERMISSION],
    )
    assert _user_has_admin_permission(user) is True


def test_user_has_admin_permission_from_scope():
    user = UserContext(
        user_id='u1',
        email='a@b.com',
        access_token='t',
        scopes=f'read:emails {ADMIN_STATISTICS_PERMISSION}',
    )
    assert _user_has_admin_permission(user) is True


def test_user_missing_admin_permission():
    user = UserContext(user_id='u1', email='a@b.com', access_token='t')
    assert _user_has_admin_permission(user) is False


@pytest.mark.asyncio
async def test_require_admin_raises_forbidden():
    user = UserContext(user_id='u1', email='a@b.com', access_token='t')
    with pytest.raises(HTTPException) as exc:
        require_admin(user)
    assert exc.value.status_code == 403
