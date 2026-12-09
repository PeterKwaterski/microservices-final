from unittest.mock import AsyncMock, patch

import pytest

from schemas.accounts import ConnectionListResponse, ConnectionSummary

pytestmark = pytest.mark.integration


def test_list_accounts_proxies_email_service(client):
    payload = ConnectionListResponse(
        items=[
            ConnectionSummary(
                mailbox_email='user@example.com',
                provider='google',
                status='active',
            )
        ]
    )
    with patch(
        'routes.accounts.retrieve_connections',
        new=AsyncMock(return_value=payload),
    ):
        response = client.get('/accounts')

    assert response.status_code == 200
    body = response.json()
    assert body['items'][0]['mailbox_email'] == 'user@example.com'
