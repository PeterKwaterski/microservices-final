from dataclasses import dataclass

from fastapi import Header, HTTPException, status


@dataclass
class CallerContext:
    user_id: str


def normalize_caller_id(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


async def require_caller(
    x_user_id: str | None = Header(None, alias='X-User-Id'),
) -> CallerContext:
    user_id = normalize_caller_id(x_user_id)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Missing caller identity',
        )
    return CallerContext(user_id=user_id)
