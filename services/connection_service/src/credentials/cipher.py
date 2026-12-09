import os
from typing import Protocol

from cryptography.fernet import Fernet, InvalidToken


class SecretsCipher(Protocol):
    def encrypt(self, plaintext: str) -> str: ...

    def decrypt(self, ciphertext: str) -> str: ...


class FernetSecretsCipher:
    def __init__(self, key: bytes) -> None:
        self._fernet = Fernet(key)

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode('utf-8')).decode('ascii')

    def decrypt(self, ciphertext: str) -> str:
        try:
            return self._fernet.decrypt(ciphertext.encode('ascii')).decode('utf-8')
        except InvalidToken as e:
            raise ValueError('Failed to decrypt secret') from e


_cipher_instance: SecretsCipher | None = None


def get_secrets_cipher() -> SecretsCipher:
    global _cipher_instance
    if _cipher_instance is None:
        raw = os.getenv('TOKEN_ENCRYPTION_KEY')
        if not raw:
            raise RuntimeError('TOKEN_ENCRYPTION_KEY is not configured')
        _cipher_instance = FernetSecretsCipher(raw.encode('ascii'))
    return _cipher_instance
