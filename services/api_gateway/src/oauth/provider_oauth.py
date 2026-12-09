import base64
import hashlib
import hmac
import json
import os
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx2

from config import (
    GITHUB_CLIENT_ID,
    GITHUB_CLIENT_SECRET,
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    MICROSOFT_CLIENT_ID,
    MICROSOFT_CLIENT_SECRET,
    MICROSOFT_TENANT_ID,
    OAUTH_REDIRECT_BASE_URL,
    OAUTH_STATE_SECRET,
)
from schemas.accounts import ProviderName

Provider = ProviderName

GOOGLE_AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
GOOGLE_TOKEN_URL = 'https://oauth2.googleapis.com/token'
GOOGLE_USERINFO_URL = 'https://www.googleapis.com/oauth2/v3/userinfo'
GOOGLE_SCOPES = ['https://mail.google.com/', 'openid', 'email', 'profile']

MS_AUTH_URL = f'https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/oauth2/v2.0/authorize'
MS_TOKEN_URL = f'https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/oauth2/v2.0/token'
MS_GRAPH_ME_URL = 'https://graph.microsoft.com/v1.0/me'
GITHUB_AUTH_URL = 'https://github.com/login/oauth/authorize'
GITHUB_TOKEN_URL = 'https://github.com/login/oauth/access_token'
GITHUB_USER_URL = 'https://api.github.com/user'
GITHUB_SCOPES = ['repo', 'read:user']

MS_SCOPES = [
    'https://graph.microsoft.com/Mail.ReadWrite',
    'https://graph.microsoft.com/User.Read',
    'https://graph.microsoft.com/Chat.Read',
    'https://graph.microsoft.com/Chat.ReadWrite',
    'https://graph.microsoft.com/ChatMessage.Send',
    'offline_access',
]


@dataclass(frozen=True)
class OAuthTokenBundle:
    refresh_token: str
    access_token: str | None
    access_token_expires_at: datetime | None
    mailbox_email: str
    provider_account_id: str | None


def state_secret() -> str:
    secret = os.getenv('OAUTH_STATE_SECRET') or OAUTH_STATE_SECRET
    if not secret:
        raise RuntimeError('OAUTH_STATE_SECRET is not configured')
    return secret


