from datetime import UTC, datetime
from uuid import UUID

from schemas.emails import ClassifyAndExtractResult, EmailDetail, EmailSummary
from services.classify_heuristics import apply_reply_request_heuristics


def _email(subject: str, body: str) -> EmailDetail:
    return EmailDetail(
        summary=EmailSummary(
            email_id=UUID('11111111-1111-4111-8111-111111111111'),
            thread_id=UUID('22222222-2222-4222-8222-222222222222'),
            subject=subject,
            from_address='test@example.com',
            to='user@example.com',
            snippet=body[:80],
            received_at=datetime(2025, 1, 1, tzinfo=UTC),
            read=False,
        ),
        cc='',
        bcc='',
        body_text=body,
        body_html='',
        attachments=[],
    )


def test_reply_cue_upgrades_needs_attention_to_draft_ready():
    email = _email('Hello', 'Please reply with a short note. This is only for testing.')
    result = ClassifyAndExtractResult(category='needs_attention', proposed_facts=[])
    updated = apply_reply_request_heuristics(email, result)
    assert updated.category == 'draft_ready'
    assert updated.proposed_facts == []


def test_no_cue_leaves_category_unchanged():
    email = _email('Contract review', 'Legal needs your signature on the attached MSA.')
    result = ClassifyAndExtractResult(category='needs_attention', proposed_facts=[])
    assert apply_reply_request_heuristics(email, result).category == 'needs_attention'
