from datetime import datetime
from uuid import UUID

import pytest
from pydantic import ValidationError

from schemas.emails import (
    DraftSendOverrides,
    EmailDetail,
    EmailListResponse,
    GeneratedDraftContent,
    GenerateDraftRequest,
    ThreadResponse,
)
from tests.constants import SAMPLE_EMAIL_ID, SAMPLE_MESSAGE_ID, SAMPLE_THREAD_ID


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


def test_generate_draft_request_requires_thread_id():
    with pytest.raises(ValidationError):
        GenerateDraftRequest.model_validate({})


def test_generate_draft_request_parses_thread_id():
    body = GenerateDraftRequest(thread_id=SAMPLE_THREAD_ID)
    assert isinstance(body.thread_id, UUID)


def test_generated_draft_content_reply_id_is_uuid():
    content = GeneratedDraftContent(
        to="a@b.com",
        subject="Hi",
        body_text="text",
        reply_id=SAMPLE_EMAIL_ID,
    )
    assert isinstance(content.reply_id, UUID)


def test_draft_send_overrides_all_optional():
    overrides = DraftSendOverrides()
    assert overrides.model_dump(exclude_none=True) == {}