def sign_state(payload: dict) -> str:
    secret = state_secret()
    body = json.dumps(payload, separators=(',', ':'), sort_keys=True).encode('utf-8')
    signature = hmac.new(secret.encode('utf-8'), body, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(body + b'.' + signature).decode('ascii')


def create_oauth_state(
    user_id: str,
    provider: Provider,
    *,
    backfill_max_messages: int | None = None,
) -> str:
    payload = {
        'user_id': user_id,
        'provider': provider,
        'nonce': secrets.token_urlsafe(16),
    }
    if backfill_max_messages is not None:
        payload['backfill_max_messages'] = backfill_max_messages
    return sign_state(payload)


def parse_oauth_state(state: str) -> dict:
    secret = state_secret()
    raw = base64.urlsafe_b64decode(state.encode('ascii'))
    sep = raw.find(b'.')
    if sep < 0:
        raise ValueError('Invalid OAuth state format')
    body = raw[:sep]
    signature = raw[sep + 1 :]
    if len(signature) != hashlib.sha256().digest_size:
        raise ValueError('Invalid OAuth state format')
    expected = hmac.new(secret.encode('utf-8'), body, hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError('Invalid OAuth state signature')
    return json.loads(body.decode('utf-8'))


def redirect_uri(provider: Provider) -> str:
    if not OAUTH_REDIRECT_BASE_URL:
        raise RuntimeError('OAUTH_REDIRECT_BASE_URL is not configured')
    base = OAUTH_REDIRECT_BASE_URL.rstrip('/')
    return f'{base}/accounts/{provider}/callback'


def build_authorize_url(provider: Provider, state: str) -> str:
    if provider == 'github':
        if not GITHUB_CLIENT_ID:
            raise RuntimeError('GITHUB_CLIENT_ID is not configured')
        params = {
            'client_id': GITHUB_CLIENT_ID,
            'redirect_uri': redirect_uri(provider),
            'scope': ' '.join(GITHUB_SCOPES),
            'state': state,
        }
        return f'{GITHUB_AUTH_URL}?{urlencode(params)}'
    if provider == 'google':
        if not GOOGLE_CLIENT_ID:
            raise RuntimeError('GOOGLE_CLIENT_ID is not configured')
        params = {
            'client_id': GOOGLE_CLIENT_ID,
            'redirect_uri': redirect_uri(provider),
            'response_type': 'code',
            'scope': ' '.join(GOOGLE_SCOPES),
            'access_type': 'offline',
            'prompt': 'consent',
            'state': state,
        }
        return f'{GOOGLE_AUTH_URL}?{urlencode(params)}'
    if not MICROSOFT_CLIENT_ID:
        raise RuntimeError('MICROSOFT_CLIENT_ID is not configured')
    params = {
        'client_id': MICROSOFT_CLIENT_ID,
        'redirect_uri': redirect_uri(provider),
        'response_type': 'code',
        'scope': ' '.join(MS_SCOPES),
        'state': state,
    }
    return f'{MS_AUTH_URL}?{urlencode(params)}'


async def exchange_code(provider: Provider, code: str) -> OAuthTokenBundle:
    if provider == 'google':
        return await exchange_google(code)
    if provider == 'github':
        return await exchange_github(code)
    return await exchange_microsoft(code)


async def exchange_github(code: str) -> OAuthTokenBundle:
    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:
        raise RuntimeError('GitHub OAuth credentials are not configured')
    async with httpx2.AsyncClient(timeout=httpx2.Timeout(30.0)) as client:
        token_response = await client.post(
            GITHUB_TOKEN_URL,
            headers={'Accept': 'application/json'},
            data={
                'client_id': GITHUB_CLIENT_ID,
                'client_secret': GITHUB_CLIENT_SECRET,
                'code': code,
                'redirect_uri': redirect_uri('github'),
            },
        )
        token_response.raise_for_status()
        token_payload = token_response.json()
        access_token = token_payload.get('access_token')
        refresh_token = token_payload.get('refresh_token') or access_token
        if not refresh_token:
            raise ValueError('GitHub did not return a token')
        user_resp = await client.get(
            GITHUB_USER_URL,
            headers={'Authorization': f'Bearer {access_token}', 'Accept': 'application/json'},
        )
        user_resp.raise_for_status()
        login = user_resp.json().get('login') or 'github-user'
    return OAuthTokenBundle(
        refresh_token=refresh_token,
        access_token=access_token,
        access_token_expires_at=None,
        mailbox_email=login,
        provider_account_id=login,
    )


async def exchange_google(code: str) -> OAuthTokenBundle:
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise RuntimeError('Google OAuth credentials are not configured')
    data = {
        'code': code,
        'client_id': GOOGLE_CLIENT_ID,
        'client_secret': GOOGLE_CLIENT_SECRET,
        'redirect_uri': redirect_uri('google'),
        'grant_type': 'authorization_code',
    }
    async with httpx2.AsyncClient(timeout=httpx2.Timeout(30.0)) as client:
        token_response = await client.post(GOOGLE_TOKEN_URL, data=data)
        token_response.raise_for_status()
        token_payload = token_response.json()
        access_token = token_payload.get('access_token')
        refresh_token = token_payload.get('refresh_token')
        if not refresh_token:
            raise ValueError('Google did not return a refresh token')
        expires_in = token_payload.get('expires_in')
        expiry = None
        if expires_in is not None:
            expiry = datetime.now(UTC) + timedelta(seconds=int(expires_in))
        profile_response = await client.get(
            GOOGLE_USERINFO_URL,
            headers={'Authorization': f'Bearer {access_token}'},
        )
        profile_response.raise_for_status()
        profile = profile_response.json()
    return OAuthTokenBundle(
        refresh_token=refresh_token,
        access_token=access_token,
        access_token_expires_at=expiry,
        mailbox_email=profile.get('email') or '',
        provider_account_id=profile.get('sub'),
    )


async def exchange_microsoft(code: str) -> OAuthTokenBundle:
    if not MICROSOFT_CLIENT_ID or not MICROSOFT_CLIENT_SECRET:
        raise RuntimeError('Microsoft OAuth credentials are not configured')
    data = {
        'code': code,
        'client_id': MICROSOFT_CLIENT_ID,
        'client_secret': MICROSOFT_CLIENT_SECRET,
        'redirect_uri': redirect_uri('microsoft'),
        'grant_type': 'authorization_code',
    }
    async with httpx2.AsyncClient(timeout=httpx2.Timeout(30.0)) as client:
        token_response = await client.post(MS_TOKEN_URL, data=data)
        token_response.raise_for_status()
        token_payload = token_response.json()
        access_token = token_payload.get('access_token')
        refresh_token = token_payload.get('refresh_token')
        if not refresh_token:
            raise ValueError('Microsoft did not return a refresh token')
        expires_in = token_payload.get('expires_in')
        expiry = None
        if expires_in is not None:
            expiry = datetime.now(UTC) + timedelta(seconds=int(expires_in))
        profile_response = await client.get(
            MS_GRAPH_ME_URL,
            headers={'Authorization': f'Bearer {access_token}'},
        )
        profile_response.raise_for_status()
        profile = profile_response.json()
    mailbox = profile.get('mail') or profile.get('userPrincipalName') or ''
    return OAuthTokenBundle(
        refresh_token=refresh_token,
        access_token=access_token,
        access_token_expires_at=expiry,
        mailbox_email=mailbox,
        provider_account_id=profile.get('id'),
    )
