# from filesharing import file_sharing
# from . import encryption

# import logging
# import os

# from dotenv import load_dotenv, set_key
# import flet as ft


# dotenv_path = "../.env"
# log = logging.getLogger("app.views.vault")


# def encrypt_file(file_path) -> bytes:
#     """Вставьте сюда свою логику шифрования и верните зашифрованные байты."""
#     return encryption.encrypt_file(file_path)


# def decrypt_file(file_path) -> bytes:
#     """Вставьте сюда свою логику расшифровки и верните исходные байты."""
#     return encryption.decrypt_file(file_path)


# def share_file(file_bytes: bytes, filename: str, file_path: str) -> str:
#     """Верните ссылку для отправки; сейчас показана ссылка-заглушка."""
#     return file_sharing(file_path)


# def _format_size(size: int) -> str:
#     if size < 1024:
#         return f"{size} Б"
#     if size < 1024 * 1024:
#         return f"{size / 1024:.1f} КБ"
#     return f"{size / (1024 * 1024):.1f} МБ"


# def build_vault(page: ft.Page) -> ft.Control:
#     picker = ft.FilePicker()
#     clipboard = ft.Clipboard()
#     selected_file = None
#     share_link_url = ""
#     account_stolen = False

#     status_text = ft.Text(
#         "Файл останется на вашем устройстве.",
#         color=ft.Colors.GREY_600,
#         size=13,
#         text_align=ft.TextAlign.CENTER,
#     )

#     content_area = ft.Container(alignment=ft.Alignment.CENTER)
#     share_link_area = ft.Container()
#     account_button = ft.Button(content=ft.Text("Украден?"))
#     account_button.color = ft.Colors.DEEP_PURPLE_900

#     set_secret_key_button = ft.Button(content=ft.Text("Установить секретный ключ"))
#     set_secret_key_button.color = ft.Colors.DEEP_PURPLE_900
#     set_secret_key_button.bgcolor = ft.Colors.WHITE

#     set_password_button = ft.Button(content=ft.Text("Установить пароль"))
#     set_password_button.color = ft.Colors.DEEP_PURPLE_900
#     set_password_button.bgcolor = ft.Colors.WHITE

#     def account_content() -> ft.Row:
#         label = "Аккаунт украден" if account_stolen else "Мой аккаунт"
#         label_color = ft.Colors.RED_700 if account_stolen else ft.Colors.DEEP_PURPLE_900
#         icon = ft.Icons.WARNING_AMBER if account_stolen else ft.Icons.ACCOUNT_CIRCLE
#         return ft.Row(
#             tight=True,
#             spacing=10,
#             controls=[
#                 ft.Icon(icon, color=label_color, size=22),
#                 ft.Text(label, color=label_color, weight=ft.FontWeight.W_600),
#             ],
#         )

#     def refresh_account_button():
#         account_button.content = account_content()
#         account_button.bgcolor = ft.Colors.RED_50 if account_stolen else ft.Colors.WHITE
#         account_button.update()

#     def confirm_stolen():
#         nonlocal account_stolen
#         account_stolen = True
#         page.pop_dialog()
#         refresh_account_button()
#         status_text.value = "Аккаунт помечен как украденный."
#         status_text.update()
#         log.info("Account marked as stolen")

#     def show_account_dialog():
#         if account_stolen:
#             dialog = ft.AlertDialog(
#                 modal=True,
#                 title=ft.Text("Аккаунт помечен как украденный"),
#                 content=ft.Text("Статус аккаунта изменён в этом окне приложения."),
#                 actions=[
#                     ft.TextButton(
#                         content="Понятно",
#                         on_click=lambda: page.pop_dialog(),
#                     )
#                 ],
#             )
#         else:
#             dialog = ft.AlertDialog(
#                 modal=True,
#                 title=ft.Text("Отметить аккаунт как украденный?"),
#                 content=ft.Text(
#                     "Это изменит отображаемый статус аккаунта в приложении."
#                 ),
#                 actions=[
#                     ft.TextButton(
#                         content="Отмена",
#                         on_click=lambda: page.pop_dialog(),
#                     ),
#                     ft.Button(
#                         content="Да, отметить",
#                         bgcolor=ft.Colors.RED_700,
#                         color=ft.Colors.WHITE,
#                         on_click=confirm_stolen,
#                     ),
#                 ],
#                 actions_alignment=ft.MainAxisAlignment.END,
#             )
#         page.show_dialog(dialog)

#     def show_set_secret_key_dialog():
#         field = ft.TextField(autofocus=True)

