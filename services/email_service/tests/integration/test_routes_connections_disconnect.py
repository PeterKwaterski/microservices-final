from unittest.mock import AsyncMock, patch

import pytest

from schemas.connections import RevokeConnectionResponse

pytestmark = pytest.mark.integration


def test_delete_connection_wireup(client, caller_headers):
    response_model = RevokeConnectionResponse(
        mailbox_email='user@example.com',
        status='revoked',
    )
    with patch(
        'routes.connections.disconnect_mailbox',
        new=AsyncMock(return_value=response_model),
    ):
        response = client.delete(
            '/connections/user@example.com',
            headers=caller_headers,
        )
    assert response.status_code == 200
    assert response.json()['status'] == 'revoked'
