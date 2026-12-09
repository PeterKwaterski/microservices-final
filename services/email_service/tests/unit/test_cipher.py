import pytest
from cryptography.fernet import Fernet

from credentials.cipher import FernetSecretsCipher, reset_secrets_cipher_for_tests

pytestmark = pytest.mark.unit


def test_fernet_roundtrip():
    cipher = FernetSecretsCipher(Fernet.generate_key())
    ciphertext = cipher.encrypt('refresh-token-value')
    assert cipher.decrypt(ciphertext) == 'refresh-token-value'


def test_get_secrets_cipher_uses_env(monkeypatch):
    key = Fernet.generate_key()
    monkeypatch.setenv('TOKEN_ENCRYPTION_KEY', key.decode('ascii'))
    reset_secrets_cipher_for_tests(None)
    from credentials.cipher import get_secrets_cipher

    cipher = get_secrets_cipher()
    assert cipher.decrypt(cipher.encrypt('x')) == 'x'
    reset_secrets_cipher_for_tests(None)