#         def close_dialog():
#             dialog.open = False

#             secret_key = field.value

#             with open("views/.env", "w") as f:
#                 f.write(f"SECRET_KEY={secret_key}\nVAULT_PASSWORD={os.getenv('VAULT_PASSWORD')}")

#             set_key(dotenv_path, "SECRET_KEY", secret_key)
#             load_dotenv(override=True)

#         dialog = ft.AlertDialog(
#             modal=True,
#             title=ft.Text("Введите секретный ключ"),
#             content=field,
#             actions=[
#                 ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
#                 ft.FilledButton("ОК", on_click=close_dialog),
#             ],
#         )
#         page.show_dialog(dialog)

#     def show_set_password_dialog():
#         field = ft.TextField(autofocus=True)

#         def close_dialog():
#             dialog.open = False

#             password = field.value

#             with open("views/.env", "w") as f:
#                 f.write(f"SECRET_KEY={os.getenv('SECRET_KEY')}\nVAULT_PASSWORD={password}")

#             set_key(dotenv_path, "VAULT_PASSWORD", password)
#             load_dotenv(override=True)

#         dialog = ft.AlertDialog(
#             modal=True,
#             title=ft.Text("Введите пароль"),
#             content=field,
#             actions=[
#                 ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
#                 ft.FilledButton("ОК", on_click=close_dialog),
#             ],
#         )
#         page.show_dialog(dialog)

#     account_button.on_click = show_account_dialog
#     account_button.bgcolor = ft.Colors.WHITE

#     set_secret_key_button.on_click = show_set_secret_key_dialog
#     set_password_button.on_click = show_set_password_dialog

#     def show_status(message: str):
#         status_text.spans = []
#         status_text.value = message
#         status_text.update()

#     async def copy_share_link():
#         if not share_link_url:
#             show_status("Сначала нажмите «Поделиться».")
#             return
#         try:
#             await clipboard.set(share_link_url)
#         except Exception:
#             log.exception("Could not copy the share link")
#             show_status("Не удалось скопировать ссылку. Выделите её в поле и скопируйте.")
#             return
#         show_status("Ссылка скопирована в буфер обмена.")

#     def show_share_link(url: str):
#         nonlocal share_link_url
#         share_link_url = url
#         share_link_area.content = ft.Container(
#             width=720,
#             padding=ft.Padding.all(18),
#             border_radius=18,
#             gradient=ft.LinearGradient(
#                 colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
#                 begin=ft.Alignment.TOP_LEFT,
#                 end=ft.Alignment.BOTTOM_RIGHT,
#             ),
#             content=ft.Column(
#                 tight=True,
#                 spacing=10,
#                 controls=[
#                     ft.Text(
#                         "Ссылка для отправки (заглушка)",
#                         weight=ft.FontWeight.W_600,
#                         color=ft.Colors.WHITE,
#                     ),
#                     ft.Row(
#                         spacing=8,
#                         controls=[
#                             ft.TextField(
#                                 value=url,
#                                 read_only=True,
#                                 enable_interactive_selection=True,
#                                 color=ft.Colors.WHITE,
#                                 bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.WHITE),
#                                 border_color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
#                                 focused_border_color=ft.Colors.WHITE,
#                                 expand=True,
#                             ),
#                             ft.IconButton(
#                                 icon=ft.Icons.CONTENT_COPY,
#                                 icon_color=ft.Colors.DEEP_PURPLE_800,
#                                 bgcolor=ft.Colors.WHITE,
#                                 tooltip="Скопировать ссылку",
#                                 on_click=copy_share_link,
#                             ),
#                         ],
#                     ),
#                     ft.Button(
#                         content="Открыть ссылку",
#                         icon=ft.Icons.OPEN_IN_NEW,
#                         url=url,
#                     ),
#                 ],
#             ),
#         )
#         page.update()
#         show_status("Скопируйте ссылку или откройте её в браузере.")

#     async def choose_file():
#         nonlocal selected_file
#         files = await picker.pick_files(
#             dialog_title="Выберите файл",
#             allow_multiple=False,
#             with_data=True,
#         )
#         if not files:
#             return
#         selected_file = files[0]
#         share_link_area.content = None
#         share_link_area.update()
#         log.info("Selected file: %s (%s bytes)", selected_file.name, selected_file.size)
#         status_text.value = "Файл добавлен. Выберите, что сделать дальше."
#         status_text.update()
#         content_area.content = selected_content()
#         content_area.update()

