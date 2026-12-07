from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import Text, TypeDecorator

_fernet: Fernet | None = None


def init_crypto(secret_key: str) -> None:
    global _fernet
    _fernet = Fernet(secret_key) if secret_key else None


def _get_fernet() -> Fernet:
    if _fernet is None:
        raise RuntimeError("init_crypto() was not called")
    return _fernet


class EncryptedString(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        return _get_fernet().encrypt(value.encode()).decode()

    def process_result_value(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        try:
            return _get_fernet().decrypt(value.encode()).decode()
        except InvalidToken:
            return None
