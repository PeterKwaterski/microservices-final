from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException, status

from exceptions import UpstreamEmailError
from uuid import UUID

from schemas.emails import EmailDetail, EmailListResponse, SendDraftResponse, ThreadResponse
from services import email_gateway
from tests.conftest import SAMPLE_EMAIL_ID, SAMPLE_THREAD_ID


pytestmark = pytest.mark.unit


def test_outbound_headers_includes_user_fields(sample_user):
    headers = email_gateway.outbound_headers(sample_user)
    assert headers["X-User-Id"] == sample_user.user_id
    assert headers["X-User-Email"] == sample_user.email
    assert headers["Authorization"] == f"Bearer {sample_user.access_token}"
    assert headers["X-User-Scopes"] == sample_user.scopes


def test_outbound_headers_omits_scopes_when_none(sample_user):
    sample_user = sample_user.model_copy(update={"scopes": None})
    headers = email_gateway.outbound_headers(sample_user)
    assert "X-User-Scopes" not in headers


def test_get_fastapi_status_maps_known_codes():
    assert email_gateway.get_fastapi_status(503) == status.HTTP_503_SERVICE_UNAVAILABLE
    assert email_gateway.get_fastapi_status(404) == status.HTTP_404_NOT_FOUND


def test_get_fastapi_status_unknown_code_raises_key_error():
    with pytest.raises(KeyError):
        email_gateway.get_fastapi_status(401)


@pytest.mark.asyncio
async def test_retrieve_emails_success(sample_user, sample_email_list):
    expected = EmailListResponse.model_validate(sample_email_list)
    with patch("services.email_gateway.get_emails", new=AsyncMock(return_value=expected)) as mock_get:
        result = await email_gateway.retrieve_emails(sample_user, 1, 20, folder="inbox")
    assert result == expected
    mock_get.assert_awaited_once()
    headers_arg = mock_get.await_args.args[0]
    assert headers_arg["X-User-Id"] == sample_user.user_id


@pytest.mark.asyncio
async def test_retrieve_email_maps_upstream_error(sample_user):
    with patch(
        "services.email_gateway.get_email",
        new=AsyncMock(side_effect=UpstreamEmailError("missing", 404)),
    ):
        with pytest.raises(HTTPException) as exc:
            await email_gateway.retrieve_email(sample_user, SAMPLE_EMAIL_ID)
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc.value.detail == "missing"


@pytest.mark.asyncio
async def test_retrieve_thread_success(sample_user, sample_thread):
    expected = ThreadResponse.model_validate(sample_thread)
    with patch("services.email_gateway.get_email_thread", new=AsyncMock(return_value=expected)):
        result = await email_gateway.retrieve_thread(sample_user, SAMPLE_EMAIL_ID)
    assert result.thread_id == UUID(SAMPLE_THREAD_ID)


@pytest.mark.asyncio
async def test_request_draft_sending_success(sample_user, sample_send_draft_response):
    expected = SendDraftResponse.model_validate(sample_send_draft_response)
    with patch("services.email_gateway.send_draft", new=AsyncMock(return_value=expected)):
        result = await email_gateway.request_draft_sending(sample_user, "draft-1", None)
    assert result.status == "queued"


@pytest.mark.asyncio
async def test_request_draft_sending_maps_upstream_504(sample_user):
    with patch(
        "services.email_gateway.send_draft",
        new=AsyncMock(side_effect=UpstreamEmailError("timeout", 504)),
    ):
        with pytest.raises(HTTPException) as exc:
            await email_gateway.request_draft_sending(sample_user, "draft-1", None)
    assert exc.value.status_code == status.HTTP_504_GATEWAY_TIMEOUT