#     async def run_file_action(action: str):
#         if selected_file is None:
#             show_status("Сначала выберите файл.")
#             return
#         file_bytes = selected_file.bytes or b""
#         try:
#             if action == "encrypt":
#                 result_bytes = encrypt_file(selected_file.path)
#             elif action == "decrypt":
#                 result_bytes = decrypt_file(selected_file.path)
#             else:
#                 result_url = share_file(file_bytes, selected_file.name, selected_file.path)
#         except NotImplementedError:
#             hook = {
#                 "encrypt": "encrypt_file()",
#                 "decrypt": "decrypt_file()",
#                 "share": "share_file()",
#             }[action]
#             show_status(f"Добавьте свою логику в {hook} в файле views/vault.py.")
#             return
#         except Exception:
#             log.exception("File action failed: %s", action)
#             show_status("Не удалось выполнить действие. Проверьте свою функцию.")
#             return

#         if action == "share":
#             show_share_link(result_url)
#             return

#         if action in ("encrypt", "decrypt"):
#             if not isinstance(result_bytes, bytes):
#                 show_status("Функция должна вернуть результат в виде bytes.")
#                 return
#             output_name = (
#                 f"encrypted-{selected_file.name}"
#                 if action == "encrypt"
#                 else f"decrypted-{selected_file.name}"
#             )
#             saved_path = await picker.save_file(
#                 dialog_title="Сохранить результат",
#                 file_name=output_name,
#                 src_bytes=result_bytes,
#             )
#             if saved_path is None:
#                 show_status("Сохранение результата отменено.")
#                 return
#             show_status(f"Результат сохранён: {output_name}")
#             return

#         show_status("Отправка выполнена вашей функцией.")

#     def action_handler(action: str):
#         async def handle():
#             await run_file_action(action)

#         return handle

#     def action_button(icon, title: str, description: str, action: str, color):
#         return ft.Button(
#             content=ft.Column(
#                 tight=True,
#                 horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#                 spacing=9,
#                 controls=[
#                     ft.Icon(icon, size=28, color=ft.Colors.WHITE),
#                     ft.Text(
#                         title,
#                         size=16,
#                         weight=ft.FontWeight.BOLD,
#                         color=ft.Colors.WHITE,
#                         text_align=ft.TextAlign.CENTER,
#                     ),
#                     ft.Text(
#                         description,
#                         size=12,
#                         color=ft.Colors.PURPLE_100,
#                         text_align=ft.TextAlign.CENTER,
#                     ),
#                 ],
#             ),
#             width=205,
#             height=145,
#             bgcolor=color,
#             color=ft.Colors.WHITE,
#             style=ft.ButtonStyle(padding=ft.Padding.all(16)),
#             on_click=action_handler(action),
#         )

#     def selected_content() -> ft.Control:
#         file_name = selected_file.name
#         file_size = _format_size(selected_file.size)
#         return ft.Column(
#             tight=True,
#             horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#             spacing=20,
#             controls=[
#                 ft.Container(
#                     width=720,
#                     padding=ft.Padding.symmetric(vertical=20, horizontal=24),
#                     border_radius=22,
#                     gradient=ft.LinearGradient(
#                         colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
#                         begin=ft.Alignment.TOP_LEFT,
#                         end=ft.Alignment.BOTTOM_RIGHT,
#                     ),
#                     content=ft.Column(
#                         tight=True,
#                         horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#                         spacing=8,
#                         controls=[
#                             ft.Image(
#                                 src="box-closed.svg",
#                                 width=112,
#                                 height=92,
#                                 fit=ft.BoxFit.CONTAIN,
#                                 semantics_label="Закрытый ящик с файлом",
#                             ),
#                             ft.Text(
#                                 "Ящик закрыт", 
#                                 size=19,
#                                 weight=ft.FontWeight.BOLD,
#                                 color=ft.Colors.WHITE,
#                             ),
#                             ft.Text(
#                                 file_name,
#                                 size=14,
#                                 color=ft.Colors.WHITE,
#                                 text_align=ft.TextAlign.CENTER,
#                                 max_lines=2,
#                                 overflow=ft.TextOverflow.ELLIPSIS,
#                             ),
#                             ft.Text(file_size, size=12, color=ft.Colors.PURPLE_100),
#                         ],
#                     ),
#                 ),
#                 ft.Text(
#                     "Что хотите сделать?",
#                     size=20,
#                     weight=ft.FontWeight.W_600,
#                     color=ft.Colors.DEEP_PURPLE_900,
#                 ),
#                 ft.Row(
#                     wrap=True,
#                     alignment=ft.MainAxisAlignment.CENTER,
#                     spacing=12,
#                     run_spacing=12,
#                     controls=[
#                         action_button(
#                             ft.Icons.LOCK,
#                             "Зашифровать",
#                             "Защитить содержимое",
#                             "encrypt",
#                             ft.Colors.DEEP_PURPLE_700,
#                         ),
#                         action_button(
#                             ft.Icons.SHARE,
#                             "Поделиться",
#                             "Отправить файл",
#                             "share",
#                             ft.Colors.PURPLE_600,
#                         ),
#                         action_button(
#                             ft.Icons.LOCK_OPEN,
#                             "Расшифровать",
#                             "Вернуть исходный вид",
#                             "decrypt",
#                             ft.Colors.PURPLE_800,
#                         ),
#                     ],
#                 ),
#                 ft.OutlinedButton(
#                     content="Выбрать другой файл",
#                     icon=ft.Icons.FOLDER_OPEN,
#                     on_click=choose_file,
#                 ),
#             ],
#         )

