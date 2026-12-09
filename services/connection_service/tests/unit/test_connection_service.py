from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from db.models import ProviderConnection
from middleware.internal_auth import CallerContext
from schemas.connections import RegisterConnectionRequest
from services import connection_service as svc
from tests.constants import USER_ID

pytestmark = pytest.mark.unit


def _row(
    *,
    provider: str = "google",
    account_key: str = "user@example.com",
    status: str = "active",
) -> ProviderConnection:
    return ProviderConnection(
        id=uuid4(),
        user_id=USER_ID,
        provider=provider,
        account_key=account_key,
        status=status,
        encrypted_refresh_token="enc",
    )


def test_account_key_from_mailbox_email():
    body = RegisterConnectionRequest(
        provider="google",
        mailbox_email="User@Example.com",
        refresh_token="rt",
    )
    assert svc._account_key(body) == "user@example.com"


def test_account_key_requires_mailbox_or_key():
    body = RegisterConnectionRequest(provider="github", refresh_token="rt")
    with pytest.raises(HTTPException) as exc:
        svc._account_key(body)
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_register_connection_publishes_and_returns_backfill():
    caller = CallerContext(user_id=USER_ID, email=None)
    body = RegisterConnectionRequest(
        provider="google",
        mailbox_email="user@example.com",
        refresh_token="rt",
        access_token="at",
    )
    row = _row()
    session = AsyncMock()
    publish = AsyncMock()

    with (
        patch(
            "services.connection_service.connections_repo.upsert_connection",
            new=AsyncMock(return_value=row),
        ),
        patch(
            "services.connection_service.connections_repo.get_capabilities",
            new=AsyncMock(return_value=["mail"]),
        ),
        patch("services.connection_service.publish_connection_changed", new=publish),
    ):
        result = await svc.register_connection(caller, session, body)

    assert result.backfill_status == "started"
    assert result.provider == "google"
    publish.assert_awaited_once()
    assert publish.await_args.kwargs["event"] == "linked"


@pytest.mark.asyncio
async def test_list_user_connections_skips_revoked():
    caller = CallerContext(user_id=USER_ID, email=None)
    active = _row(status="active")
    revoked = _row(account_key="old@example.com", status="revoked")
    session = AsyncMock()

    with (
        patch(
            "services.connection_service.connections_repo.list_connections",
            new=AsyncMock(return_value=[active, revoked]),
        ),
        patch(
            "services.connection_service.connections_repo.get_capabilities",
            new=AsyncMock(return_value=["mail"]),
        ),
    ):
        result = await svc.list_user_connections(caller, session)

    assert len(result.items) == 1
    assert result.items[0].account_key == active.account_key


@pytest.mark.asyncio
async def test_disconnect_not_found():
    caller = CallerContext(user_id=USER_ID, email=None)
    session = AsyncMock()

    with patch(
        "services.connection_service.connections_repo.revoke_connection",
        new=AsyncMock(return_value=None),
    ):
        with pytest.raises(HTTPException) as exc:
            await svc.disconnect(caller, session, "missing@example.com")

    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_token_bundle_inactive_connection():
    session = AsyncMock()
    row = _row(status="revoked")

    with patch(
        "services.connection_service.connections_repo.get_connection_by_account",
        new=AsyncMock(return_value=row),
    ):
        with pytest.raises(HTTPException) as exc:
            await svc.token_bundle_for_account(session, USER_ID, "user@example.com")

    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_token_bundle_returns_decrypted_tokens():
    session = AsyncMock()
    row = _row(provider="github", account_key="octocat")
    expires = datetime(2025, 1, 1, tzinfo=timezone.utc)

    with (
        patch(
            "services.connection_service.connections_repo.get_connection_by_account",
            new=AsyncMock(return_value=row),
        ),
        patch(
            "services.connection_service.connections_repo.get_capabilities",
            new=AsyncMock(return_value=["github_api"]),
        ),
        patch(
            "services.connection_service.connections_repo.decrypt_tokens",
            return_value=MagicMock(
                refresh_token="rt",
                access_token="at",
                access_token_expires_at=expires,
            ),
        ),
    ):
        bundle = await svc.token_bundle_for_account(session, USER_ID, "octocat")

    assert bundle.refresh_token == "rt"
    assert bundle.capabilities == ["github_api"]
