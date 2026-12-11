import time
import logging
import flet as ft

from views.vault import build_vault
from views.env import (
    is_vault_initialized,
    setup_master_password,
    verify_and_unlock,
    VaultSecurityError,
)

LOG_LEVEL = logging.INFO
logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("app")
logger.setLevel(LOG_LEVEL)


def build_auth_page(page: ft.Page, on_success) -> ft.Control:
    is_setup_mode = not is_vault_initialized()
    error_text = ft.Text(value="", color=ft.Colors.RED_300, size=13)

    state = {"attempts": 0, "locked_until": 0.0}

    password_field = ft.TextField(
        label="Мастер-пароль (мин. 10 символов)" if is_setup_mode else "Мастер-пароль",
        password=True,
        can_reveal_password=True,
        width=320,
        autofocus=True,
    )

    confirm_field = ft.TextField(
        label="Повторите мастер-пароль",
        password=True,
        can_reveal_password=True,
        width=320,
        visible=is_setup_mode,
    )

    def handle_submit(e: ft.ControlEvent):
        now = time.monotonic()
        if now < state["locked_until"]:
            wait_sec = int(state["locked_until"] - now) + 1
            error_text.value = f"Слишком много попыток. Подождите {wait_sec} сек."
            page.update()
            return

        entered = password_field.value or ""
        error_text.value = ""

        try:
            if is_setup_mode:
                if entered != (confirm_field.value or ""):
                    error_text.value = "Пароли не совпадают"
                else:
                    master_key = setup_master_password(entered)
                    password_field.value = ""
                    confirm_field.value = ""
                    on_success(master_key)
                    return
            else:
                master_key = verify_and_unlock(entered)
                password_field.value = ""
                on_success(master_key)
                return

        except ValueError as val_err:
            error_text.value = str(val_err)
        except PermissionError:
            state["attempts"] += 1
            if state["attempts"] >= 3:
                state["locked_until"] = time.monotonic() + 15
                state["attempts"] = 0
                error_text.value = "Неверный пароль. Ввод заблокирован на 15 секунд."
            else:
                left = 3 - state["attempts"]
                error_text.value = f"Неверный пароль. Осталось попыток: {left}"
        except VaultSecurityError as sec_err:
            logger.error("Критическая ошибка безопасности: %s", sec_err)
            error_text.value = str(sec_err)

        password_field.value = ""
        confirm_field.value = ""
        password_field.focus()
        page.update()

    password_field.on_submit = handle_submit
    confirm_field.on_submit = handle_submit

    action_button = ft.Button(
        content="Создать сейф" if is_setup_mode else "Разблокировать",
        icon=ft.Icons.SHIELD if is_setup_mode else ft.Icons.LOCK_OPEN,
        on_click=handle_submit,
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
                    value="Внимание: при утере мастер-пароля восстановить файлы невозможно"
                    if is_setup_mode
                    else "Введите мастер-пароль для расшифровки",
                    size=13,
                    color=ft.Colors.AMBER_200 if is_setup_mode else ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                ),
                password_field,
                confirm_field,
                error_text,
                action_button,
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Файлосейф"
    page.padding = 0
    page.bgcolor = ft.Colors.DEEP_PURPLE_900

    def show_vault(master_key: bytes):
        page.controls.clear()
        page.add(build_vault(page, master_key))
        page.update()

    page.add(build_auth_page(page, on_success=show_vault))


ft.run(main)
