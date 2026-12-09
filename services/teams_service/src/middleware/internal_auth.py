from dataclasses import dataclass
from fastapi import Header, HTTPException


@dataclass
class CallerContext:
    user_id: str
    email: str | None


async def require_caller(
    x_user_id: str | None = Header(None, alias='X-User-Id'),
    x_user_email: str | None = Header(None, alias='X-User-Email'),
) -> CallerContext:
    if not x_user_id:
        raise HTTPException(status_code=401, detail='Missing caller')
    return CallerContext(user_id=x_user_id.strip(), email=x_user_email)
