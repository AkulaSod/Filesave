import math
import os
import secrets
import tempfile
import uuid
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

API_BASE = "https://storage.to" + "/api"
MAX_FILE_SIZE = 5 * 1024 * 1024 * 1024  # Лимит 5 ГБ
CHUNK_SIZE = 65536
TIMEOUT = (15, 180)

def _create_retry_session() -> requests.Session:
    session = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["POST", "PUT", "GET"],
    )
    adapter = HTTPAdapter(max_retries=retries)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
        "Origin": "https://storage.to",
        "Referer": "https://storage.to",
    })
    return session

def _derive_share_keys(share_secret: bytes) -> tuple[bytes, bytes]:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=64,
        salt=None,
        info=b"flet-vault-share-v1",
    )
    key_material = hkdf.derive(share_secret)
    return key_material[:32], key_material[32:]

def _encrypt_for_sharing(src_path: str) -> tuple[str, str]:
    share_secret = secrets.token_bytes(32)
    enc_key, mac_key = _derive_share_keys(share_secret)
    iv = os.urandom(16)

    _, ext = os.path.splitext(src_path)
    ext_bytes = ext.encode("utf-8")[:255]
    header_payload = bytes([len(ext_bytes)]) + ext_bytes

    cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
    encryptor = cipher.encryptor()

    signer = hmac.HMAC(mac_key, hashes.SHA256())
    signer.update(iv)

    fd, temp_path = tempfile.mkstemp(suffix=".enc")
    try:
        with os.fdopen(fd, "wb") as fout, open(src_path, "rb") as fin:
            fout.write(iv)

            enc_header = encryptor.update(header_payload)
            signer.update(enc_header)
            fout.write(enc_header)

            while chunk := fin.read(CHUNK_SIZE):
                enc_chunk = encryptor.update(chunk)
                signer.update(enc_chunk)
                fout.write(enc_chunk)

            final_chunk = encryptor.finalize()
            if final_chunk:
                signer.update(final_chunk)
                fout.write(final_chunk)

            fout.write(signer.finalize())
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise

    return temp_path, share_secret.hex()

class _FileSliceReader:
    """Потоково читает только указанный кусок (чанк) файла, не загружая гигабайты в ОЗУ."""
    def __init__(self, file_obj, offset: int, length: int):
        self.file_obj = file_obj
        self.offset = offset
        self.length = length
        self.bytes_read = 0
        self.file_obj.seek(offset)

    def read(self, size: int = -1) -> bytes:
        remaining = self.length - self.bytes_read
        if remaining <= 0:
            return b""
        if size < 0 or size > remaining:
            size = remaining
        data = self.file_obj.read(size)
        self.bytes_read += len(data)
        return data

    def __len__(self) -> int:
        return self.length
