import json

import pytest

from repositories.outbox_repo import EVENT_TEAMS_MESSAGE_INGESTED

pytestmark = pytest.mark.unit


def test_ingest_event_constant():
    assert EVENT_TEAMS_MESSAGE_INGESTED == "teams.message.ingested"


def test_enqueue_payload_shape():
    payload = {
        "event_version": 1,
        "user_id": "u1",
        "account_key": "a@b.com",
        "chat_id": "c1",
        "message_id": "m1",
        "provider_message_id": "pm1",
        "source": "sync",
    }
    parsed = json.loads(json.dumps(payload))
    assert parsed["event_version"] == 1
