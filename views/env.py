# SECRET_KEY=123456789
# VAULT_PASSWORD=1234

import keyring

SERVICE_NAME = "flet_vault_app"
KEYS = ("SECRET_KEY", "VAULT_PASSWORD")
DEFAULT_VALUE = "1111"


def init_keys() -> None:
    for key in KEYS:
        if keyring.get_password(SERVICE_NAME, key) is None:
            keyring.set_password(SERVICE_NAME, key, DEFAULT_VALUE)


def get_secret_key() -> str:
    init_keys()
    return keyring.get_password(SERVICE_NAME, "SECRET_KEY") or DEFAULT_VALUE


def get_vault_password() -> str:
    init_keys()
    return keyring.get_password(SERVICE_NAME, "VAULT_PASSWORD") or DEFAULT_VALUE


def set_secret_key(value: str) -> None:
    init_keys()
    keyring.set_password(SERVICE_NAME, "SECRET_KEY", value)


def set_vault_password(value: str) -> None:
    init_keys()
    keyring.set_password(SERVICE_NAME, "VAULT_PASSWORD", value)