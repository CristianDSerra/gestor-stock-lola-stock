import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from modelos import Producto, Proveedor
from repositorio import ErrorDatos
from rutas import BACKUPS

FORMATO = 1
MAX_AUTOMATICOS = 30
MOTIVOS = {"manual": "Manual", "automatico": "Automático", "previo": "Previo a restaurar"}
_PATRON = re.compile(r"^backup_\d{8}_\d{6}(_\d+)?_(manual|automatico|previo)\.json$")


@dataclass
class InfoBackup:
    ruta: Path
    fecha: datetime
    motivo: str
    usuario: str
    n_productos: int
    n_proveedores: int

    @property
    def motivo_texto(self):
        return MOTIVOS.get(self.motivo, self.motivo)


def _a_dict_producto(p: Producto):
    return {"id": p.id, "nombre": p.nombre, "cantidad": p.cantidad, "alerta": p.alerta, "precio": p.precio,
            "proveedor_id": p.proveedor_id, "ultima_reposicion": p.ultima_reposicion.isoformat()}


def crear_backup(repo, motivo="manual", usuario="", carpeta=None) -> Path:
    carpeta = Path(carpeta or BACKUPS)
    carpeta.mkdir(parents=True, exist_ok=True)
    productos, proveedores = repo.listar_productos(), repo.listar_proveedores()
    ahora = datetime.now()
    contenido = {
        "formato": FORMATO,
        "fecha": ahora.isoformat(timespec="seconds"),
        "motivo": motivo,
        "usuario": usuario,
        "proveedores": [vars(p).copy() for p in proveedores],
        "productos": [_a_dict_producto(p) for p in productos],
    }
    base = f"backup_{ahora:%Y%m%d_%H%M%S}"
    ruta, n = carpeta / f"{base}_{motivo}.json", 1
    while ruta.exists():
        ruta = carpeta / f"{base}_{n}_{motivo}.json"; n += 1
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(contenido, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(ruta)
    return ruta


def _leer_json(ruta: Path) -> dict:
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        if datos.get("formato") != FORMATO or "productos" not in datos or "proveedores" not in datos:
            raise ValueError
        return datos
    except (OSError, ValueError, AttributeError):
        raise ErrorDatos(f"El archivo de backup «{Path(ruta).name}» está dañado o no es válido.")


def listar_backups(carpeta=None):
    carpeta = Path(carpeta or BACKUPS)
    if not carpeta.exists():
        return []
    lista = []
    for ruta in carpeta.iterdir():
        if not _PATRON.match(ruta.name):
            continue
        try:
            d = _leer_json(ruta)
            lista.append(InfoBackup(ruta, datetime.fromisoformat(d["fecha"]), d.get("motivo", "manual"),
                                    d.get("usuario", ""), len(d["productos"]), len(d["proveedores"])))
        except (ErrorDatos, ValueError):
            continue
    return sorted(lista, key=lambda i: i.fecha, reverse=True)


def leer_backup(ruta):
    d = _leer_json(ruta)
    try:
        proveedores = [Proveedor(**p) for p in d["proveedores"]]
        nombres = {p.id: p.nombre for p in proveedores}
        productos = [Producto(id=p["id"], nombre=p["nombre"], cantidad=p["cantidad"], alerta=p["alerta"],
                              precio=p["precio"], proveedor_id=p["proveedor_id"],
                              proveedor=nombres.get(p["proveedor_id"], ""),
                              ultima_reposicion=date.fromisoformat(p["ultima_reposicion"]))
                     for p in d["productos"]]
    except (TypeError, KeyError, ValueError):
        raise ErrorDatos(f"El archivo de backup «{Path(ruta).name}» está dañado o no es válido.")
    return productos, proveedores


def restaurar_backup(repo, ruta, usuario="", carpeta=None) -> Path:
    productos, proveedores = leer_backup(ruta)
    previo = crear_backup(repo, "previo", usuario, carpeta)
    repo.reemplazar_datos(productos, proveedores)
    return previo


def backup_diario(repo, usuario="", carpeta=None):
    if not (repo.listar_productos() or repo.listar_proveedores()):
        return None
    hoy = date.today()
    if any(i.fecha.date() == hoy and i.motivo == "automatico" for i in listar_backups(carpeta)):
        return None
    ruta = crear_backup(repo, "automatico", usuario, carpeta)
    for viejo in [i for i in listar_backups(carpeta) if i.motivo == "automatico"][MAX_AUTOMATICOS:]:
        viejo.ruta.unlink(missing_ok=True)
    return ruta
