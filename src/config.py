"""Resolución compartida de la configuración de AceManager."""
from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def resolve_config_file() -> Path:
    """Devuelve la ruta canónica de config.ini para GUI, CLI y ejecutables.

    Prioridad: junto al ejecutable (modo frozen), raíz del proyecto y
    ubicaciones de usuario de AceStream. En código fuente se prioriza el
    config.ini del repositorio para evitar que cada módulo elija uno distinto.
    """
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "config.ini")
    else:
        candidates.append(PROJECT_ROOT / "config.ini")

    appdata = os.environ.get("APPDATA")
    if appdata:
        appdata_path = Path(appdata) / "ACEStream"
        candidates.extend([
            appdata_path / "config.ini",
            appdata_path / "manager" / "config.ini",
        ])

    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]
