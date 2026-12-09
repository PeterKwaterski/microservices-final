import pytest
import httpx  # respx (via pytest-httpx2) builds responses with httpx types

from config import ADMIN_STATISTICS_PERMISSION

pytestmark = pytest.mark.integration


@pytest.fixture
def admin_client(client):
    from middleware.authentication import get_current_user
    from schemas.emails import UserContext

    admin = UserContext(
        user_id='auth0|admin',
        email='admin@example.com',
        access_token='admin-token',
        permissions=[ADMIN_STATISTICS_PERMISSION],
    )

    async def _admin():
        return admin

    app = client.app
    app.dependency_overrides[get_current_user] = _admin
    yield client
    app.dependency_overrides.clear()


def test_admin_statistics_response_shape(admin_client, monkeypatch, httpx2_mock):
    import config

    import routes.admin_statistics as admin_statistics

    monkeypatch.setattr(config, 'PROMETHEUS_URL', 'http://prometheus.test')
    monkeypatch.setattr(admin_statistics, 'PROMETHEUS_URL', 'http://prometheus.test')

    count_payload = {
        'status': 'success',
        'data': {
            'result': [
                {
                    'metric': {'handler': '/emails/', 'method': 'GET'},
                    'value': [1, '42'],
                }
            ]
        },
    }
    empty = {'status': 'success', 'data': {'result': []}}

    def query_response(request: httpx.Request) -> httpx.Response:
        query = request.url.params.get('query', '')
        if query.startswith(
            'sum by (handler, method) (increase(api_gateway_http_requests_total'
        ):
            return httpx.Response(200, json=count_payload)
        return httpx.Response(200, json=empty)

    httpx2_mock.get('http://prometheus.test/api/v1/query').mock(side_effect=query_response)
    httpx2_mock.get('http://prometheus.test/api/v1/query_range').mock(
        return_value=httpx.Response(200, json=empty)
    )

    response = admin_client.get('/admin/statistics?window=24h&service=api-gateway')
    assert response.status_code == 200
    body = response.json()
    assert body['window'] == '24h'
    assert body['services'][0]['service_id'] == 'api-gateway'
    endpoint = body['services'][0]['endpoints'][0]
    assert endpoint['route'] == '/emails/'
    assert endpoint['request_count'] == 42


def test_admin_statistics_forbidden_without_permission(client):
    response = client.get('/admin/statistics?window=1h&service=api-gateway')
    assert response.status_code == 403


def test_admin_statistics_requires_authentication(client_no_auth):
    response = client_no_auth.get('/admin/statistics')
    assert response.status_code == 401
