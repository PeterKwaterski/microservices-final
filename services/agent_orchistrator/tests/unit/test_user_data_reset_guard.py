import hashlib

import pytest

import routes.user_data as user_data

pytestmark = pytest.mark.unit


def test_reset_accepts_only_the_gateway_token_by_hash(monkeypatch):
    # This service only knows the hash, so it can verify the gateway's token but never forge it.
    monkeypatch.setattr(user_data, '_TOKEN_PLAIN', '')
    monkeypatch.setattr(user_data, '_TOKEN_SHA256', hashlib.sha256(b'gateway-only').hexdigest())
    assert user_data._token_ok('gateway-only') is True
    for bad in (None, '', 'guess', hashlib.sha256(b'gateway-only').hexdigest()):
        assert user_data._token_ok(bad) is False


def test_reset_denied_when_not_configured(monkeypatch):
    monkeypatch.setattr(user_data, '_TOKEN_PLAIN', '')
    monkeypatch.setattr(user_data, '_TOKEN_SHA256', '')
    assert user_data._token_ok('anything') is False
