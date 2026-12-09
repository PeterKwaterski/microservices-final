from unittest.mock import patch

import pytest
from fastapi import HTTPException

import config
from worker.http.webhooks import verify_pubsub_push

pytestmark = pytest.mark.unit


def test_open_when_push_authentication_not_configured(monkeypatch):
    monkeypatch.setattr(config, 'GOOGLE_PUBSUB_PUSH_AUDIENCE', '')
    verify_pubsub_push(None)  # no error


def test_rejects_missing_or_invalid_tokens(monkeypatch):
    monkeypatch.setattr(config, 'GOOGLE_PUBSUB_PUSH_AUDIENCE', 'https://app/webhooks/google/pubsub')
    with pytest.raises(HTTPException):
        verify_pubsub_push(None)
    with patch('worker.http.webhooks.id_token.verify_oauth2_token', side_effect=ValueError('bad')):
        with pytest.raises(HTTPException):
            verify_pubsub_push('Bearer forged')


def test_checks_sender_service_account(monkeypatch):
    monkeypatch.setattr(config, 'GOOGLE_PUBSUB_PUSH_AUDIENCE', 'aud')
    monkeypatch.setattr(config, 'GOOGLE_PUBSUB_PUSH_SERVICE_ACCOUNT', 'push@proj.iam.gserviceaccount.com')
    good = {'email': 'push@proj.iam.gserviceaccount.com', 'email_verified': True}
    with patch('worker.http.webhooks.id_token.verify_oauth2_token', return_value=good):
        verify_pubsub_push('Bearer ok')
    with patch('worker.http.webhooks.id_token.verify_oauth2_token', return_value={**good, 'email': 'x@y'}):
        with pytest.raises(HTTPException):
            verify_pubsub_push('Bearer ok')
