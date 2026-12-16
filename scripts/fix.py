from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.config import resolve_config_file
from src.functions import clear_screen, log_error, log_info, log_step, log_success, log_warning


def write_log_error(message: str) -> None:
    log_error(message)


def write_log_warning(message: str) -> None:
    log_warning(message)


def write_log_info(message: str) -> None:
    log_info(message)


def write_log_success(message: str) -> None:
    log_success(message)


LISTS = ["lista_acestream", "lista_Icastresana", "lista_ramses"]
CONFIG_FILE = resolve_config_file()


def read_config_text() -> str:
    return CONFIG_FILE.read_text(encoding="utf-8", errors="ignore")


def get_current_list_value() -> str | None:
    content = read_config_text()
    match = re.search(r"^\s*lista\s*=\s*(.+)", content, flags=re.MULTILINE)
    return match.group(1).strip() if match and match.group(1).strip() else None


def resolve_known_list(value: str | None) -> str | None:
    if not value:
        return None
    return next((item for item in LISTS if item.casefold() == value.casefold()), None)


def build_available_list_changes() -> tuple[str | None, dict[str, str]]:
    current_list = get_current_list_value()
    source = resolve_known_list(current_list)
    if not source:
        return current_list, {}
    destinations = [item for item in LISTS if item != source]
    return source, {str(index): item for index, item in enumerate(destinations, start=1)}


def show_current_config() -> None:
    if not CONFIG_FILE.exists():
        write_log_error(f"Archivo NO ENCONTRADO: {CONFIG_FILE}")
        return
    content = read_config_text()
    domain_match = re.search(r"^\s*dominio\s*=\s*(.*)", content, flags=re.MULTILINE)
    current_list = get_current_list_value()
    if domain_match:
        write_log_info(f"Dominio actual: {domain_match.group(1).strip()}")
    else:
        write_log_warning("No se encontró clave 'dominio'.")
    if current_list:
        write_log_info(f"Lista actual:   {current_list}")
    else:
        write_log_warning("No se encontró clave 'lista'.")


def update_ini_key(key: str, value: str) -> None:
    content = read_config_text()
    pattern = re.compile(rf"^\s*{re.escape(key)}\s*=.*$", flags=re.MULTILINE)
    replacement = f"{key} = {value}"
    if pattern.search(content):
        new_content = pattern.sub(lambda _: replacement, content, count=1)
    else:
        new_content = content.rstrip() + f"\n{replacement}\n"
        write_log_warning(f"Clave '{key}' no existía. Se ha añadido al final.")
    if content != new_content:
        CONFIG_FILE.write_text(new_content, encoding="ascii", errors="ignore")
        write_log_success(f"Actualizado: {key} = {value}")


def set_list_change(destination: str) -> None:
    update_ini_key("lista", destination)
    input("\nPulsa Enter para continuar...")


def split_list_url(url: str) -> tuple[str, str]:
    """Separa una URL de lista en (dominio, nombre de archivo)."""
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise ValueError("La URL debe empezar por http:// o https:// e incluir un servidor")
    _, _, file_name = parsed.path.rpartition("/")
    if not file_name.strip():
        raise ValueError("La URL no termina con un nombre de archivo válido.")
    directory = "/".join(part for part in parsed.path.rpartition("/")[0].split("/") if part)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    domain = f"{base_url}/{directory}" if directory else base_url
    if parsed.query:
        file_name = f"{file_name}?{parsed.query}"
    return domain, file_name.strip()


def set_replacement_automatic() -> None:
    while True:
        raw_value = input("\nIntroduce la URL completa de la lista (ej: https://servidor.com/ruta/lista.m3u): ").strip()
        if not raw_value:
            write_log_error("No puedes dejarlo vacío.")
            continue
        try:
            base_url, file_name = split_list_url(raw_value)
        except ValueError as error:
            write_log_error(str(error))
            continue
        update_ini_key("dominio", base_url)
        update_ini_key("lista", file_name)
        print()
        write_log_success("URL aplicada correctamente.")
        write_log_info(f"   dominio = {base_url}")
        write_log_info(f"   lista   = {file_name}")
        input("\nPulsa Enter para continuar...")
        return


def show_menu() -> dict[str, str]:
    clear_screen()
    show_current_config()
    print()
    log_step("Cambiar lista de canales")
    print("-----------------------------------")
    source, available_changes = build_available_list_changes()
    if available_changes:
        for option, destination in available_changes.items():
            print(f"{option}. '{source}' -> '{destination}'")
    elif source:
        write_log_warning(f"No hay cambios rápidos disponibles para '{source}'.")
    else:
        write_log_warning("No hay cambios rápidos disponibles para la lista actual.")
        write_log_info("Usa la opción 7 para introducir una URL completa.")
    print("\n7. Introducir nueva URL completa\n0. Salir")
    print("-----------------------------------")
    return available_changes


def invoke_choice_handler(choice: str, available_changes: dict[str, str]) -> bool:
    destination = available_changes.get(choice)
    if destination:
        set_list_change(destination)
        return True
    if choice == "7":
        set_replacement_automatic()
        return True
    if choice == "0":
        write_log_info("Saliendo...")
        return False
    write_log_warning("Opción inválida.")
    input("Pulsa Enter para continuar...")
    return True


def main() -> int:
    if not CONFIG_FILE.exists():
        write_log_error(f"El archivo '{CONFIG_FILE}' no existe.")
        input("Pulsa Enter para salir...")
        return 1
    keep_running = True
    while keep_running:
        available_changes = show_menu()
        choice = input("\nElige una opción: ").strip()
        keep_running = invoke_choice_handler(choice, available_changes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
