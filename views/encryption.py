# import os
# import sys
# from cryptography.exceptions import InvalidSignature
# from cryptography.hazmat.primitives import hashes, hmac
# from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
# from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
# from dotenv import load_dotenv

# load_dotenv()

# CHUNK_SIZE = 65536  # 64 КБ

# def derive_keys(salt: bytes) -> tuple[bytes, bytes]:
#     """Генерирует два криптостойких 256-битных ключа из переменной SECRET_KEY."""
#     secret_key = os.getenv("SECRET_KEY")
#     if not secret_key:
#         raise EnvironmentError("❌ Переменная окружения SECRET_KEY не задана!")

#     kdf = Scrypt(
#         salt=salt,
#         length=64,  # 32 байта на шифрование + 32 байта на подпись
#         n=2**16,
#         r=8,
#         p=1,
#     )
#     key_material = kdf.derive(secret_key.encode("utf-8"))
#     return key_material[:32], key_material[32:]


# def encrypt_file(
#     input_file_path: str, output_file_path: str = None
# ) -> bytes:
#     """Шифрует файл через AES-256-CTR, подписывает HMAC и возвращает байты (а при необходимости сохраняет в файл)."""
#     print(f"\n[+] Обнаружен обычный файл. Запуск шифрования...")
#     salt = os.urandom(16)
#     iv = os.urandom(16)
#     enc_key, mac_key = derive_keys(salt)

#     cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
#     encryptor = cipher.encryptor()

#     signer = hmac.HMAC(mac_key, hashes.SHA256())
#     signer.update(salt + iv)

#     result_buffer = bytearray()
#     result_buffer.extend(salt)
#     result_buffer.extend(iv)

#     with open(input_file_path, "rb") as fin:
#         while chunk := fin.read(CHUNK_SIZE):
#             encrypted_chunk = encryptor.update(chunk)
#             signer.update(encrypted_chunk)
#             result_buffer.extend(encrypted_chunk)

#         final_chunk = encryptor.finalize()
#         if final_chunk:
#             signer.update(final_chunk)
#             result_buffer.extend(final_chunk)

#         result_buffer.extend(signer.finalize())

#     encrypted_bytes = bytes(result_buffer)

#     # Если путь сохранения передан (например, при запуске скрипта напрямую), записываем на диск
#     if output_file_path:
#         with open(output_file_path, "wb") as fout:
#             fout.write(encrypted_bytes)
#         print(f"🔒 Успешно зашифровано! Создан файл: {output_file_path}")

#     return encrypted_bytes


# def decrypt_file(
#     input_file_path: str, output_file_path: str = None
# ) -> bytes:
#     """Проверяет подпись, расшифровывает файл и возвращает байты."""
#     print(f"\n[+] Обнаружен зашифрованный файл (.enc). Запуск расшифровки...")
#     file_size = os.path.getsize(input_file_path)

#     # Минимум 64 байта: 16 (salt) + 16 (iv) + 32 (HMAC-SHA256)
#     if file_size < 64:
#         raise ValueError("❌ Ошибка: Файл слишком мал или поврежден.")

#     with open(input_file_path, "rb") as fin:
#         salt = fin.read(16)
#         iv = fin.read(16)

#         fin.seek(file_size - 32)
#         expected_mac = fin.read(32)

#         enc_key, mac_key = derive_keys(salt)

#         # Проверяем целостность файла и правильность SECRET_KEY до расшифровки
#         verifier = hmac.HMAC(mac_key, hashes.SHA256())
#         verifier.update(salt + iv)

#         ciphertext_len = file_size - 64
#         fin.seek(32)

#         remaining = ciphertext_len
#         while remaining > 0:
#             chunk = fin.read(min(CHUNK_SIZE, remaining))
#             verifier.update(chunk)
#             remaining -= len(chunk)

#         try:
#             verifier.verify(expected_mac)
#         except InvalidSignature:
#             raise PermissionError(
#                 "❌ Ошибка: Неверный SECRET_KEY или файл был поврежден!"
#             )

#         # Расшифровываем данные
#         cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
#         decryptor = cipher.decryptor()

#         fin.seek(32)
#         remaining = ciphertext_len
#         result_buffer = bytearray()

#         while remaining > 0:
#             chunk = fin.read(min(CHUNK_SIZE, remaining))
#             result_buffer.extend(decryptor.update(chunk))
#             remaining -= len(chunk)
#         result_buffer.extend(decryptor.finalize())

#     decrypted_bytes = bytes(result_buffer)

#     if output_file_path:
#         with open(output_file_path, "wb") as fout:
#             fout.write(decrypted_bytes)
#         print(f"🔓 Успешно расшифровано! Восстановлен файл: {output_file_path}")

#     return decrypted_bytes


