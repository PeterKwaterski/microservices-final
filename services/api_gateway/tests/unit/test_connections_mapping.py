import pytest

from clients.connections_client import _map_list

pytestmark = pytest.mark.unit


def test_github_connection_without_email_maps_to_login():
    # GitHub accounts have no mailbox; the connection service returns mailbox_email=None
    # and the login as account_key. This used to fail validation and break /accounts.
    result = _map_list(
        {
            'items': [
                {'account_key': 'PeterKwaterski', 'mailbox_email': None, 'provider': 'github',
                 'status': 'active', 'capabilities': ['github_api'], 'provider_account_id': 'PeterKwaterski'},
                {'account_key': 'a@b.com', 'mailbox_email': 'a@b.com', 'provider': 'google',
                 'status': 'active', 'capabilities': ['mail']},
            ]
        }
    )
    assert [i.mailbox_email for i in result.items] == ['PeterKwaterski', 'a@b.com']
