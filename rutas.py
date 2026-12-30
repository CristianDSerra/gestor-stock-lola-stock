import os
import shutil
import sys
from pathlib import Path

NOMBRE_APP = "GestorStock"
NOMBRE_VISIBLE = "Gestor de Stock - Lola Stock"
VERSION = "2.1.5"

EMPAQUETADO = bool(getattr(sys, "frozen", False))

if EMPAQUETADO:
    RECURSOS = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
else:
    RECURSOS = Path(__file__).resolve().parent


def _carpeta_datos_usuario() -> Path:
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / NOMBRE_APP


DIR_DATOS = _carpeta_datos_usuario() if EMPAQUETADO else RECURSOS

ASSETS = RECURSOS / "assets"
ESTILOS = RECURSOS / "styles.qss"
SCHEMA = RECURSOS / "schema.sql"
CONFIG = DIR_DATOS / "config.ini"
USUARIOS = DIR_DATOS / "data" / "usuarios.json"
SOLICITUDES = DIR_DATOS / "data" / "solicitudes.json"
BACKUPS = DIR_DATOS / "backups"
DATOS_LOCALES = DIR_DATOS / "data" / "datos_locales.json"
CONFIG_PLANTILLA = RECURSOS / "config.plantilla.ini"


def preparar_datos():
    DIR_DATOS.mkdir(parents=True, exist_ok=True)
    (DIR_DATOS / "data").mkdir(parents=True, exist_ok=True)
    BACKUPS.mkdir(parents=True, exist_ok=True)
    if not CONFIG.exists() and CONFIG_PLANTILLA.exists() and CONFIG_PLANTILLA != CONFIG:
        shutil.copyfile(CONFIG_PLANTILLA, CONFIG)