# # --- АВТОНОМНЫЙ ЗАПУСК ---
# if __name__ == "__main__":
#     print("=== Умная программа шифрования файлов ===")

#     input_path = r"c:\Users\Слава\OneDrive\Рабочий стол\Текстовый документ (2) зашифрованный.txt.enc"

#     if not os.path.exists(input_path):
#         print(f"❌ Ошибка: Файл по пути '{input_path}' не найден!")
#         sys.exit()

#     try:
#         if input_path.endswith(".enc"):
#             output_path = input_path[:-4]
#             decrypt_file(input_path, output_path)
#         else:
#             output_path = input_path + ".enc"
#             encrypt_file(input_path, output_path)
#     except Exception as e:
#         print(f"❌ Ошибка: {e}")
#         sys.exit()

import os
import sys
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .env import get_secret_key

CHUNK_SIZE = 65536


def derive_keys(salt: bytes) -> tuple[bytes, bytes]:
    secret_key = get_secret_key()
    if not secret_key:
        raise EnvironmentError("❌ SECRET_KEY не задан!")

    kdf = Scrypt(
        salt=salt,
        length=64,
        n=2**16,
        r=8,
        p=1,
    )
    key_material = kdf.derive(secret_key.encode("utf-8"))
    return key_material[:32], key_material[32:]


def encrypt_file(
    input_file_path: str, output_file_path: str = None
) -> bytes:
    print(f"\n[+] Обнаружен обычный файл. Запуск шифрования...")
    salt = os.urandom(16)
    iv = os.urandom(16)
    enc_key, mac_key = derive_keys(salt)

    cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
    encryptor = cipher.encryptor()

    signer = hmac.HMAC(mac_key, hashes.SHA256())
    signer.update(salt + iv)

    result_buffer = bytearray()
    result_buffer.extend(salt)
    result_buffer.extend(iv)

    with open(input_file_path, "rb") as fin:
        while chunk := fin.read(CHUNK_SIZE):
            encrypted_chunk = encryptor.update(chunk)
            signer.update(encrypted_chunk)
            result_buffer.extend(encrypted_chunk)

        final_chunk = encryptor.finalize()
        if final_chunk:
            signer.update(final_chunk)
            result_buffer.extend(final_chunk)

        result_buffer.extend(signer.finalize())

    encrypted_bytes = bytes(result_buffer)

    if output_file_path:
        with open(output_file_path, "wb") as fout:
            fout.write(encrypted_bytes)
        print(f"🔒 Успешно зашифровано! Создан файл: {output_file_path}")

    return encrypted_bytes


def decrypt_file(
    input_file_path: str, output_file_path: str = None
) -> bytes:
    print(f"\n[+] Обнаружен зашифрованный файл (.enc). Запуск расшифровки...")
    file_size = os.path.getsize(input_file_path)

    if file_size < 64:
        raise ValueError("❌ Ошибка: Файл слишком мал или поврежден.")

    with open(input_file_path, "rb") as fin:
        salt = fin.read(16)
        iv = fin.read(16)

        fin.seek(file_size - 32)
        expected_mac = fin.read(32)

        enc_key, mac_key = derive_keys(salt)

        verifier = hmac.HMAC(mac_key, hashes.SHA256())
        verifier.update(salt + iv)

        ciphertext_len = file_size - 64
        fin.seek(32)

        remaining = ciphertext_len
        while remaining > 0:
            chunk = fin.read(min(CHUNK_SIZE, remaining))
            verifier.update(chunk)
            remaining -= len(chunk)

        try:
            verifier.verify(expected_mac)
        except InvalidSignature:
            raise PermissionError(
                "❌ Ошибка: Неверный SECRET_KEY или файл был поврежден!"
            )

        cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
        decryptor = cipher.decryptor()

        fin.seek(32)
        remaining = ciphertext_len
        result_buffer = bytearray()

        while remaining > 0:
            chunk = fin.read(min(CHUNK_SIZE, remaining))
            result_buffer.extend(decryptor.update(chunk))
            remaining -= len(chunk)
        result_buffer.extend(decryptor.finalize())

    decrypted_bytes = bytes(result_buffer)

    if output_file_path:
        with open(output_file_path, "wb") as fout:
            fout.write(decrypted_bytes)
        print(f"🔓 Успешно расшифровано! Восстановлен файл: {output_file_path}")

    return decrypted_bytes


if __name__ == "__main__":
    print("=== Умная программа шифрования файлов ===")

    input_path = input("Путь к файлу: ").strip()

    if not os.path.exists(input_path):
        print(f"❌ Ошибка: Файл по пути '{input_path}' не найден!")
        sys.exit()

    try:
        if input_path.endswith(".enc"):
            output_path = input_path[:-4]
            decrypt_file(input_path, output_path)
        else:
            output_path = input_path + ".enc"
            encrypt_file(input_path, output_path)
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        sys.exit()