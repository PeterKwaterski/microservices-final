import hmac
from dataclasses import dataclass

from fastapi import Header, HTTPException, status

from config import INTERNAL_SERVICE_SECRET


@dataclass
class CallerContext:
    user_id: str
    email: str | None


async def require_caller(
    x_user_id: str | None = Header(None, alias='X-User-Id'),
    x_user_email: str | None = Header(None, alias='X-User-Email'),
) -> CallerContext:
    if not x_user_id or not x_user_id.strip():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Missing caller')
    return CallerContext(user_id=x_user_id.strip(), email=x_user_email)


async def require_service(
    x_service_id: str | None = Header(None, alias='X-Service-Id'),
    x_internal_secret: str | None = Header(None, alias='X-Internal-Secret'),
) -> str:
    if not INTERNAL_SERVICE_SECRET or not hmac.compare_digest(x_internal_secret or '', INTERNAL_SERVICE_SECRET):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid service auth')
    if not x_service_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Missing service id')
    return x_service_id
