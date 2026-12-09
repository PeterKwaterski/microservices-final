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
