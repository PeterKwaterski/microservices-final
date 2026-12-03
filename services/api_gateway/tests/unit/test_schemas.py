from datetime import datetime

import pytest
from pydantic import ValidationError

from schemas.emails import (
    CreateDraftRequest,
    DraftResponse,
    EmailDetail,
    EmailListResponse,
    EmailSummary,
    SendDraftResponse,
    ThreadResponse,
    UserContext,
)


pytestmark = pytest.mark.unit


def test_email_summary_parses_datetime(sample_summary):
    model = EmailSummary.model_validate(sample_summary)
    assert model.id == "email-1"
    assert isinstance(model.recived_at, datetime)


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
    assert model.thread_id == "thread-1"
    assert len(model.messages) == 1


def test_create_draft_request_requires_fields():
    with pytest.raises(ValidationError):
        CreateDraftRequest.model_validate({"to": "a@b.com"})


def test_create_draft_request_optional_fields_none():
    body = CreateDraftRequest(
        to="a@b.com",
        cc=None,
        bcc=None,
        subject="Sub",
        body_text="text",
        body_html=None,
        reply_id="email-1",
    )
    assert body.body_html is None


def test_draft_response_status_literals():
    DraftResponse.model_validate({"draft_id": "d1", "status": "created"})
    with pytest.raises(ValidationError):
        DraftResponse.model_validate({"draft_id": "d1", "status": "invalid"})


def test_send_draft_response_status_literals():
    SendDraftResponse.model_validate({"message_id": "m1", "status": "sent"})
    with pytest.raises(ValidationError):
        SendDraftResponse.model_validate({"message_id": "m1", "status": "pending"})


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