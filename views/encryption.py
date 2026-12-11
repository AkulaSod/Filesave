import secrets
import os
import tempfile
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

CHUNK_SIZE = 65536


def _derive_file_keys(master_key: bytes, file_salt: bytes) -> tuple[bytes, bytes]:
    """Выводит уникальные ключи шифрования и подписи для конкретного файла."""
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=64,
        salt=file_salt,
        info=b"flet-vault-file-encryption-v1",
    )
    key_material = hkdf.derive(master_key)
    return key_material[:32], key_material[32:]


def encrypt_file(input_file_path: str, output_file_path: str, master_key: bytes) -> None:
    """Потоково шифрует файл с использованием мастер-ключа из памяти."""
    if not master_key or len(master_key) != 64:
        raise ValueError("Некорректный мастер-ключ.")

    file_salt = os.urandom(16)
    iv = os.urandom(16)
    enc_key, mac_key = _derive_file_keys(master_key, file_salt)

    cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
    encryptor = cipher.encryptor()

    signer = hmac.HMAC(mac_key, hashes.SHA256())
    signer.update(file_salt + iv)

    out_dir = os.path.dirname(os.path.abspath(output_file_path))
    fd, temp_path = tempfile.mkstemp(dir=out_dir, suffix=".tmp")

    try:
        with os.fdopen(fd, "wb") as fout, open(input_file_path, "rb") as fin:
            fout.write(file_salt)
            fout.write(iv)

            while chunk := fin.read(CHUNK_SIZE):
                encrypted_chunk = encryptor.update(chunk)
                signer.update(encrypted_chunk)
                fout.write(encrypted_chunk)

            final_chunk = encryptor.finalize()
            if final_chunk:
                signer.update(final_chunk)
                fout.write(final_chunk)

            fout.write(signer.finalize())

        os.replace(temp_path, output_file_path)
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def decrypt_file(input_file_path: str, output_file_path: str, master_key: bytes) -> None:
    """Проверяет подпись и потоково расшифровывает файл с помощью мастер-ключа."""
    if not master_key or len(master_key) != 64:
        raise ValueError("Некорректный мастер-ключ.")

    file_size = os.path.getsize(input_file_path)
    if file_size < 64:
        raise ValueError("Файл слишком мал или поврежден.")

    with open(input_file_path, "rb") as fin:
        file_salt = fin.read(16)
        iv = fin.read(16)

        fin.seek(file_size - 32)
        expected_mac = fin.read(32)

        enc_key, mac_key = _derive_file_keys(master_key, file_salt)

        verifier = hmac.HMAC(mac_key, hashes.SHA256())
        verifier.update(file_salt + iv)

        ciphertext_len = file_size - 64
        fin.seek(32)

        remaining = ciphertext_len
        while remaining > 0:
            chunk = fin.read(min(CHUNK_SIZE, remaining))
            verifier.update(chunk)
            remaining -= len(chunk)

        try:
            verifier.verify(expected_mac)
        except InvalidSignature as exc:
            raise PermissionError("Ошибка расшифровки: файл поврежден или неверный ключ!") from exc

        cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
        decryptor = cipher.decryptor()

        out_dir = os.path.dirname(os.path.abspath(output_file_path))
        fd, temp_path = tempfile.mkstemp(dir=out_dir, suffix=".tmp")

        try:
            fin.seek(32)
            remaining = ciphertext_len
            with os.fdopen(fd, "wb") as fout:
                while remaining > 0:
                    chunk = fin.read(min(CHUNK_SIZE, remaining))
                    fout.write(decryptor.update(chunk))
                    remaining -= len(chunk)
                fout.write(decryptor.finalize())

            os.replace(temp_path, output_file_path)
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise

def secure_delete(file_path: str, passes: int = 1) -> None:
    """Безопасно затирает файл случайными байтами и удаляет его с диска (шредер)."""
    if not file_path or not os.path.isfile(file_path):
        return

    try:
        file_size = os.path.getsize(file_path)
        if file_size > 0:
            with open(file_path, "r+b") as f:
                for _ in range(passes):
                    f.seek(0)
                    remaining = file_size
                    while remaining > 0:
                        chunk_len = min(CHUNK_SIZE, remaining)
                        f.write(secrets.token_bytes(chunk_len))
                        remaining -= chunk_len
                    f.flush()
                    os.fsync(f.fileno())
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)

