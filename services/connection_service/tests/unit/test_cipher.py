import pytest
from cryptography.fernet import Fernet

from credentials.cipher import FernetSecretsCipher, get_secrets_cipher

pytestmark = pytest.mark.unit


def test_fernet_roundtrip():
    cipher = FernetSecretsCipher(Fernet.generate_key())
    ciphertext = cipher.encrypt("refresh-token-value")
    assert cipher.decrypt(ciphertext) == "refresh-token-value"


def test_decrypt_invalid_token_raises():
    cipher = FernetSecretsCipher(Fernet.generate_key())
    with pytest.raises(ValueError, match="Failed to decrypt"):
        cipher.decrypt("not-valid-ciphertext")


def test_get_secrets_cipher_uses_env(monkeypatch):
    key = Fernet.generate_key()
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", key.decode("ascii"))
    import credentials.cipher as cipher_mod

    cipher_mod._cipher_instance = None
    cipher = get_secrets_cipher()
    assert cipher.decrypt(cipher.encrypt("x")) == "x"
    cipher_mod._cipher_instance = None
