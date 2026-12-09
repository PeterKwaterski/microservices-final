from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from cryptography.fernet import Fernet

from credentials.cipher import FernetSecretsCipher
from db.models import ProviderConnection
from repositories.connections_repo import decrypt_tokens

pytestmark = pytest.mark.unit


def test_decrypt_tokens_round_trip():
    cipher = FernetSecretsCipher(Fernet.generate_key())
    row = ProviderConnection(
        user_id="u1",
        provider="google",
        account_key="user@example.com",
        encrypted_refresh_token=cipher.encrypt("refresh"),
        encrypted_access_token=cipher.encrypt("access"),
        access_token_expires_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
    )
    tokens = decrypt_tokens(row, cipher=cipher)
    assert tokens.refresh_token == "refresh"
    assert tokens.access_token == "access"
    assert tokens.access_token_expires_at is not None


def test_decrypt_tokens_without_access_token():
    cipher = FernetSecretsCipher(Fernet.generate_key())
    row = MagicMock(spec=ProviderConnection)
    row.encrypted_refresh_token = cipher.encrypt("refresh")
    row.encrypted_access_token = None
    row.access_token_expires_at = None
    tokens = decrypt_tokens(row, cipher=cipher)
    assert tokens.refresh_token == "refresh"
    assert tokens.access_token is None


def test_capabilities_by_provider_mapping():
    from repositories.connections_repo import CAPABILITIES_BY_PROVIDER

    assert CAPABILITIES_BY_PROVIDER["microsoft"] == ["mail", "teams_chat"]
    assert CAPABILITIES_BY_PROVIDER["github"] == ["github_api"]
