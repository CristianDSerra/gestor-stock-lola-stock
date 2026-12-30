import sys
import tempfile
from pathlib import Path

from rutas import ASSETS, CONFIG, CONFIG_PLANTILLA, DIR_DATOS, EMPAQUETADO, ESTILOS, SCHEMA, VERSION

ICONOS = ["icono_app.png", "lola_stock.png", "gestor_de_stock.png", "ojo_abierto.png", "ojo_cerrado.png",
          "btn_agregar.png", "btn_modificar.png", "btn_eliminar.png", "tab_productos.png", "tab_proveedores.png",
          "tab_resumen.png", "menu_usuario.png", "menu_info.png", "menu_cerrar_sesion.png", "menu_salir.png",
          "alerta_confirmar.png", "flecha_arriba.png", "flecha_abajo.png"]


def ejecutar() -> int:
    lineas, fallas = [], []

    def ok(texto):
        lineas.append(f"OK    {texto}")

    def mal(texto):
        lineas.append(f"FALLA {texto}"); fallas.append(texto)

    def comprobar(condicion, texto):
        (ok if condicion else mal)(texto)

    lineas.append(f"Gestión de Stock v{VERSION} - {'instalado' if EMPAQUETADO else 'desarrollo'} - Python {sys.version.split()[0]}")
    lineas.append(f"Carpeta de datos: {DIR_DATOS}")

    faltan = [n for n in ICONOS if not (ASSETS / n).exists()]
    comprobar(not faltan, "íconos presentes" if not faltan else f"faltan íconos: {faltan}")
    comprobar(ESTILOS.exists(), "styles.qss presente")
    comprobar((ASSETS / "manual_usuario.pdf").exists(), "manual de usuario (PDF) presente")
    try:
        from PySide6.QtPdfWidgets import QPdfView
        ok("visor de PDF disponible")
    except Exception as e:
        mal(f"visor de PDF no disponible: {e}")
    comprobar(SCHEMA.exists(), "schema.sql presente")
    comprobar(CONFIG_PLANTILLA.exists(), "plantilla de config.ini presente")
    comprobar(CONFIG.exists(), f"config.ini del usuario presente ({CONFIG})")

    try:
        prueba = DIR_DATOS / "data" / "_prueba.tmp"
        prueba.write_text("ok", encoding="utf-8")
        comprobar(prueba.read_text(encoding="utf-8") == "ok", "carpeta de datos escribible")
        prueba.unlink()
    except OSError as e:
        mal(f"no se puede escribir en la carpeta de datos: {e}")

    try:
        import psycopg2
        ok(f"psycopg2 {psycopg2.__version__.split()[0]} (conexión a PostgreSQL disponible)")
    except Exception as e:
        mal(f"psycopg2 no se pudo cargar: {e}")

    try:
        from usuarios import GestorUsuarios
        g = GestorUsuarios(Path(tempfile.mkdtemp()) / "u.json")
        comprobar(g.crear_admin_predeterminado() and g.iniciar_sesion("admin", "root")
                  and not g.iniciar_sesion("admin", "x"), "admin predeterminado y contraseñas (hash) funcionan")
        g.solicitar_cuenta("prueba@ejemplo.com", "prueba", "clave-de-prueba")
        comprobar(g.listar_solicitudes()[0][0] == "prueba@ejemplo.com", "solicitudes de cuenta funcionan")
    except Exception as e:
        mal(f"usuarios: {e}")

    try:
        from datos_demo import productos_demo, proveedores_demo
        from repositorio import RepoMemoria
        from ui.formularios import ProductoDialog
        from ui.lobby import LobbyWindow
        from ui.main_window import MainWindow
        repo = RepoMemoria(productos_demo(), proveedores_demo())
        LobbyWindow()
        v = MainWindow("diagnostico", True)
        v.cargar_datos(repo.listar_productos(), repo.listar_proveedores())
        ProductoDialog(repo)
        ok("ventanas (lobby, principal, formularios) se construyen")
        comprobar(all(not a.icon().isNull() for a in v.menuBar().actions()[1].menu().actions() if a.text()),
                  "íconos de menús cargados")
    except Exception as e:
        mal(f"ventanas: {type(e).__name__}: {e}")

    lineas.append("RESULTADO: " + ("TODO BIEN" if not fallas else f"{len(fallas)} problema(s)"))
    informe = "\n".join(lineas)
    try:
        (DIR_DATOS / "verificacion.txt").write_text(informe + "\n", encoding="utf-8")
    except OSError:
        pass
    print(informe)
    return 0 if not fallas else 1
