from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from functools import lru_cache
import jwt
from jwt import InvalidTokenError, PyJWKClient

from schemas.emails import UserContext
from config import ADMIN_STATISTICS_PERMISSION, AUTH0_API_AUDIENCE, AUTH0_DOMAIN

security = HTTPBearer(auto_error=False)
AUTH0_ISSUER = f'https://{AUTH0_DOMAIN}/'
JWKS_URL = f'{AUTH0_ISSUER}.well-known/jwks.json'

@lru_cache
def jwks_client() -> PyJWKClient:
    return PyJWKClient(JWKS_URL, cache_keys=True)

def decode_auth0_token(token: str) -> dict:
    if not AUTH0_DOMAIN or not AUTH0_API_AUDIENCE:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='Auth0 is not configured')
    try:
        signing_key = jwks_client().get_signing_key_from_jwt(token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail='Unable to reach authentication provider')
    return jwt.decode(token, signing_key.key, algorithms=['RS256'], audience=AUTH0_API_AUDIENCE, issuer=AUTH0_ISSUER)

def email_from_claims(claims: dict) -> str:
    for key in ('email', f'yourapp.com/email'):
        value = claims.get(key)
        if isinstance(value, str) and value:
            return value
    return ''

def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> UserContext:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Not authenticated', headers={'WWW-Authenticate': 'Bearer'})
    try:
        claims = decode_auth0_token(credentials.credentials)
    except InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid or expired token', headers={'WWW-Authenticate': 'Bearer'}) from None

    sub = claims.get('sub')
    if not sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Token missing subject', headers={'WWW-Authenticate': 'Bearer'})

    scopes = claims.get('scope')
    permissions_claim = claims.get('permissions')
    permissions: list[str] = []
    if isinstance(permissions_claim, list):
        permissions = [str(p) for p in permissions_claim]
        if scopes is None:
            scopes = ' '.join(permissions)

    return UserContext(
        user_id=str(sub),
        email=email_from_claims(claims),
        access_token=credentials.credentials,
        scopes=scopes if isinstance(scopes, str) else None,
        permissions=permissions,
    )


def _user_has_admin_permission(user: UserContext) -> bool:
    if ADMIN_STATISTICS_PERMISSION in user.permissions:
        return True
    if user.scopes:
        return ADMIN_STATISTICS_PERMISSION in user.scopes.split()
    return False


def require_admin(user: UserContext = Depends(get_current_user)) -> UserContext:
    if not _user_has_admin_permission(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Admin statistics permission required',
        )
    return user
