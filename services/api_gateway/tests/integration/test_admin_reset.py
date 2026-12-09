import httpx  # respx (via pytest-httpx2) builds responses with httpx types
import pytest

from config import ADMIN_STATISTICS_PERMISSION

pytestmark = pytest.mark.integration


@pytest.fixture
def admin_client(client):
    from middleware.authentication import get_current_user
    from schemas.emails import UserContext

    async def _admin():
        return UserContext(user_id='auth0|admin', email='a@b.com', access_token='t',
                           permissions=[ADMIN_STATISTICS_PERMISSION])

    client.app.dependency_overrides[get_current_user] = _admin
    yield client
    client.app.dependency_overrides.clear()


def test_reset_requires_admin_permission(client):
    assert client.delete('/admin/me/data').status_code == 403


def test_reset_calls_every_service_with_user_action_token(admin_client, monkeypatch, httpx2_mock):
    import routes.admin_reset as admin_reset

    monkeypatch.setattr(admin_reset, 'USER_ACTION_SECRET', 'gateway-only')
    monkeypatch.setattr(admin_reset, 'RESET_ORDER', [('email', 'http://email.test'), ('agent', 'http://agent.test')])
    email = httpx2_mock.delete('http://email.test/internal/user-data').mock(
        return_value=httpx.Response(200, json={'service': 'email-api', 'deleted': {'emails': 3}})
    )
    httpx2_mock.delete('http://agent.test/internal/user-data').mock(return_value=httpx.Response(500))

    body = admin_client.delete('/admin/me/data').json()

    assert body['services']['email'] == {'ok': True, 'rows': 3}
    assert body['services']['agent']['ok'] is False  # reported, but didn't stop the others
    assert body['ok'] is False
    request = email.calls.last.request
    assert request.headers['X-User-Id'] == 'auth0|admin'
    assert request.headers['X-User-Action-Token'] == 'gateway-only'
