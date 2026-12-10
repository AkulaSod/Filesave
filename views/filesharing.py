import requests
import os
import uuid
import mimetypes

def file_sharing(FILE_PATH):
    # ──────────────────────────────────────────────
    # Настройки
    # ──────────────────────────────────────────────
    # FILE_PATH = r"C:\Users\Слава\Downloads\Милота.jpg"
    VISITOR_TOKEN = str(uuid.uuid4())
    MAX_DOWNLOADS = 1

    API_BASE = "https://storage.to/api"

    # ──────────────────────────────────────────────
    # 1. Читаем локальный файл
    # ──────────────────────────────────────────────
    if not os.path.isfile(FILE_PATH):
        print(f"ОШИБКА: файл не найден — {FILE_PATH}")
        exit(1)

    filename = os.path.basename(FILE_PATH)
    file_size = os.path.getsize(FILE_PATH)
    content_type = mimetypes.guess_type(FILE_PATH)[0] or "application/octet-stream"

    print(f"Файл: {filename} | MIME: {content_type} | Размер: {file_size} байт")

    with open(FILE_PATH, "rb") as f:
        file_bytes = f.read()

    # ──────────────────────────────────────────────
    # 2. Init — запрашиваем presigned URL
    # ──────────────────────────────────────────────
    headers = {
        "Content-Type": "application/json",
        "X-Visitor-Token": VISITOR_TOKEN,
    }

    init_resp = requests.post(f"{API_BASE}/upload/init", headers=headers, json={
        "filename": filename,
        "content_type": content_type,
        "size": file_size,
    })
    init_resp.raise_for_status()
    init_data = init_resp.json()

    if not init_data.get("success"):
        raise RuntimeError(f"Init failed: {init_data}")

    upload_type = init_data["type"]

    if upload_type == "multipart":
        raise NotImplementedError(
            "Файл больше 50 МБ — нужен multipart upload. "
            "Этот скрипт работает с файлами до 50 МБ."
        )

    upload_url = init_data["upload_url"]
    r2_key = init_data["r2_key"]
    r2_headers = init_data.get("headers", {})

    print(f"Upload URL получен, r2_key: {r2_key}")

    # ──────────────────────────────────────────────
    # 3. Загружаем байты в R2
    # ──────────────────────────────────────────────
    put_headers = {"Content-Type": content_type}
    for k, v in r2_headers.items():
        put_headers[k] = v[0] if isinstance(v, list) else v

    put_resp = requests.put(upload_url, headers=put_headers, data=file_bytes)
    put_resp.raise_for_status()
    print("Файл загружен в R2")

    # ──────────────────────────────────────────────
    # 4. Confirm — подтверждаем загрузку
    # ──────────────────────────────────────────────
    confirm_resp = requests.post(f"{API_BASE}/upload/confirm", headers={
        "Content-Type": "application/json",
        "X-Visitor-Token": VISITOR_TOKEN,
    }, json={
        "filename": filename,
        "size": file_size,
        "content_type": content_type,
        "r2_key": r2_key,
    })
    confirm_resp.raise_for_status()
    confirm_data = confirm_resp.json()

    if not confirm_data.get("success"):
        raise RuntimeError(f"Confirm failed: {confirm_data}")

    file_id = confirm_data["file"]["id"]
    file_url = confirm_data["file"]["url"]
    owner_token = confirm_data["owner_token"]

    print(f"Файл создан: {file_url}")
    print(f"File ID: {file_id}")
    print(f"Owner token: {owner_token}")

    # ──────────────────────────────────────────────
    # 5. Ставим лимит: удалить после 1-го скачивания
    # ──────────────────────────────────────────────
    max_dl_resp = requests.post(
        f"{API_BASE}/file/{file_id}/max-downloads",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Owner {owner_token}",
        },
        json={"max_downloads": MAX_DOWNLOADS},
    )
    max_dl_resp.raise_for_status()
    max_dl_data = max_dl_resp.json()

    if max_dl_data.get("success"):
        print(f"Лимит установлен: файл удалится после {MAX_DOWNLOADS} скачивания(ий)")
    else:
        print(f"Ошибка установки лимита: {max_dl_data}")

    print(f"\nГотово!")
    print("Файл будет автоматически удалён после первого скачивания.")

    return file_url