import hmac
from dataclasses import dataclass

from fastapi import Header, HTTPException, status

@dataclass
class CallerContext:
    user_id: str
    email: str | None
    authorization: str | None


def normalize_caller_id(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


async def require_caller(
    x_user_id: str | None = Header(None, alias='X-User-Id'),
    x_user_email: str | None = Header(None, alias='X-User-Email'),
    authorization: str | None = Header(None),
) -> CallerContext:
    user_id = normalize_caller_id(x_user_id)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Missing caller identity',
        )
    email = normalize_caller_id(x_user_email)
    return CallerContext(user_id=user_id, email=email, authorization=authorization)


async def require_user_action(
    x_user_action_token: str | None = Header(None, alias='X-User-Action-Token'),
) -> None:
    """Allow destructive actions (deleting mail) only when the request came through the
    gateway on behalf of a signed-in user. The agent never holds this token."""
    from config import USER_ACTION_SECRET

    if not USER_ACTION_SECRET or not x_user_action_token or not hmac.compare_digest(
        x_user_action_token, USER_ACTION_SECRET
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Deleting mail requires a request from the user',
        )