#     def upload_content() -> ft.Control:
#         return ft.Column(
#             tight=True,
#             horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#             spacing=13,
#             controls=[
#                 ft.Image(
#                     src="box-open.svg",
#                     width=142,
#                     height=112,
#                     fit=ft.BoxFit.CONTAIN,
#                     semantics_label="Открытый ящик для файла",
#                 ),
#                 ft.Text(
#                     "Ваш файл — в надёжном месте",
#                     size=21,
#                     weight=ft.FontWeight.BOLD,
#                     color=ft.Colors.WHITE,
#                     text_align=ft.TextAlign.CENTER,
#                 ),
#                 ft.Text(
#                     "Выберите файл с компьютера, чтобы поместить его в сейф",
#                     size=14,
#                     color=ft.Colors.PURPLE_100,
#                     text_align=ft.TextAlign.CENTER,
#                 ),
#                 ft.Button(
#                     content=ft.Row(
#                         tight=True,
#                         spacing=9,
#                         controls=[
#                             ft.Icon(ft.Icons.FOLDER_OPEN, size=19),
#                             ft.Text("Выбрать файл", weight=ft.FontWeight.W_600),
#                         ],
#                     ),
#                     bgcolor=ft.Colors.WHITE,
#                     color=ft.Colors.DEEP_PURPLE_800,
#                     style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=13, horizontal=22)),
#                     on_click=choose_file,
#                 ),
#             ],
#         )

#     content_area.content = ft.Container(
#         width=720,
#         padding=ft.Padding.symmetric(vertical=28, horizontal=22),
#         border_radius=22,
#         gradient=ft.LinearGradient(
#             colors=[ft.Colors.DEEP_PURPLE_800, ft.Colors.PURPLE_600],
#             begin=ft.Alignment.TOP_LEFT,
#             end=ft.Alignment.BOTTOM_RIGHT,
#         ),
#         content=upload_content(),
#     )

#     panel = ft.Container(
#         width=820,
#         padding=ft.Padding.all(34),
#         border_radius=28,
#         bgcolor=ft.Colors.WHITE,
#         shadow=ft.BoxShadow(
#             color=ft.Colors.with_opacity(0.22, ft.Colors.BLACK),
#             blur_radius=28,
#             spread_radius=1,
#             offset=ft.Offset(0, 12),
#         ),
#         content=ft.Column(
#             tight=True,
#             horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#             spacing=20,
#             controls=[
#                 ft.Column(
#                     tight=True,
#                     horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#                     spacing=6,
#                     controls=[
#                         ft.Text(
#                             "Файлосейф",
#                             size=29,
#                             weight=ft.FontWeight.BOLD,
#                             color=ft.Colors.DEEP_PURPLE_900,
#                         ),
#                         ft.Text(
#                             "Управляйте файлами безопасно и просто",
#                             size=14,
#                             color=ft.Colors.GREY_600,
#                             text_align=ft.TextAlign.CENTER,
#                         ),
#                     ],
#                 ),
#                 content_area,
#                 status_text,
#                 share_link_area,
#             ],
#         ),
#     )

