import pytest

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": ""}])
@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/teams/chats"),
        ("get", "/teams/messages"),
    ],
)
def test_protected_routes_require_caller(client, headers, method, path):
    response = getattr(client, method)(path, headers=headers)
    assert response.status_code == 401
