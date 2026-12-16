"""Interfaz gráfica de AceManager (Flet)."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import flet as ft

from src.services import engine_service as service


def main(page: ft.Page) -> None:
    page.title = "AceManager"
    page.theme = page.dark_theme = ft.Theme(color_scheme_seed="#E8590C")
    page.window.width, page.window.height = 880, 640

    status = ft.Text(size=40, weight=ft.FontWeight.BOLD)
    log = ft.ListView(expand=True, auto_scroll=True, spacing=4)
    progress = ft.ProgressBar(visible=False)
    buttons: list[ft.Control] = []

    def refresh() -> None:
        running = service.is_running()
        status.value = "Motor en ejecución" if running else "Motor detenido"
        status.color = ft.Colors.GREEN if running else ft.Colors.OUTLINE

    def reload_config() -> None:
        nonlocal loaded
        current = service.read_config()
        if current != loaded:
            loaded = current
            domain_field.value, list_field.value = current

    def set_busy(busy: bool) -> None:
        progress.visible = busy
        for control in buttons:
            control.disabled = busy
        page.update()

    def button(text: str, action, *fields, show_failure: bool = True, kind=ft.FilledButton):
        async def on_click(_):
            set_busy(True)
            try:
                values = [field if isinstance(field, str) else field.value or "" for field in fields]
                ok, output = await asyncio.to_thread(service.run_captured, action, *values)
                if output:
                    log.controls.append(ft.Text(output, selectable=True))
                    del log.controls[:-200]
                refresh()
                reload_config()
                if ok is False and show_failure:
                    message = output.splitlines()[-1] if output else "La operación falló"
                    page.show_dialog(ft.SnackBar(ft.Text(message)))
                elif action is service.is_running:
                    log.controls.append(ft.Text("Estado consultado: motor en ejecución" if ok else "Estado consultado: motor detenido"))
            finally:
                set_busy(False)

        control = kind(content=text, on_click=on_click)
        buttons.append(control)
        return control

    loaded = service.read_config()
    domain, name = loaded
    url_field = ft.TextField(label="URL completa de la lista")
    ace_id = ft.TextField(label="ID o URL de Ace Stream")
    domain_field = ft.TextField(label="Dominio", value=domain)
    list_field = ft.TextField(label="Nombre o URL de la lista", value=name)

    views = [
        [
            status,
            ft.Row([
                button("Iniciar", service.start),
                button("Detener", service.stop, kind=ft.OutlinedButton),
                button("Comprobar", service.is_running, show_failure=False, kind=ft.TextButton),
            ], wrap=True),
            ft.Divider(),
            ace_id,
            button("Reproducir con VLC", service.play, ace_id),
        ],
        [
            ft.Text("Lista configurada", size=24),
            button("Abrir lista", service.open_list),
        ],
        [
            ft.Text("Configuración", size=24),
            domain_field,
            list_field,
            button("Guardar cambios", service.save_config, domain_field, list_field),
            ft.Divider(),
            ft.Text("Reparar configuración", size=20),
            ft.Row([
                button(f"Usar {item}", service.use_list, item, kind=ft.OutlinedButton)
                for item in service.KNOWN_LISTS
            ], wrap=True),
            url_field,
            button("Aplicar URL", service.apply_url, url_field),
        ],
    ]
    content = ft.Column(views[0], spacing=16, scroll=ft.ScrollMode.AUTO, expand=2)

    def navigate(event) -> None:
        content.controls = views[event.control.selected_index]
        page.update()

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        on_change=navigate,
        destinations=[
            ft.NavigationRailDestination(icon=ft.Icons.HOME, label="Inicio"),
            ft.NavigationRailDestination(icon=ft.Icons.LIST, label="Listas"),
            ft.NavigationRailDestination(icon=ft.Icons.SETTINGS, label="Ajustes"),
        ],
    )

    refresh()
    page.add(ft.Row([
        rail,
        ft.VerticalDivider(width=1),
        ft.Column([progress, content, ft.Text("Registro de actividad"), log], expand=True, spacing=16),
    ], expand=True))


if __name__ == "__main__":
    ft.run(main)