#     header = ft.Container(
#         padding=ft.Padding.symmetric(vertical=18, horizontal=30),
#         content=ft.Row(
#             controls=[
#                 ft.Row(
#                     tight=True,
#                     spacing=10,
#                     controls=[
#                         ft.Icon(ft.Icons.SHIELD, color=ft.Colors.WHITE, size=25),
#                         ft.Text(
#                             "ФАЙЛОСЕЙФ",
#                             size=15,
#                             weight=ft.FontWeight.BOLD,
#                             color=ft.Colors.WHITE,
#                         ),
#                     ],
#                 ),
#                 ft.Container(expand=True),
#                 # account_button,
#                 set_secret_key_button,
#                 set_password_button
#             ],
#         ),
#     )

#     return ft.Container(
#         expand=True,
#         gradient=ft.LinearGradient(
#             colors=[ft.Colors.DEEP_PURPLE_900, ft.Colors.PURPLE_700, ft.Colors.PURPLE_500],
#             begin=ft.Alignment.TOP_LEFT,
#             end=ft.Alignment.BOTTOM_RIGHT,
#         ),
#         content=ft.Column(
#             expand=True,
#             scroll=ft.ScrollMode.ALWAYS,
#             spacing=0,
#             controls=[
#                 header,
#                 ft.Container(
#                     padding=ft.Padding.symmetric(vertical=28, horizontal=16),
#                     content=ft.Row(
#                         alignment=ft.MainAxisAlignment.CENTER,
#                         controls=[panel],
#                     ),
#                 ),
#             ],
#         ),
#     )

from . import encryption
from . import filesharing
from .env import init_keys, set_secret_key, set_vault_password

import logging
import flet as ft

log = logging.getLogger("app.views.vault")


def encrypt_file(file_path) -> bytes:
    return encryption.encrypt_file(file_path)


def decrypt_file(file_path) -> bytes:
    return encryption.decrypt_file(file_path)


def share_file(file_bytes: bytes, filename: str, file_path: str) -> str:
    return filesharing.file_sharing(file_path)


def _format_size(size: int) -> str:
    if size < 1024:
        return f"{size} Б"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} КБ"
    return f"{size / (1024 * 1024):.1f} МБ"


