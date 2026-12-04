import pytest

from oauth.provider_oauth import create_oauth_state, parse_oauth_state

pytestmark = pytest.mark.unit


def test_oauth_state_roundtrip(gateway_env, monkeypatch):
    monkeypatch.setenv('OAUTH_STATE_SECRET', 'test-secret')
    state = create_oauth_state('auth0|user-1', 'google')
    payload = parse_oauth_state(state)
    assert payload['user_id'] == 'auth0|user-1'
    assert payload['provider'] == 'google'