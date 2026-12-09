from datetime import datetime
from uuid import UUID

import pytest
from pydantic import ValidationError

from tests.conftest import SAMPLE_DRAFT_ID, SAMPLE_EMAIL_ID, SAMPLE_MESSAGE_ID, SAMPLE_THREAD_ID
from schemas.emails import (
    DraftResponse,
    DraftSendOverrides,
    EmailDetail,
    EmailListResponse,
    EmailSummary,
    GenerateDraftRequest,
    SendDraftResponse,
    ThreadResponse,
    UserContext,
)


pytestmark = pytest.mark.unit


def test_email_summary_parses_datetime(sample_summary):
    model = EmailSummary.model_validate(sample_summary)
    assert model.email_id == UUID(SAMPLE_EMAIL_ID)
    assert isinstance(model.received_at, datetime)


def test_email_detail_nested_summary(sample_email_detail):
    model = EmailDetail.model_validate(sample_email_detail)
    assert model.summary.subject == "Hello"
    assert model.attachments == []


def test_email_list_response(sample_email_list):
    model = EmailListResponse.model_validate(sample_email_list)
    assert model.total == 1
    assert len(model.items) == 1


def test_thread_response(sample_thread):
    model = ThreadResponse.model_validate(sample_thread)
    assert model.thread_id == UUID(SAMPLE_THREAD_ID)
    assert len(model.messages) == 1


def test_generate_draft_request_requires_thread_id():
    with pytest.raises(ValidationError):
        GenerateDraftRequest.model_validate({})


def test_draft_send_overrides_partial():
    overrides = DraftSendOverrides(subject="Patched")
    assert overrides.subject == "Patched"
    assert overrides.to is None


def test_draft_response_status_literals():
    DraftResponse.model_validate({"draft_id": SAMPLE_DRAFT_ID, "status": "created"})
    with pytest.raises(ValidationError):
        DraftResponse.model_validate({"draft_id": SAMPLE_DRAFT_ID, "status": "invalid"})


def test_send_draft_response_status_literals():
    SendDraftResponse.model_validate({"draft_id": SAMPLE_DRAFT_ID, "status": "queued"})
    SendDraftResponse.model_validate(
        {"draft_id": SAMPLE_DRAFT_ID, "message_id": SAMPLE_MESSAGE_ID, "status": "sent"}
    )
    with pytest.raises(ValidationError):
        SendDraftResponse.model_validate({"draft_id": SAMPLE_DRAFT_ID, "status": "pending"})


def test_user_context(sample_user):
    assert sample_user.user_id == "auth0|user-1"
    assert sample_user.scopes is not None


def test_user_context_scopes_optional():
    user = UserContext(
        user_id="u",
        email="e@e.com",
        access_token="t",
        scopes=None,
    )
    assert user.scopes is None
