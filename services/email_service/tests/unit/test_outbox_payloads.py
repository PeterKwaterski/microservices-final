from datetime import UTC, datetime
from uuid import uuid4

import pytest

from services.outbox_payloads import message_ingested_payload


pytestmark = pytest.mark.unit


def test_message_ingested_payload_includes_read_flag():
    email_id = uuid4()
    occurred_at = datetime(2025, 6, 1, tzinfo=UTC)
    payload = message_ingested_payload(
        user_id='auth0|1',
        mailbox_email='user@example.com',
        provider='google',
        email_id=email_id,
        provider_message_id='msg-1',
        occurred_at=occurred_at,
        source='backfill',
        read=False,
    )
    assert payload['read'] is False
    assert payload['source'] == 'backfill'
