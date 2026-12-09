from unittest.mock import AsyncMock, patch

import pytest

from schemas.emails import EmailListResponse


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
        ("get", "/emails", {}),
        ("get", "/email", {}),
        ("get", "/thread", {}),
        ("post", "/draft/create", {"json": {}}),
    ],
)
def test_protected_routes_require_x_user_id(client, headers, method, path, kwargs):
    response = getattr(client, method)(path, headers=headers, **kwargs)
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing caller identity"


def test_list_emails_accepts_gateway_headers(client, caller_headers):
    empty = EmailListResponse(items=[], total=0, page=1, page_size=20)
    with patch("routes.emails.retrieve_emails", new=AsyncMock(return_value=empty)):
        response = client.get("/emails", headers=caller_headers, params={"page": 1, "page_size": 20})

    assert response.status_code == 200
    assert response.json() == empty.model_dump(mode="json")
