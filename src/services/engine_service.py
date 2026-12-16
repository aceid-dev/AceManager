"""Puente entre la GUI y los módulos existentes de AceManager."""
from __future__ import annotations

import io
import re
from contextlib import redirect_stderr, redirect_stdout
from urllib.parse import unquote, urlparse

from scripts import fix
from src.functions import is_process_running, lista_acestream
from src.player import extract_ace_stream_id, start_player
from src.start_ace_engine import start_ace_engine
from src.stop_ace_engine import stop_ace_engine

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def run_captured(action, *args) -> tuple[object, str]:
    """Ejecuta una acción y devuelve (resultado, mensajes). No admite llamadas simultáneas."""
    buffer = io.StringIO()
    result = False
    with redirect_stdout(buffer), redirect_stderr(buffer):
        try:
            result = action(*args)
        except (Exception, SystemExit) as error:
            print(f"[ERROR] {error}")
    return result, ANSI.sub("", buffer.getvalue()).strip()


def is_running() -> bool:
    return is_process_running("ace_engine")


def start() -> bool:
    return start_ace_engine()


def stop() -> bool:
    stop_ace_engine()
    return not is_running()


def play(value: str) -> bool:
    # Se valida antes: start_player cierra VLC incluso si el ID no es válido.
    ace_id = extract_ace_stream_id(value) or unquote(value.strip())
    if not re.fullmatch(r"[a-zA-Z0-9]{40}", ace_id):
        print("[AVISO] El ID debe tener 40 caracteres alfanuméricos")
        return False
    return start_player(ace_id, prompt_if_missing=False)


def open_list() -> bool:
    return lista_acestream.main() == 0


KNOWN_LISTS = tuple(fix.LISTS)


def apply_url(url: str) -> bool:
    try:
        domain, name = fix.split_list_url(url.strip())
    except ValueError as error:
        print(f"[AVISO] {error}")
        return False
    return save_config(domain, name)


def use_list(name: str) -> bool:
    if not fix.CONFIG_FILE.exists():
        print(f"[ERROR] No existe {fix.CONFIG_FILE}")
        return False
    fix.update_ini_key("lista", name)
    return True


def read_config() -> tuple[str, str]:
    if not fix.CONFIG_FILE.exists():
        return "", ""
    config = lista_acestream.parse_ini_config(fix.CONFIG_FILE)
    return config.get("dominio", ""), config.get("lista", "")


def save_config(domain: str, name: str) -> bool:
    domain, name = domain.strip(), name.strip()
    url = urlparse(domain)
    if url.scheme not in {"http", "https"} or not url.netloc or not name:
        print("[AVISO] Indica un dominio http(s) y el nombre o URL de la lista")
        return False
    if not (domain + name).isascii():
        print("[AVISO] La configuración solo admite caracteres ASCII")
        return False
    if not fix.CONFIG_FILE.exists():
        print(f"[ERROR] No existe {fix.CONFIG_FILE}")
        return False
    fix.update_ini_key("dominio", domain)
    fix.update_ini_key("lista", name)
    return True
