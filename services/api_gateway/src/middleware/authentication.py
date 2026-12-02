from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from schemas.emails import TokenPayload, UserContext

security = HTTPBearer(auto_error=False)

def validate_access_token(token: str) -> TokenPayload:
    pass

def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> UserContext:
    if credentials is None or not validate_access_token(credentials.credentials):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Not authenticated', headers={'WWW-Authenticate': 'Bearer'})
    return None

def require_authentication():
    pass