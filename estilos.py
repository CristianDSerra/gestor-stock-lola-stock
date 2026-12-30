from PySide6.QtGui import QColor

from rutas import ASSETS, ESTILOS

TEXTO = "#000000"
FONDO = "#f5f5f4"
TONO_PRODUCTOS = "#f5f5f4"
TONO_PROVEEDORES = "#f5f5f4"
TONO_RESUMEN = "#f5f5f4"

TONOS = {
    "productos": TONO_PRODUCTOS,
    "proveedores": TONO_PROVEEDORES,
    "resumen": TONO_RESUMEN,
}


def oscurecer(color: str, porcentaje: int = 108) -> str:
    return QColor(color).darker(porcentaje).name()


def cargar_estilos() -> str:
    texto = ESTILOS.read_text(encoding="utf-8")
    reemplazos = {
        "{ASSETS}": ASSETS.as_posix(),
        "@TEXTO@": TEXTO,
        "@FONDO@": FONDO,
        "@FONDO_OSC@": oscurecer(FONDO, 110),
        "@PRODUCTOS@": TONO_PRODUCTOS, "@PRODUCTOS_OSC@": oscurecer(TONO_PRODUCTOS, 115),
        "@PROVEEDORES@": TONO_PROVEEDORES, "@PROVEEDORES_OSC@": oscurecer(TONO_PROVEEDORES, 115),
        "@RESUMEN@": TONO_RESUMEN, "@RESUMEN_OSC@": oscurecer(TONO_RESUMEN, 115),
    }
    for marca, valor in reemplazos.items():
        texto = texto.replace(marca, valor)
    return texto
