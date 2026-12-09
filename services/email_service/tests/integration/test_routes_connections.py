from unittest.mock import AsyncMock, patch

import pytest

from schemas.connections import ConnectionListResponse, ConnectionSummary, RegisterConnectionResponse

pytestmark = pytest.mark.integration


def test_list_connections_returns_items(client, caller_headers):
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
        'routes.connections.list_user_connections',
        new=AsyncMock(return_value=payload),
    ):
        response = client.get('/connections', headers=caller_headers)

    assert response.status_code == 200
    body = response.json()
    assert len(body['items']) == 1
    assert body['items'][0]['mailbox_email'] == 'user@example.com'


def test_register_connection_starts_backfill(client, caller_headers):
    summary = ConnectionSummary(
        mailbox_email='user@example.com',
        provider='google',
        status='active',
    )
    response_model = RegisterConnectionResponse(**summary.model_dump(), backfill_status='started')

    with patch(
        'routes.connections.register_connection',
        new=AsyncMock(return_value=response_model),
    ):
        response = client.post(
            '/connections',
            headers=caller_headers,
            json={
                'provider': 'google',
                'mailbox_email': 'user@example.com',
                'refresh_token': 'refresh',
                'access_token': 'access',
            },
        )

    assert response.status_code == 200
    assert response.json()['backfill_status'] == 'started'
