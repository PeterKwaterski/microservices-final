import pytest

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-User-Id": ""},
        {"X-User-Id": "   "},
    ],
)
@pytest.mark.parametrize(
    "method,path,kwargs",
    [
        ("get", "/connections", {}),
        ("post", "/connections", {"json": {"provider": "google", "refresh_token": "x"}}),
        ("delete", "/connections/user@example.com", {}),
        ("get", "/connections/github/repos", {}),
    ],
)
def test_protected_routes_require_caller(client, headers, method, path, kwargs):
    response = getattr(client, method)(path, headers=headers, **kwargs)
    assert response.status_code == 401


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-Internal-Secret": "wrong"},
    ],
)
def test_internal_routes_require_service_auth(client, headers):
    response = client.get(
        "/internal/connections/token",
        params={"user_id": "u1", "account_key": "a@b.com"},
        headers=headers,
    )
    assert response.status_code == 401
