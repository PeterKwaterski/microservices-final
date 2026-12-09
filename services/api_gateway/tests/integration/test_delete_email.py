import httpx  # respx (via pytest-httpx2) builds responses with httpx types
import pytest

pytestmark = pytest.mark.integration


def test_delete_forwards_user_action_token(client, monkeypatch, httpx2_mock):
    import clients.email_clinet as email_client

    monkeypatch.setattr(email_client, 'USER_ACTION_SECRET', 'gateway-only')
    route = httpx2_mock.delete('http://email-service.test/emails/abc').mock(
        return_value=httpx.Response(200, json={'email_id': '00000000-0000-0000-0000-0000000000ab', 'status': 'deleted'})
    )

    response = client.delete('/emails/abc')

    assert response.status_code == 200
    assert response.json()['status'] == 'deleted'
    # email-api only deletes when this token is present, and only the gateway holds it.
    assert route.calls.last.request.headers['X-User-Action-Token'] == 'gateway-only'


def test_empty_junk_requires_sign_in(client_no_auth):
    assert client_no_auth.delete('/emails/junk').status_code == 401