def file_sharing(file_path: str) -> str:
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    orig_size = os.path.getsize(file_path)
    if orig_size > MAX_FILE_SIZE:
        raise ValueError("Файл превышает максимальный лимит 5 ГБ.")

    visitor_token = str(uuid.uuid4())
    max_downloads = 1
    temp_enc_path = None

    try:
        session = _create_retry_session()
        temp_enc_path, secret_hex = _encrypt_for_sharing(file_path)
        enc_size = os.path.getsize(temp_enc_path)
        safe_filename = f"vault_{uuid.uuid4().hex[:12]}.enc"
        content_type = "application/octet-stream"

        headers = {
            "Content-Type": "application/json",
            "X-Visitor-Token": visitor_token,
        }

        init_resp = session.post(
            f"{API_BASE}/upload/init",
            headers=headers,
            json={
                "filename": safe_filename,
                "content_type": content_type,
                "size": enc_size,
            },
            timeout=TIMEOUT,
        )
        init_resp.raise_for_status()
        init_data = init_resp.json()

        if not init_data.get("success"):
            raise RuntimeError(f"Ошибка инициализации загрузки: {init_data}")

        upload_type = init_data.get("type", "single")
        r2_key = init_data["r2_key"]

        if upload_type == "multipart":
            upload_id = init_data["upload_id"]
            parts_raw = (
                init_data.get("initial_urls")
                or init_data.get("part_urls")
                or init_data.get("parts")
                or {}
            )

            if isinstance(parts_raw, dict):
                parts_list = sorted(
                    ((int(k), v) for k, v in parts_raw.items()),
                    key=lambda x: x[0],
                )
            else:
                parts_list = [
                    (
                        p.get("part_number") or p.get("partNumber") or (i + 1)
                        if isinstance(p, dict)
                        else (i + 1),
                        p.get("upload_url") or p.get("url") if isinstance(p, dict) else p,
                    )
                    for i, p in enumerate(parts_raw)
                ]

            if not parts_list:
                raise RuntimeError(f"Сервер не вернул ссылки для частей: {init_data}")

            part_size = init_data.get("part_size") or init_data.get("chunk_size")
            if not part_size:
                if len(parts_list) > 1:
                    raw_part = math.ceil(enc_size / len(parts_list))
                    mb = 1024 * 1024
                    part_size = math.ceil(raw_part / mb) * mb
                else:
                    part_size = enc_size

            completed_parts = []
            with open(temp_enc_path, "rb") as f_enc:
                for part_num, part_url in parts_list:
                    offset = (part_num - 1) * part_size
                    current_chunk_len = min(part_size, enc_size - offset)
                    if current_chunk_len <= 0:
                        break

                    slice_reader = _FileSliceReader(f_enc, offset, current_chunk_len)
                    put_resp = session.put(
                        part_url,
                        data=slice_reader,
                        headers={"Content-Length": str(current_chunk_len)},
                        timeout=TIMEOUT,
                    )
                    put_resp.raise_for_status()
                    raw_etag = put_resp.headers.get("ETag", "").strip('"')
                    completed_parts.append({
                        "partNumber": part_num,
                        "etag": f'"{raw_etag}"',
                    })

            comp_resp = session.post(
                f"{API_BASE}/upload/complete-multipart",
                headers=headers,
                json={
                    "upload_id": upload_id,
                    "r2_key": r2_key,
                    "parts": completed_parts,
                },
                timeout=TIMEOUT,
            )
            if not comp_resp.ok:
                raise RuntimeError(
                    f"Ошибка склейки частей ({comp_resp.status_code}): {comp_resp.text}"
                )

            confirm_resp = session.post(
                f"{API_BASE}/upload/confirm-batch",
                headers=headers,
                json={
                    "collection_id": None,
                    "files": [
                        {
                            "filename": safe_filename,
                            "size": enc_size,
                            "content_type": content_type,
                            "r2_key": r2_key,
                        }
                    ],
                },
                timeout=TIMEOUT,
            )
        else:
            upload_url = init_data["upload_url"]
            r2_headers = init_data.get("headers", {})

            put_headers = {"Content-Type": content_type}
            for k, v in r2_headers.items():
                put_headers[k] = v[0] if isinstance(v, list) else v

            with open(temp_enc_path, "rb") as f_enc:
                put_resp = session.put(
                    upload_url,
                    headers=put_headers,
                    data=f_enc,
                    timeout=TIMEOUT,
                )
                put_resp.raise_for_status()

            confirm_resp = session.post(
                f"{API_BASE}/upload/confirm",
                headers=headers,
                json={
                    "filename": safe_filename,
                    "size": enc_size,
                    "content_type": content_type,
                    "r2_key": r2_key,
                },
                timeout=TIMEOUT,
            )

        confirm_resp.raise_for_status()
        confirm_data = confirm_resp.json()

        if not confirm_data.get("success"):
            raise RuntimeError(f"Ошибка подтверждения загрузки: {confirm_data}")

        file_info = None
        batch_owner_token = None

        if isinstance(confirm_data.get("file"), dict):
            file_info = confirm_data["file"]
        elif isinstance(confirm_data.get("results"), dict) and "0" in confirm_data["results"]:
            item_0 = confirm_data["results"]["0"]
            file_info = item_0.get("file")
            batch_owner_token = item_0.get("owner_token")

        if not file_info:
            raise RuntimeError(f"Неожиданный формат ответа confirm: {confirm_data}")

        file_id = file_info["id"]
        file_url = file_info["url"]
        owner_token = (
            batch_owner_token
            or file_info.get("owner_token")
            or confirm_data.get("owner_token")
            or init_data.get("owner_token")
        )

        if owner_token:
            max_dl_resp = session.post(
                f"{API_BASE}/file/{file_id}/max-downloads",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Owner {owner_token}",
                },
                json={"max_downloads": max_downloads},
                timeout=TIMEOUT,
            )
            max_dl_resp.raise_for_status()

        return f"{file_url}#{secret_hex}"

    finally:
        if temp_enc_path and os.path.exists(temp_enc_path):
            os.remove(temp_enc_path)
