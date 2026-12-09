import pytest

from oauth.provider_oauth import create_oauth_state, parse_oauth_state

pytestmark = pytest.mark.unit


def test_oauth_state_roundtrip(gateway_env, monkeypatch):
    monkeypatch.setenv('OAUTH_STATE_SECRET', 'test-secret')
    monkeypatch.setattr('oauth.provider_oauth.OAUTH_STATE_SECRET', 'test-secret')
    state = create_oauth_state('auth0|user-1', 'google')
    payload = parse_oauth_state(state)
    assert payload['user_id'] == 'auth0|user-1'
    assert payload['provider'] == 'google'


def test_oauth_state_parse_when_hmac_contains_dot_byte(gateway_env, monkeypatch):
    """Regression: HMAC digest bytes may equal 0x2e ('.')."""
    monkeypatch.setenv('OAUTH_STATE_SECRET', 'test-secret')
    monkeypatch.setattr('oauth.provider_oauth.OAUTH_STATE_SECRET', 'test-secret')
    state = (
        'eyJub25jZSI6InJrbUdYbVhOOTZmaHRIS0ZmNElrN2ciLCJwcm92aWRlciI6Imdvb2dsZSIs'
        'InVzZXJfaWQiOiJhdXRoMHx1c2VyLTEifS7cAe4mA7DLLlakESgR2szxk4VCepYNgXEuTpQ3RtDCDQ=='
    )
    payload = parse_oauth_state(state)
    assert payload['user_id'] == 'auth0|user-1'
    assert payload['provider'] == 'google'
    assert payload['nonce'] == 'rkmGXmXN96fhtHKFf4Ik7g'
