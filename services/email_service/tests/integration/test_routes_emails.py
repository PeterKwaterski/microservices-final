from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from schemas.emails import EmailDetail, EmailListResponse, EmailSummary, ThreadResponse
from tests.constants import SAMPLE_EMAIL_ID, SAMPLE_THREAD_ID


pytestmark = pytest.mark.integration


def test_list_emails_response_shape(client, caller_headers, sample_summary_dict):
    payload = EmailListResponse(
        items=[EmailSummary.model_validate(sample_summary_dict)],
        total=1,
        page=1,
        page_size=20,
    )
    with patch("routes.emails.retrieve_emails", new=AsyncMock(return_value=payload)):
        response = client.get(
            "/emails",
            headers=caller_headers,
            params={"page": 1, "page_size": 20, "folder": "inbox", "query": "hello"},
        )
    assert response.status_code == 200
    body = EmailListResponse.model_validate(response.json())
    assert body.total == 1
    assert body.items[0].email_id == SAMPLE_EMAIL_ID


def test_get_email_requires_email_id_query_param(client, caller_headers):
    response = client.get("/email", headers=caller_headers)
    assert response.status_code == 422


def test_get_email_wireup_calls_service(client, caller_headers, sample_email_detail_dict):
    """Fails until the route delegates to services.email_service.retrieve_email (not `pass`)."""
    detail = EmailDetail.model_validate(sample_email_detail_dict)
    with patch("services.email_service.retrieve_email", new=AsyncMock(return_value=detail)):
        response = client.get(
            "/email",
            headers=caller_headers,
            params={"email_id": str(SAMPLE_EMAIL_ID)},
        )
    assert response.status_code == 200
    body = response.json()
    assert body is not None
    assert EmailDetail.model_validate(body).summary.subject == "Hello"


def test_get_thread_requires_email_id(client, caller_headers):
    response = client.get("/thread", headers=caller_headers)
    assert response.status_code == 422


def test_get_thread_wireup_calls_service(client, caller_headers, sample_thread_dict):
    """Fails until GET /thread is wired to services.email_service.retrieve_thread."""
    thread = ThreadResponse.model_validate(sample_thread_dict)
    with patch("services.email_service.retrieve_thread", new=AsyncMock(return_value=thread)):
        response = client.get(
            "/thread",
            headers=caller_headers,
            params={"email_id": str(SAMPLE_EMAIL_ID)},
        )
    assert response.status_code == 200
    assert ThreadResponse.model_validate(response.json()).thread_id == SAMPLE_THREAD_ID


def test_get_email_returns_404_when_not_found(client, caller_headers):
    from fastapi import HTTPException

    with patch(
        "services.email_service.retrieve_email",
        new=AsyncMock(side_effect=HTTPException(status_code=404, detail="Email not found")),
    ):
        response = client.get(
            "/email",
            headers=caller_headers,
            params={"email_id": str(uuid4())},
        )
    assert response.status_code == 404