def decrypt_downloaded_file(encrypted_file_path: str, output_path: str, share_url_or_key: str) -> str:
    if "#" in share_url_or_key:
        secret_hex = share_url_or_key.split("#", 1)[1].strip()
    else:
        secret_hex = share_url_or_key.strip()

    try:
        share_secret = bytes.fromhex(secret_hex)
    except ValueError as exc:
        raise ValueError("Некорректный формат ключа в ссылке.") from exc

    if len(share_secret) != 32:
        raise ValueError("Неверная длина ключа расшифровки.")

    file_size = os.path.getsize(encrypted_file_path)
    if file_size < 49:
        raise ValueError("Скачанный файл повреждён или слишком мал.")

    enc_key, mac_key = _derive_share_keys(share_secret)

    with open(encrypted_file_path, "rb") as fin:
        iv = fin.read(16)
        fin.seek(file_size - 32)
        expected_mac = fin.read(32)

        verifier = hmac.HMAC(mac_key, hashes.SHA256())
        verifier.update(iv)

        ciphertext_len = file_size - 48
        fin.seek(16)
        remaining = ciphertext_len
        while remaining > 0:
            chunk = fin.read(min(CHUNK_SIZE, remaining))
            verifier.update(chunk)
            remaining -= len(chunk)

        try:
            verifier.verify(expected_mac)
        except InvalidSignature as exc:
            raise PermissionError("Неверный ключ ссылки или файл был подменён!") from exc

        cipher = Cipher(algorithms.AES(enc_key), modes.CTR(iv))
        decryptor = cipher.decryptor()

        fin.seek(16)
        enc_len_byte = fin.read(1)
        ext_len = decryptor.update(enc_len_byte)[0]

        enc_ext_bytes = fin.read(ext_len)
        original_ext = decryptor.update(enc_ext_bytes).decode("utf-8", errors="ignore")

        final_output_path = output_path
        if original_ext and not final_output_path.lower().endswith(original_ext.lower()):
            final_output_path += original_ext

        out_dir = os.path.dirname(os.path.abspath(final_output_path))
        fd, temp_out = tempfile.mkstemp(dir=out_dir, suffix=".tmp")
        try:
            remaining = ciphertext_len - 1 - ext_len
            with os.fdopen(fd, "wb") as fout:
                while remaining > 0:
                    chunk = fin.read(min(CHUNK_SIZE, remaining))
                    fout.write(decryptor.update(chunk))
                    remaining -= len(chunk)
                fout.write(decryptor.finalize())

            os.replace(temp_out, final_output_path)
            if final_output_path != output_path and os.path.exists(output_path) and os.path.getsize(output_path) == 0:
                os.remove(output_path)
            return final_output_path
        except Exception:
            if os.path.exists(temp_out):
                os.remove(temp_out)
            raise
