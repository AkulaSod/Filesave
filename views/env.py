import json
import os
from pathlib import Path
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

META_FILE = Path("vault_security.json")


class VaultSecurityError(Exception):
    """Ошибка безопасности хранилища."""


def _derive_kek(password: str, salt: bytes) -> bytes:
    """Выводит 256-битный ключ шифрования ключей (KEK) из пароля."""
    kdf = Scrypt(
        salt=salt,
        length=32,
        n=2**17,
        r=8,
        p=1,
    )
    return kdf.derive(password.encode("utf-8"))


def _save_meta(salt: bytes, nonce: bytes, wrapped_key: bytes) -> None:
    meta_data = {
        "salt": salt.hex(),
        "nonce": nonce.hex(),
        "wrapped_master_key": wrapped_key.hex(),
    }
    tmp_file = META_FILE.with_suffix(".tmp")
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, indent=2)
    os.replace(tmp_file, META_FILE)


def is_vault_initialized() -> bool:
    """Проверяет, был ли уже создан мастер-пароль."""
    return META_FILE.is_file()


def setup_master_password(password: str) -> bytes:
    """Создает случайный мастер-ключ и защищает его мастер-паролем."""
    if len(password.strip()) < 10:
        raise ValueError("Для максимальной безопасности пароль должен быть не короче 10 символов.")

    if is_vault_initialized():
        raise VaultSecurityError("Хранилище уже инициализировано.")

    master_key = os.urandom(64)
    salt = os.urandom(16)
    nonce = os.urandom(12)

    kek = _derive_kek(password, salt)
    wrapped_key = AESGCM(kek).encrypt(nonce, master_key, None)

    _save_meta(salt, nonce, wrapped_key)
    return master_key


def verify_and_unlock(password: str) -> bytes:
    """Расшифровывает и возвращает мастер-ключ, если пароль верен."""
    if not is_vault_initialized():
        raise VaultSecurityError("Хранилище не инициализировано.")

    try:
        with open(META_FILE, "r", encoding="utf-8") as f:
            meta_data = json.load(f)

        salt = bytes.fromhex(meta_data["salt"])
        nonce = bytes.fromhex(meta_data["nonce"])
        wrapped_key = bytes.fromhex(meta_data["wrapped_master_key"])
    except (OSError, KeyError, ValueError) as exc:
        raise VaultSecurityError("Файл конфигурации безопасности поврежден.") from exc

    kek = _derive_kek(password, salt)
    try:
        return AESGCM(kek).decrypt(nonce, wrapped_key, None)
    except InvalidTag as exc:
        raise PermissionError("Неверный мастер-пароль.") from exc


def change_master_password(old_password: str, new_password: str) -> bytes:
    """Перешифровывает существующий мастер-ключ новым паролем. Старые файлы сохраняют доступность."""
    if len(new_password.strip()) < 10:
        raise ValueError("Новый пароль должен быть не короче 10 символов.")

    master_key = verify_and_unlock(old_password)

    new_salt = os.urandom(16)
    new_nonce = os.urandom(12)
    new_kek = _derive_kek(new_password, new_salt)
    new_wrapped_key = AESGCM(new_kek).encrypt(new_nonce, master_key, None)

    _save_meta(new_salt, new_nonce, new_wrapped_key)
    return master_key
