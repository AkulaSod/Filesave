# import os

# import logging
# import flet as ft
# from dotenv import load_dotenv

# from views.vault import build_vault

# load_dotenv()

# LOG_LEVEL = logging.INFO
# logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
# logging.getLogger("app").setLevel(LOG_LEVEL)

# # Пароль для доступа к сейфу (в реальном приложении храните хеш)
# VAULT_PASSWORD = os.getenv("VAULT_PASSWORD")


# def build_password_page(page: ft.Page, on_success) -> ft.Control:
#     """Страница ввода пароля. При верном пароле вызывает on_success()."""

#     error_text = ft.Text(value="", color=ft.Colors.RED_300, size=13)

#     def try_unlock(e: ft.ControlEvent):
#         if password_field.value == VAULT_PASSWORD:
#             error_text.value = ""
#             on_success()
#         else:
#             error_text.value = "Неверный пароль"
#             password_field.value = ""
#             password_field.focus()
#             page.update()

#     password_field = ft.TextField(
#         label="Пароль",
#         password=True,
#         can_reveal_password=True,
#         width=300,
#         autofocus=True,
#         on_submit=try_unlock,
#     )

#     # В Flet 1.x используется ft.Button, а текст передаётся через content
#     unlock_button = ft.Button(
#         content="Открыть сейф",
#         icon=ft.Icons.LOCK_OPEN,
#         on_click=try_unlock,
#     )

#     return ft.Container(
#         expand=True,
#         alignment=ft.Alignment.CENTER,  # было ft.alignment.center
#         content=ft.Column(
#             alignment=ft.MainAxisAlignment.CENTER,
#             horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#             spacing=16,
#             controls=[
#                 # ft.Icon(
#                 #     name=ft.Icons.SHIELD_OUTLINED,
#                 #     size=72,
#                 #     color=ft.Colors.WHITE,
#                 # ),
#                 ft.Text(
#                     value="Файлосейф",
#                     size=28,
#                     weight=ft.FontWeight.BOLD,
#                     color=ft.Colors.WHITE,
#                 ),
#                 ft.Text(
#                     value="Введите пароль для доступа",
#                     size=14,
#                     color=ft.Colors.WHITE,
#                 ),
#                 password_field,
#                 error_text,
#                 unlock_button,
#             ],
#         ),
#     )


# def main(page: ft.Page):
#     page.title = "Файлосейф"
#     page.padding = 0
#     page.bgcolor = ft.Colors.DEEP_PURPLE_900

#     def show_vault():
#         page.controls.clear()
#         page.add(build_vault(page))
#         page.update()

#     page.add(build_password_page(page, on_success=show_vault))


# ft.run(main)

import logging
import flet as ft

from views.vault import build_vault
from views.env import get_vault_password

LOG_LEVEL = logging.INFO
logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("app").setLevel(LOG_LEVEL)


def build_password_page(page: ft.Page, on_success) -> ft.Control:
    error_text = ft.Text(value="", color=ft.Colors.RED_300, size=13)

    def try_unlock(e: ft.ControlEvent):
        if password_field.value == get_vault_password():
            error_text.value = ""
            on_success()
        else:
            error_text.value = "Неверный пароль"
            password_field.value = ""
            password_field.focus()
            page.update()

    password_field = ft.TextField(
        label="Пароль",
        password=True,
        can_reveal_password=True,
        width=300,
        autofocus=True,
        on_submit=try_unlock,
    )

    unlock_button = ft.Button(
        content="Открыть сейф",
        icon=ft.Icons.LOCK_OPEN,
        on_click=try_unlock,
    )

    return ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=16,
            controls=[
                ft.Text(
                    value="Файлосейф",
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.WHITE,
                ),
                ft.Text(
                    value="Введите пароль для доступа",
                    size=14,
                    color=ft.Colors.WHITE,
                ),
                password_field,
                error_text,
                unlock_button,
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Файлосейф"
    page.padding = 0
    page.bgcolor = ft.Colors.DEEP_PURPLE_900

    def show_vault():
        page.controls.clear()
        page.add(build_vault(page))
        page.update()

    page.add(build_password_page(page, on_success=show_vault))


ft.run(main)