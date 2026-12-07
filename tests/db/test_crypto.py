from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from sylvie.db.crypto import EncryptedString, init_crypto


def test_encrypted_string_round_trip() -> None:
    init_crypto(Fernet.generate_key().decode())
    column = EncryptedString()

    encrypted = column.process_bind_param("secret", None)
    assert encrypted is not None
    assert encrypted != "secret"
    assert column.process_result_value(encrypted, None) == "secret"


def test_encrypted_string_none() -> None:
    init_crypto(Fernet.generate_key().decode())
    column = EncryptedString()

    assert column.process_bind_param(None, None) is None
    assert column.process_result_value(None, None) is None


def test_encrypted_string_invalid_token_returns_none() -> None:
    init_crypto(Fernet.generate_key().decode())
    column = EncryptedString()

    assert column.process_result_value("not-a-token", None) is None


def test_encrypted_string_requires_initialization() -> None:
    init_crypto("")
    column = EncryptedString()

    with pytest.raises(RuntimeError, match="init_crypto"):
        column.process_bind_param("secret", None)

    with pytest.raises(RuntimeError, match="init_crypto"):
        column.process_result_value("x", None)
