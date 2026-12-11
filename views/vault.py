import logging
import os
import flet as ft

from . import encryption
from . import filesharing
from .env import change_master_password, VaultSecurityError

log = logging.getLogger("app.views.vault")


def share_file(file_bytes: bytes, filename: str, file_path: str) -> str:
    return filesharing.file_sharing(file_path)


def _format_size(size: int) -> str:
    if size < 1024:
        return f"{size} Б"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} КБ"
    return f"{size / (1024 * 1024):.1f} МБ"


def build_vault(page: ft.Page, master_key: bytes) -> ft.Control:
    session = {"master_key": master_key}

    picker = ft.FilePicker()
    clipboard = ft.Clipboard()
    selected_file = None
    share_link_url = ""

    status_text = ft.Text(
        "Файл останется на вашем устройстве.",
        color=ft.Colors.GREY_600,
        size=13,
        text_align=ft.TextAlign.CENTER,
    )

    content_area = ft.Container(alignment=ft.Alignment.CENTER)
    share_link_area = ft.Container()

    shred_checkbox = ft.Checkbox(
        label="Безопасно удалять исходный файл после шифрования / расшифровки (шредер)",
        value=True,
        active_color=ft.Colors.DEEP_PURPLE_700,
        check_color=ft.Colors.WHITE,
        fill_color={
            ft.ControlState.SELECTED: ft.Colors.DEEP_PURPLE_700,
            ft.ControlState.DEFAULT: ft.Colors.WHITE,
        },
        label_style=ft.TextStyle(
            color=ft.Colors.DEEP_PURPLE_900,
            size=13,
            weight=ft.FontWeight.W_500,
        ),
    )

    receive_by_link_button = ft.Button(
        content=ft.Row(
            tight=True,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.DOWNLOAD, size=18, color=ft.Colors.DEEP_PURPLE_900),
                ft.Text(
                    "Получить по ссылке",
                    color=ft.Colors.DEEP_PURPLE_900,
                    weight=ft.FontWeight.W_600,
                ),
            ],
        ),
        bgcolor=ft.Colors.WHITE,
    )

    change_password_button = ft.Button(
        content=ft.Row(
            tight=True,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.KEY, size=18, color=ft.Colors.DEEP_PURPLE_900),
                ft.Text(
                    "Сменить мастер-пароль",
                    color=ft.Colors.DEEP_PURPLE_900,
                    weight=ft.FontWeight.W_600,
                ),
            ],
        ),
        bgcolor=ft.Colors.WHITE,
    )

    def show_status(message: str, is_error: bool = False):
        status_text.spans = []
        status_text.value = message
        status_text.color = ft.Colors.RED_700 if is_error else ft.Colors.GREY_700
        status_text.update()

    def show_receive_link_dialog(e):
        link_field = ft.TextField(
            label="1. Вставьте защищённую ссылку (с символом #)",
            autofocus=True,
            width=420,
        )
        selected_enc_state = {"path": None}
        chosen_enc_label = ft.Text(
            "Файл .enc не выбран",
            size=12,
            color=ft.Colors.GREY_600,
        )
        dialog_error = ft.Text("", color=ft.Colors.RED_600, size=12)

        async def pick_enc_file(ev):
            files = await picker.pick_files(
                dialog_title="Выберите скачанный файл (.enc)",
                allow_multiple=False,
                with_data=False,
            )
            if files and files[0].path:
                selected_enc_state["path"] = files[0].path
                chosen_enc_label.value = f"Выбран: {files[0].name}"
                chosen_enc_label.color = ft.Colors.GREEN_700
                dialog.update()

        async def submit_receive(ev):
            url_val = (link_field.value or "").strip()
            enc_path = selected_enc_state["path"]

            if not url_val or "#" not in url_val:
                dialog_error.value = "Вставьте полную ссылку с ключом после '#'."
                dialog.update()
                return

            if not enc_path or not os.path.isfile(enc_path):
                dialog_error.value = "Сначала скачайте файл по ссылке в браузере и выберите его здесь."
                dialog.update()
                return

            page.pop_dialog()

            base_name = os.path.basename(enc_path)
            default_out_name = (
                base_name[:-4] if base_name.endswith(".enc") else f"decrypted-{base_name}"
            )

            saved_path = await picker.save_file(
                dialog_title="Куда сохранить расшифрованный файл",
                file_name=default_out_name,
            )
            if not saved_path:
                            saved_path = await picker.save_file(
                dialog_title="Куда сохранить расшифрованный файл",
                file_name=default_out_name,
            )
            if not saved_path:
                show_status("Сохранение отменено.")
                return

            try:
                show_status("Расшифровка файла ключом из ссылки...")
                final_path = filesharing.decrypt_downloaded_file(enc_path, saved_path, url_val)
                if shred_checkbox.value:
                    encryption.secure_delete(enc_path)
                    show_status(
                        f"Файл расшифрован ({os.path.basename(final_path)}), временный .enc удалён."
                    )
                else:
                    show_status(
                        f"Файл успешно расшифрован: {os.path.basename(final_path)}"
                    )
            except Exception as err:
                if saved_path and os.path.exists(saved_path) and os.path.getsize(saved_path) == 0:
                    os.remove(saved_path)
                log.exception("Decrypt from link failed")
                show_status(f"Ошибка расшифровки: {err}", is_error=True)
            # ---> КОНЕЦ ВСТАВКИ <---




        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Расшифровать файл по ссылке"),
            content=ft.Column(
                tight=True,
                spacing=12,
                width=420,
                controls=[
                    ft.Text(
                        "Скачайте зашифрованный .enc файл по ссылке в браузере, затем выберите его ниже и вставьте ссылку с ключом (#).",
                        size=12,
                        color=ft.Colors.GREY_700,
                    ),
                    link_field,
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.OutlinedButton(
                                "2. Выбрать скачанный .enc",
                                icon=ft.Icons.FOLDER_OPEN,
                                on_click=pick_enc_file,
                            ),
                            chosen_enc_label,
                        ],
                    ),
                    dialog_error,
                ],
            ),
            actions=[
                ft.TextButton("Отмена", on_click=lambda ev: page.pop_dialog()),
                ft.FilledButton("Расшифровать", on_click=submit_receive),
            ],
        )
        page.show_dialog(dialog)

    def show_change_password_dialog(e):
        old_field = ft.TextField(
            label="Текущий мастер-пароль",
            password=True,
            can_reveal_password=True,
            autofocus=True,
        )
        new_field = ft.TextField(
            label="Новый мастер-пароль (мин. 10 символов)",
            password=True,
            can_reveal_password=True,
        )
        confirm_field = ft.TextField(
            label="Повторите новый мастер-пароль",
            password=True,
            can_reveal_password=True,
        )
        dialog_error = ft.Text("", color=ft.Colors.RED_600, size=12)

        def submit_password_change(ev):
            old_val = old_field.value or ""
            new_val = new_field.value or ""
            conf_val = confirm_field.value or ""

            if new_val != conf_val:
                dialog_error.value = "Новые пароли не совпадают."
                dialog.update()
                return

            try:
                new_key = change_master_password(old_val, new_val)
                session["master_key"] = new_key
                page.pop_dialog()
                show_status(
                    "Мастер-пароль обновлён. Все старые и новые файлы доступны."
                )
            except (ValueError, PermissionError, VaultSecurityError) as err:
                dialog_error.value = str(err)
                dialog.update()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Смена мастер-пароля"),
            content=ft.Column(
                tight=True,
                spacing=12,
                width=360,
                controls=[
                    old_field,
                    new_field,
                    confirm_field,
                    dialog_error,
                ],
            ),
            actions=[
                ft.TextButton("Отмена", on_click=lambda ev: page.pop_dialog()),
                ft.FilledButton("Сохранить", on_click=submit_password_change),
            ],
        )
        page.show_dialog(dialog)

    receive_by_link_button.on_click = show_receive_link_dialog
    change_password_button.on_click = show_change_password_dialog

    async def copy_share_link(e=None):
        if not share_link_url:
            show_status("Сначала нажмите «Поделиться».")
            return
        try:
            await clipboard.set(share_link_url)
        except Exception:
            log.exception("Could not copy the share link")
            show_status(
                "Не удалось скопировать ссылку. Выделите её в поле и скопируйте.",
                is_error=True,
            )
            return
        show_status("Ссылка скопирована в буфер обмена.")

    def show_share_link(url: str):
        nonlocal share_link_url
        share_link_url = url
        share_link_area.content = ft.Container(
            width=720,
            padding=ft.Padding.all(18),
            border_radius=18,
            gradient=ft.LinearGradient(
                colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
            ),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Text(
                        "Защищённая ссылка (удалится после 1 скачивания)",
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.WHITE,
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.TextField(
                                value=url,
                                read_only=True,
                                enable_interactive_selection=True,
                                color=ft.Colors.WHITE,
                                bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.WHITE),
                                border_color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
                                focused_border_color=ft.Colors.WHITE,
                                expand=True,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CONTENT_COPY,
                                icon_color=ft.Colors.DEEP_PURPLE_800,
                                bgcolor=ft.Colors.WHITE,
                                tooltip="Скопировать ссылку",
                                on_click=copy_share_link,
                            ),
                        ],
                    ),
                ],
            ),
        )
        page.update()
        show_status("Скопируйте ссылку целиком (вместе с '#') и отправьте получателю.")

    async def choose_file(e=None):
        nonlocal selected_file
        files = await picker.pick_files(
            dialog_title="Выберите файл",
            allow_multiple=False,
            with_data=False,
        )
        if not files:
            return
        selected_file = files[0]
        share_link_area.content = None
        share_link_area.update()
        log.info("Selected file: %s (%s bytes)", selected_file.name, selected_file.size)
        show_status("Файл добавлен. Выберите, что сделать дальше.")
        content_area.content = selected_content()
        content_area.update()

    async def run_file_action(action: str):
        nonlocal selected_file
        if selected_file is None or not selected_file.path:
            show_status("Сначала выберите файл.", is_error=True)
            return


        if action == "share":
            try:
                show_status("Шифрование и загрузка файла в облако...")
                result_url = share_file(b"", selected_file.name, selected_file.path)
                show_share_link(result_url)
            except Exception as err:
                log.exception("Share failed")
                show_status(f"Ошибка при отправке файла: {err}", is_error=True)
            return

        if action == "encrypt":
            output_name = f"{selected_file.name}.enc"
            saved_path = await picker.save_file(
                dialog_title="Сохранить зашифрованный файл",
                file_name=output_name,
            )
            if not saved_path:
                show_status("Сохранение отменено.")
                return

            if os.path.abspath(saved_path) == os.path.abspath(selected_file.path):
                show_status(
                    "Нельзя перезаписать исходный файл поверх самого себя.",
                    is_error=True,
                )
                return

            try:
                show_status("Шифрование файла...")
                encryption.encrypt_file(
                    selected_file.path, saved_path, session["master_key"]
                )
                if shred_checkbox.value:
                    encryption.secure_delete(selected_file.path)
                    selected_file = None
                    content_area.content = ft.Container(
                        width=720,
                        padding=ft.Padding.symmetric(vertical=28, horizontal=22),
                        border_radius=22,
                        gradient=ft.LinearGradient(
                            colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
                            begin=ft.Alignment.TOP_LEFT,
                            end=ft.Alignment.BOTTOM_RIGHT,
                        ),
                        content=upload_content(),
                    )
                    content_area.update()
                    show_status(
                        f"Файл зашифрован ({os.path.basename(saved_path)}), оригинал затёрт шредером."
                    )
                else:
                    show_status(
                        f"Файл зашифрован ({os.path.basename(saved_path)}), оригинал сохранён."
                    )

            except Exception as err:
                # Удаляем пустой файл на 0 байт, который создал диалог Windows, если произошла ошибка
                if saved_path and os.path.exists(saved_path) and os.path.getsize(saved_path) == 0:
                    os.remove(saved_path)
                log.exception("Operation failed")
                show_status(f"Ошибка: {err}", is_error=True)

            return

        if action == "decrypt":
            default_name = (
                selected_file.name[:-4]
                if selected_file.name.endswith(".enc")
                else f"decrypted-{selected_file.name}"
            )
            saved_path = await picker.save_file(
                dialog_title="Сохранить расшифрованный файл",
                file_name=default_name,
            )
            if not saved_path:
                show_status("Сохранение отменено.")
                return

            if os.path.abspath(saved_path) == os.path.abspath(selected_file.path):
                show_status(
                    "Нельзя перезаписать зашифрованный файл поверх самого себя.",
                    is_error=True,
                )
                return

            try:
                show_status("Проверка подписи и расшифровка...")
                encryption.decrypt_file(
                    selected_file.path, saved_path, session["master_key"]
                )
                if shred_checkbox.value:
                    encryption.secure_delete(selected_file.path)
                    selected_file = None
                    content_area.content = ft.Container(
                        width=720,
                        padding=ft.Padding.symmetric(vertical=28, horizontal=22),
                        border_radius=22,
                        gradient=ft.LinearGradient(
                            colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
                            begin=ft.Alignment.TOP_LEFT,
                            end=ft.Alignment.BOTTOM_RIGHT,
                        ),
                        content=upload_content(),
                    )
                    content_area.update()
                    show_status(
                        f"Файл расшифрован ({os.path.basename(saved_path)}), шифротекст затёрт шредером."
                    )
                else:
                    show_status(
                        f"Файл расшифрован ({os.path.basename(saved_path)}), файл .enc сохранён."
                    )

            except PermissionError as perm_err:
                show_status(str(perm_err), is_error=True)
            except Exception as err:
                # Удаляем пустой файл на 0 байт, который создал диалог Windows, если произошла ошибка
                if saved_path and os.path.exists(saved_path) and os.path.getsize(saved_path) == 0:
                    os.remove(saved_path)
                log.exception("Operation failed")
                show_status(f"Ошибка: {err}", is_error=True)

            return

    def action_handler(action: str):
        async def handle(e=None):
            await run_file_action(action)

        return handle

    def action_button(icon, title: str, description: str, action: str, color):
        return ft.Button(
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=9,
                controls=[
                    ft.Icon(icon, size=28, color=ft.Colors.WHITE),
                    ft.Text(
                        title,
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        description,
                        size=12,
                        color=ft.Colors.PURPLE_100,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
            width=205,
            height=145,
            bgcolor=color,
            color=ft.Colors.WHITE,
            style=ft.ButtonStyle(padding=ft.Padding.all(16)),
            on_click=action_handler(action),
        )

    def selected_content() -> ft.Control:
        file_name = selected_file.name
        file_size = _format_size(selected_file.size)
        return ft.Column(
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
            controls=[
                ft.Container(
                    width=720,
                    padding=ft.Padding.symmetric(vertical=20, horizontal=24),
                    border_radius=22,
                    gradient=ft.LinearGradient(
                        colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
                        begin=ft.Alignment.TOP_LEFT,
                        end=ft.Alignment.BOTTOM_RIGHT,
                    ),
                    content=ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                        controls=[
                            ft.Image(
                                src="box-closed.svg",
                                width=112,
                                height=92,
                                fit=ft.BoxFit.CONTAIN,
                                semantics_label="Закрытый ящик с файлом",
                            ),
                            ft.Text(
                                "Ящик закрыт",
                                size=19,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.WHITE,
                            ),
                            ft.Text(
                                file_name,
                                size=14,
                                color=ft.Colors.WHITE,
                                text_align=ft.TextAlign.CENTER,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(file_size, size=12, color=ft.Colors.PURPLE_100),
                        ],
                    ),
                ),
                ft.Text(
                    "Что хотите сделать?",
                    size=20,
                    weight=ft.FontWeight.W_600,
                    color=ft.Colors.DEEP_PURPLE_900,
                ),
                ft.Row(
                    wrap=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=12,
                    run_spacing=12,
                    controls=[
                        action_button(
                            ft.Icons.LOCK,
                            "Зашифровать",
                            "Защитить содержимое",
                            "encrypt",
                            ft.Colors.DEEP_PURPLE_700,
                        ),
                        action_button(
                            ft.Icons.SHARE,
                            "Поделиться",
                            "Отправить файл",
                            "share",
                            ft.Colors.PURPLE_600,
                        ),
                        action_button(
                            ft.Icons.LOCK_OPEN,
                            "Расшифровать",
                            "Вернуть исходный вид",
                            "decrypt",
                            ft.Colors.PURPLE_800,
                        ),
                    ],
                ),
                ft.OutlinedButton(
                    content="Выбрать другой файл",
                    icon=ft.Icons.FOLDER_OPEN,
                    on_click=choose_file,
                ),
            ],
        )

    def upload_content() -> ft.Control:
        return ft.Column(
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=13,
            controls=[
                ft.Image(
                    src="box-open.svg",
                    width=142,
                    height=112,
                    fit=ft.BoxFit.CONTAIN,
                    semantics_label="Открытый ящик для файла",
                ),
                ft.Text(
                    "Ваш файл — в надёжном месте",
                    size=21,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text(
                    "Выберите файл с компьютера, чтобы поместить его в сейф",
                    size=14,
                    color=ft.Colors.PURPLE_100,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Button(
                    content=ft.Row(
                        tight=True,
                        spacing=9,
                        controls=[
                            ft.Icon(ft.Icons.FOLDER_OPEN, size=19),
                            ft.Text("Выбрать файл", weight=ft.FontWeight.W_600),
                        ],
                    ),
                    bgcolor=ft.Colors.WHITE,
                    color=ft.Colors.DEEP_PURPLE_800,
                    style=ft.ButtonStyle(
                        padding=ft.Padding.symmetric(vertical=13, horizontal=22)
                    ),
                    on_click=choose_file,
                ),
            ],
        )

    content_area.content = ft.Container(
        width=720,
        padding=ft.Padding.symmetric(vertical=28, horizontal=22),
        border_radius=22,
        gradient=ft.LinearGradient(
            colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
        ),
        content=upload_content(),
    )

    panel = ft.Container(
        width=820,
        padding=ft.Padding.all(34),
        border_radius=28,
        bgcolor=ft.Colors.WHITE,
        shadow=ft.BoxShadow(
            color=ft.Colors.with_opacity(0.22, ft.Colors.BLACK),
            blur_radius=28,
            spread_radius=1,
            offset=ft.Offset(0, 12),
        ),
        content=ft.Column(
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
            controls=[
                ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        ft.Text(
                            "Файлосейф",
                            size=29,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.DEEP_PURPLE_900,
                        ),
                        ft.Text(
                            "Управляйте файлами безопасно и просто",
                            size=14,
                            color=ft.Colors.GREY_600,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
                content_area,
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[shred_checkbox],
                ),
                status_text,
                share_link_area,
            ],
        ),
    )

    header = ft.Container(
        padding=ft.Padding.symmetric(vertical=18, horizontal=30),
        content=ft.Row(
            spacing=12,
            controls=[
                ft.Row(
                    tight=True,
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.SHIELD, color=ft.Colors.WHITE, size=25),
                        ft.Text(
                            "ФАЙЛОСЕЙФ",
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        ),
                    ],
                ),
                ft.Container(expand=True),
                receive_by_link_button,
                change_password_button,
            ],
        ),
    )

    return ft.Container(
        expand=True,
        gradient=ft.LinearGradient(
            colors=[
                ft.Colors.DEEP_PURPLE_900,
                ft.Colors.PURPLE_700,
                ft.Colors.PURPLE_500,
            ],
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
        ),
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.ALWAYS,
            spacing=0,
            controls=[
                header,
                ft.Container(
                    padding=ft.Padding.symmetric(vertical=28, horizontal=16),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[panel],
                    ),
                ),
            ],
        ),
    )
