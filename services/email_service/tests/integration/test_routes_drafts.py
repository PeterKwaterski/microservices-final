from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from schemas.emails import DraftResponse, SendDraftResponse
from tests.constants import SAMPLE_DRAFT_ID, SAMPLE_MESSAGE_ID


pytestmark = pytest.mark.integration


def test_create_draft_validates_body(client, caller_headers):
    response = client.post("/draft/create", headers=caller_headers, json={"to": "only-field"})
    assert response.status_code == 422


def test_create_draft_wireup_calls_service(client, caller_headers, sample_create_draft_body):
    """Fails until POST /draft/create calls services.draft_service.create_draft."""
    created = DraftResponse(draft_id=SAMPLE_DRAFT_ID, status="created")
    with patch("services.draft_service.create_draft", new=AsyncMock(return_value=created)):
        response = client.post("/draft/create", headers=caller_headers, json=sample_create_draft_body)
    assert response.status_code == 200
    assert DraftResponse.model_validate(response.json()).draft_id == SAMPLE_DRAFT_ID


def test_send_draft_requires_draft_id(client, caller_headers):
    response = client.post("/draft/send", headers=caller_headers)
    assert response.status_code == 422


def test_send_draft_wireup_calls_service(client, caller_headers):
    """Fails until POST /draft/send is wired to services.draft_service.send_draft."""
    sent = SendDraftResponse(message_id=SAMPLE_MESSAGE_ID, status="queued")
    with patch("services.draft_service.send_draft", new=AsyncMock(return_value=sent)):
        response = client.post(
            "/draft/send",
            headers=caller_headers,
            params={"draft_id": str(SAMPLE_DRAFT_ID)},
        )
    assert response.status_code == 200
    assert SendDraftResponse.model_validate(response.json()).message_id == SAMPLE_MESSAGE_ID


def test_send_draft_returns_404_for_unknown_draft(client, caller_headers):
    from fastapi import HTTPException

    with patch(
        "services.draft_service.send_draft",
        new=AsyncMock(side_effect=HTTPException(status_code=404, detail="Draft not found")),
    ):
        response = client.post(
            "/draft/send",
            headers=caller_headers,
            params={"draft_id": str(uuid4())},
        )
    assert response.status_code == 404