from datetime import datetime
from uuid import UUID

import pytest
from pydantic import ValidationError

from schemas.emails import (
    CreateDraftRequest,
    EmailDetail,
    EmailListResponse,
    ThreadResponse,
)
from tests.constants import SAMPLE_DRAFT_ID, SAMPLE_EMAIL_ID, SAMPLE_MESSAGE_ID, SAMPLE_THREAD_ID


pytestmark = pytest.mark.unit


def test_email_list_response_round_trip(sample_summary_dict):
    payload = {
        "items": [sample_summary_dict],
        "total": 1,
        "page": 1,
        "page_size": 20,
    }
    model = EmailListResponse.model_validate(payload)
    assert model.items[0].email_id == SAMPLE_EMAIL_ID


def test_email_detail_requires_summary(sample_email_detail_dict):
    model = EmailDetail.model_validate(sample_email_detail_dict)
    assert model.summary.email_id == SAMPLE_EMAIL_ID
    assert model.attachments == []


def test_thread_response_parses_messages(sample_thread_dict):
    model = ThreadResponse.model_validate(sample_thread_dict)
    assert model.thread_id == SAMPLE_THREAD_ID
    assert len(model.messages) == 1


def test_create_draft_request_requires_fields():
    with pytest.raises(ValidationError):
        CreateDraftRequest.model_validate({"to": "a@b.com"})


def test_create_draft_reply_id_is_uuid():
    body = CreateDraftRequest(
        to="a@b.com",
        cc=None,
        bcc=None,
        subject="Hi",
        body_text="text",
        body_html=None,
        reply_id=SAMPLE_EMAIL_ID,
    )
    assert isinstance(body.reply_id, UUID)