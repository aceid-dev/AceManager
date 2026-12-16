# Guía de Build (Python + PyInstaller + Flet)

Esta guía explica cómo generar los ejecutables de consola y la aplicación gráfica:

- `AceManager.exe` (consola)
- `AceManagerGUI.exe` (interfaz Flet)
- `ListaAceStream.exe`
- `Installer.exe`
- `Fix.exe`
- `AceManager.zip`
- `AceManagerGUI.zip`

Los ejecutables son autocontenidos y no requieren una instalación de Python en el equipo final.

## Requisitos

- Windows 10/11
- Python 3.10 o superior
- Conexión a Internet durante la primera compilación para instalar dependencias

El script crea automáticamente `.venv-build` e instala dependencias desde `requirements-build.txt`, que incluye las dependencias de Flet.

## Instalación manual (opcional)

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
```

## Ejecutar la GUI desde código fuente

```bash
python -m pip install -r requirements-gui.txt
python src/gui/app.py
```

La GUI convive con el menú de consola. El punto de entrada tradicional sigue siendo `src/main.py`.

## Build completo

Desde la raíz del repositorio:

```bash
python scripts/build/build.py
```

El build completo compila los cinco objetivos y genera los paquetes ZIP correspondientes.

## Compilar objetivos concretos

```bash
# Solo la aplicación gráfica
python scripts/build/build.py --targets AceManagerGUI

# Aplicaciones de consola y GUI, sin ZIP
python scripts/build/build.py --targets AceManager AceManagerGUI --skip-package

# Build completo con versión explícita
python scripts/build/build.py --app-version 1.2.3
```

Los objetivos disponibles son `AceManager`, `AceManagerGUI`, `ListaAceStream`, `Installer` y `Fix`. El argumento de versión acepta SemVer (`A.B.C`) o cuatro componentes numéricos (`A.B.C.D`); los sufijos prerelease se conservan en los metadatos de texto y se convierten a `.0` en la versión numérica del recurso PE de Windows.

## Configuración y datos de usuario

La GUI, el editor Fix y el lanzador de listas comparten el mismo resolvedor de `config.ini`. En modo ejecutable se prioriza el archivo contiguo al EXE; desde código fuente se prioriza el archivo de la raíz del repositorio. Como alternativas se consideran las ubicaciones de configuración de AceStream bajo `%APPDATA%`.

Si `lista` contiene una URL HTTP(S) absoluta, `dominio` puede permanecer vacío. Para nombres de lista relativos sí se necesita un dominio HTTP(S).

## Artefactos de distribución

- `AceManager.zip`: paquete principal con las herramientas tradicionales y `AceManagerGUI.exe`.
- `AceManagerGUI.zip`: paquete ligero que contiene la GUI y `config.ini`.
- `Installer.exe`: instalador independiente.

La GUI todavía no se integra en el instalador tradicional; se distribuye también como ejecutable dentro de ambos ZIP.

## CI/CD y release

- Workflow: `.github/workflows/build-exe.yml`
- Herramienta de build: `scripts/build/build.py`
- Configuración de objetivos: `scripts/build/config.py`
- Semantic Release: `.releaserc.json`

El push a `python` genera releases estables. El push a `feat/fleet-gui` genera versiones prerelease con canal `rc` (por ejemplo, `1.0.0-rc.1`). Ambos flujos ejecutan tests, compilan en Windows, actualizan `CHANGELOG.md` y adjuntan los ZIP y el instalador al GitHub Release. Los commits de changelog llevan `[skip ci]` para evitar ejecuciones recursivas.

Consulta también [INSTALLER.md](INSTALLER.md) y [FIXCONFIG.md](FIXCONFIG.md).