def build_vault(page: ft.Page) -> ft.Control:
    init_keys()
    picker = ft.FilePicker()
    clipboard = ft.Clipboard()
    selected_file = None
    share_link_url = ""
    account_stolen = False

    status_text = ft.Text(
        "Файл останется на вашем устройстве.",
        color=ft.Colors.GREY_600,
        size=13,
        text_align=ft.TextAlign.CENTER,
    )

    content_area = ft.Container(alignment=ft.Alignment.CENTER)
    share_link_area = ft.Container()
    account_button = ft.Button(content=ft.Text("Украден?"))
    account_button.bgcolor = ft.Colors.WHITE

    set_secret_key_button = ft.Button(content=ft.Text("Установить секретный ключ"))
    set_secret_key_button.bgcolor = ft.Colors.WHITE

    set_password_button = ft.Button(content=ft.Text("Установить пароль"))
    set_password_button.bgcolor = ft.Colors.WHITE

    def account_content() -> ft.Row:
        label = "Аккаунт украден" if account_stolen else "Мой аккаунт"
        label_color = ft.Colors.RED_700 if account_stolen else ft.Colors.DEEP_PURPLE_900
        icon = ft.Icons.WARNING_AMBER if account_stolen else ft.Icons.ACCOUNT_CIRCLE
        return ft.Row(
            tight=True,
            spacing=10,
            controls=[
                ft.Icon(icon, color=label_color, size=22),
                ft.Text(label, color=label_color, weight=ft.FontWeight.W_600),
            ],
        )

    def refresh_account_button():
        account_button.content = account_content()
        account_button.bgcolor = ft.Colors.RED_50 if account_stolen else ft.Colors.WHITE
        account_button.update()

    def confirm_stolen():
        nonlocal account_stolen
        account_stolen = True
        page.pop_dialog()
        refresh_account_button()
        status_text.value = "Аккаунт помечен как украденный."
        status_text.update()
        log.info("Account marked as stolen")

    def show_account_dialog():
        if account_stolen:
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Аккаунт помечен как украденный"),
                content=ft.Text("Статус аккаунта изменён в этом окне приложения."),
                actions=[
                    ft.TextButton(
                        content="Понятно",
                        on_click=lambda: page.pop_dialog(),
                    )
                ],
            )
        else:
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Отметить аккаунт как украденный?"),
                content=ft.Text(
                    "Это изменит отображаемый статус аккаунта в приложении."
                ),
                actions=[
                    ft.TextButton(
                        content="Отмена",
                        on_click=lambda: page.pop_dialog(),
                    ),
                    ft.Button(
                        content="Да, отметить",
                        bgcolor=ft.Colors.RED_700,
                        color=ft.Colors.WHITE,
                        on_click=confirm_stolen,
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        page.show_dialog(dialog)

    def show_set_secret_key_dialog():
        field = ft.TextField(autofocus=True, password=True, can_reveal_password=True)

        def close_dialog(e):
            if field.value:
                set_secret_key(field.value)
                show_status("Секретный ключ надёжно сохранён.")
            page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Введите секретный ключ"),
            content=field,
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton("ОК", on_click=close_dialog),
            ],
        )
        page.show_dialog(dialog)

    def show_set_password_dialog():
        field = ft.TextField(autofocus=True, password=True, can_reveal_password=True)

        def close_dialog(e):
            if field.value:
                set_vault_password(field.value)
                show_status("Пароль хранилища надёжно сохранён.")
            page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Введите пароль"),
            content=field,
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton("ОК", on_click=close_dialog),
            ],
        )
        page.show_dialog(dialog)

    account_button.on_click = show_account_dialog

    set_secret_key_button.on_click = show_set_secret_key_dialog
    set_password_button.on_click = show_set_password_dialog

    def show_status(message: str):
        status_text.spans = []
        status_text.value = message
        status_text.update()

    async def copy_share_link():
        if not share_link_url:
            show_status("Сначала нажмите «Поделиться».")
            return
        try:
            await clipboard.set(share_link_url)
        except Exception:
            log.exception("Could not copy the share link")
            show_status("Не удалось скопировать ссылку. Выделите её в поле и скопируйте.")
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
                        "Ссылка для отправки (заглушка)",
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
                    ft.Button(
                        content="Открыть ссылку",
                        icon=ft.Icons.OPEN_IN_NEW,
                        url=url,
                    ),
                ],
            ),
        )
        page.update()
        show_status("Скопируйте ссылку или откройте её в браузере.")

    async def choose_file():
        nonlocal selected_file
        files = await picker.pick_files(
            dialog_title="Выберите файл",
            allow_multiple=False,
            with_data=True,
        )
        if not files:
            return
        selected_file = files[0]
        share_link_area.content = None
        share_link_area.update()
        log.info("Selected file: %s (%s bytes)", selected_file.name, selected_file.size)
        status_text.value = "Файл добавлен. Выберите, что сделать дальше."
        status_text.update()
        content_area.content = selected_content()
        content_area.update()

    async def run_file_action(action: str):
        if selected_file is None:
            show_status("Сначала выберите файл.")
            return
        file_bytes = selected_file.bytes or b""
        try:
            if action == "encrypt":
                result_bytes = encrypt_file(selected_file.path)
            elif action == "decrypt":
                result_bytes = decrypt_file(selected_file.path)
            else:
                result_url = share_file(file_bytes, selected_file.name, selected_file.path)
        except NotImplementedError:
            hook = {
                "encrypt": "encrypt_file()",
                "decrypt": "decrypt_file()",
                "share": "share_file()",
            }[action]
            show_status(f"Добавьте свою логику в {hook} в файле views/vault.py.")
            return
        except Exception:
            log.exception("File action failed: %s", action)
            show_status("Не удалось выполнить действие. Проверьте свою функцию.")
            return

        if action == "share":
            show_share_link(result_url)
            return

        if action in ("encrypt", "decrypt"):
            if not isinstance(result_bytes, bytes):
                show_status("Функция должна вернуть результат в виде bytes.")
                return
            output_name = (
                f"encrypted-{selected_file.name}"
                if action == "encrypt"
                else f"decrypted-{selected_file.name}"
            )
            saved_path = await picker.save_file(
                dialog_title="Сохранить результат",
                file_name=output_name,
                src_bytes=result_bytes,
            )
            if saved_path is None:
                show_status("Сохранение результата отменено.")
                return
            show_status(f"Результат сохранён: {output_name}")
            return

        show_status("Отправка выполнена вашей функцией.")

    def action_handler(action: str):
        async def handle():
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
                    style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=13, horizontal=22)),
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
                status_text,
                share_link_area,
            ],
        ),
    )

    header = ft.Container(
        padding=ft.Padding.symmetric(vertical=18, horizontal=30),
        content=ft.Row(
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
                set_secret_key_button,
                set_password_button,
            ],
        ),
    )

    return ft.Container(
        expand=True,
        gradient=ft.LinearGradient(
            colors=[ft.Colors.DEEP_PURPLE_900, ft.Colors.PURPLE_700, ft.Colors.PURPLE_500],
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