"""Puente entre la GUI y los módulos existentes de AceManager."""
from __future__ import annotations

import io
import re
import threading
from contextlib import redirect_stderr, redirect_stdout
from urllib.parse import unquote, urlparse

from scripts import fix
from src.config import resolve_config_file
from src.functions import is_process_running, lista_acestream
from src.player import extract_ace_stream_id, start_player
from src.start_ace_engine import start_ace_engine
from src.stop_ace_engine import stop_ace_engine

ANSI = re.compile(r"\x1b\[[0-9;]*m")
_ACTION_LOCK = threading.RLock()


def run_captured(action, *args) -> tuple[object, str]:
    """Ejecuta una acción de forma serializada y captura su salida.

    redirect_stdout/stderr actúan sobre flujos globales; el bloqueo evita que
    dos eventos de la GUI mezclen la salida o restauren los flujos incorrectos.
    """
    buffer = io.StringIO()
    result = False
    with _ACTION_LOCK:
        with redirect_stdout(buffer), redirect_stderr(buffer):
            try:
                result = action(*args)
            except (Exception, SystemExit) as error:
                print(f"[ERROR] {error}")
    return result, ANSI.sub("", buffer.getvalue()).strip()


def is_running() -> bool:
    return is_process_running("ace_engine")


def start() -> bool:
    return bool(start_ace_engine())


def stop() -> bool:
    stop_ace_engine()
    return not is_running()


def play(value: str) -> bool:
    # Se valida antes: start_player cierra VLC incluso si el ID no es válido.
    ace_id = extract_ace_stream_id(value) or unquote(value.strip())
    if not re.fullmatch(r"[a-zA-Z0-9]{40}", ace_id):
        print("[AVISO] El ID debe tener 40 caracteres alfanuméricos")
        return False

    if not is_running() and not start_ace_engine():
        print("[ERROR] Ace Engine no pudo iniciarse; no se abrirá VLC.")
        return False
    if not is_running():
        print("[ERROR] Ace Engine no está disponible; no se abrirá VLC.")
        return False
    return bool(start_player(ace_id, prompt_if_missing=False))


def open_list() -> bool:
    # lista_acestream.main inicia y comprueba el motor antes de abrir VLC.
    return lista_acestream.main() == 0


KNOWN_LISTS = tuple(fix.LISTS)


def config_path():
    """Ruta única compartida por edición y apertura de listas."""
    return resolve_config_file()


def _sync_fix_config_path():
    path = config_path()
    fix.CONFIG_FILE = path
    return path


def apply_url(url: str) -> bool:
    try:
        domain, name = fix.split_list_url(url.strip())
    except ValueError as error:
        print(f"[AVISO] {error}")
        return False
    return save_config(domain, name)


def use_list(name: str) -> bool:
    path = _sync_fix_config_path()
    if not path.exists():
        print(f"[ERROR] No existe {path}")
        return False
    fix.update_ini_key("lista", name)
    return True


def read_config() -> tuple[str, str]:
    path = _sync_fix_config_path()
    if not path.exists():
        return "", ""
    config = lista_acestream.parse_ini_config(path)
    return config.get("dominio", ""), config.get("lista", "")


def save_config(domain: str, name: str) -> bool:
    domain, name = domain.strip(), name.strip()
    if not name:
        print("[AVISO] Indica el nombre o la URL de la lista")
        return False

    parsed_name = urlparse(name)
    absolute_list_url = (
        parsed_name.scheme.lower() in {"http", "https"} and bool(parsed_name.netloc)
    )
    if not absolute_list_url:
        parsed_domain = urlparse(domain)
        if parsed_domain.scheme.lower() not in {"http", "https"} or not parsed_domain.netloc:
            print("[AVISO] Indica un dominio http(s) para una lista relativa")
            return False
    elif domain:
        parsed_domain = urlparse(domain)
        if parsed_domain.scheme.lower() not in {"http", "https"} or not parsed_domain.netloc:
            print("[AVISO] El dominio debe ser una URL http(s) válida")
            return False

    if not (domain + name).isascii():
        print("[AVISO] La configuración solo admite caracteres ASCII")
        return False

    path = _sync_fix_config_path()
    if not path.exists():
        print(f"[ERROR] No existe {path}")
        return False

    # Ambos valores se escriben en el mismo archivo que lee el lanzador.
    fix.update_ini_key("dominio", domain)
    fix.update_ini_key("lista", name)
    return True
