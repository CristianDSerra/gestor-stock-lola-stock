import configparser
import json
import re
from dataclasses import replace
from datetime import date
from pathlib import Path

from modelos import Producto, Proveedor

from rutas import CONFIG, DATOS_LOCALES


class ErrorDatos(Exception):

    def __init__(self, mensaje, campo=None):
        super().__init__(mensaje)
        self.campo = campo


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_TELEFONO = re.compile(r"^[0-9 +\-()]+$")


class RepositorioBase:
    modo_texto = ""

    def listar_productos(self): raise NotImplementedError
    def listar_proveedores(self): raise NotImplementedError
    def _insertar_producto(self, p): raise NotImplementedError
    def _actualizar_producto(self, p): raise NotImplementedError
    def _insertar_proveedor(self, p): raise NotImplementedError
    def _actualizar_proveedor(self, p): raise NotImplementedError
    def _borrar_producto(self, id_): raise NotImplementedError
    def _borrar_proveedor(self, id_): raise NotImplementedError

    def obtener_producto(self, id_):
        return next((p for p in self.listar_productos() if p.id == id_), None)

    def obtener_proveedor(self, id_):
        return next((p for p in self.listar_proveedores() if p.id == id_), None)

    def siguiente_id_producto(self):
        return max((p.id for p in self.listar_productos()), default=0) + 1

    def siguiente_id_proveedor(self):
        return max((p.id for p in self.listar_proveedores()), default=0) + 1

    def validar_producto(self, p: Producto, nuevo: bool, proveedor_extra: Proveedor = None):
        if p.id is None or p.id <= 0:
            raise ErrorDatos("El Nº de ID tiene que ser mayor que 0.", "id")
        if not p.nombre.strip():
            raise ErrorDatos("El nombre del producto es obligatorio.", "nombre")
        if p.cantidad is None or p.cantidad < 0:
            raise ErrorDatos("La cantidad en stock no puede ser negativa.", "cantidad")
        if p.alerta is None or p.alerta < 0:
            raise ErrorDatos("La alerta de stock es obligatoria y no puede ser negativa.", "alerta")
        if p.precio is None or p.precio < 0:
            raise ErrorDatos("El precio no puede ser negativo.", "precio")
        prov_ok = p.proveedor_id is not None and (
            self.obtener_proveedor(p.proveedor_id) is not None
            or (proveedor_extra is not None and proveedor_extra.id == p.proveedor_id))
        if not prov_ok:
            raise ErrorDatos("Elegí un distribuidor de la lista o escribí uno nuevo para cargarlo.", "proveedor")
        existente = self.obtener_producto(p.id)
        if nuevo and existente:
            raise ErrorDatos(f"Ya existe un producto con el Nº de ID {p.id} ({existente.nombre}).", "id")
        if not nuevo and not existente:
            raise ErrorDatos("El producto que querés modificar ya no existe.", "id")

    def validar_proveedor(self, p: Proveedor, nuevo: bool):
        if p.id is None or p.id <= 0:
            raise ErrorDatos("El Nº de ID tiene que ser mayor que 0.", "id")
        if not p.nombre.strip():
            raise ErrorDatos("El nombre del proveedor es obligatorio.", "nombre")
        if p.email.strip() and not _EMAIL.match(p.email.strip()):
            raise ErrorDatos("El E-Mail no parece válido (ejemplo: nombre@correo.com).", "email")
        if p.telefono.strip():
            digitos = sum(c.isdigit() for c in p.telefono)
            if not _TELEFONO.match(p.telefono.strip()) or digitos < 6:
                raise ErrorDatos("El teléfono solo puede tener números, espacios, + - ( ) "
                                 "y al menos 6 dígitos.", "telefono")
        clave = p.nombre.strip().lower()
        for otro in self.listar_proveedores():
            if otro.id != p.id and otro.nombre.strip().lower() == clave:
                raise ErrorDatos(f"Ya existe un proveedor llamado «{otro.nombre}».", "nombre")
        existente = self.obtener_proveedor(p.id)
        if nuevo and existente:
            raise ErrorDatos(f"Ya existe un proveedor con el Nº de ID {p.id} ({existente.nombre}).", "id")
        if not nuevo and not existente:
            raise ErrorDatos("El proveedor que querés modificar ya no existe.", "id")

    def validar_eliminar_producto(self, id_):
        if self.obtener_producto(id_) is None:
            raise ErrorDatos("El producto que querés eliminar ya no existe.", "id")

    def validar_eliminar_proveedor(self, id_):
        prov = self.obtener_proveedor(id_)
        if prov is None:
            raise ErrorDatos("El proveedor que querés eliminar ya no existe.", "id")
        cantidad = sum(1 for p in self.listar_productos() if p.proveedor_id == id_)
        if cantidad:
            raise ErrorDatos(
                f"No se puede eliminar a «{prov.nombre}»: todavía tiene {cantidad} producto(s) asociado(s). "
                "Primero eliminá esos productos o cambiales el distribuidor (Modificar producto).", "id")

    def eliminar_producto(self, id_):
        self.validar_eliminar_producto(id_); self._borrar_producto(id_)

    def eliminar_proveedor(self, id_):
        self.validar_eliminar_proveedor(id_); self._borrar_proveedor(id_)

    def agregar_producto(self, p):
        self.validar_producto(p, nuevo=True); self._insertar_producto(p)

    def modificar_producto(self, p):
        self.validar_producto(p, nuevo=False); self._actualizar_producto(p)

    def guardar_producto_con_proveedor(self, prov: Proveedor, prod: Producto, nuevo: bool = True):
        self.validar_proveedor(prov, nuevo=True)
        prod = replace(prod, proveedor_id=prov.id, proveedor=prov.nombre)
        self.validar_producto(prod, nuevo=nuevo, proveedor_extra=prov)
        self._insertar_proveedor_y_producto(prov, prod, nuevo)

    def _insertar_proveedor_y_producto(self, prov, prod, nuevo):
        self._insertar_proveedor(prov)
        try:
            (self._insertar_producto if nuevo else self._actualizar_producto)(prod)
        except Exception:
            self._borrar_proveedor(prov.id)
            raise

    def reemplazar_datos(self, productos, proveedores):
        ids = {p.id for p in proveedores}
        if len(ids) != len(proveedores) or len({p.id for p in productos}) != len(productos):
            raise ErrorDatos("El backup tiene IDs repetidos: no se puede restaurar.")
        for pr in productos:
            if pr.proveedor_id not in ids:
                raise ErrorDatos(f"El backup está dañado: el producto «{pr.nombre}» usa un proveedor que no existe.")
        self._reemplazar_todo(productos, proveedores)

    def _reemplazar_todo(self, productos, proveedores): raise NotImplementedError

    def agregar_proveedor(self, p):
        self.validar_proveedor(p, nuevo=True); self._insertar_proveedor(p)

    def modificar_proveedor(self, p):
        self.validar_proveedor(p, nuevo=False); self._actualizar_proveedor(p)


class RepoMemoria(RepositorioBase):
    modo_texto = "MODO DEMOSTRACIÓN: sin base de datos, los cambios no se guardan"

    def __init__(self, productos=None, proveedores=None):
        self._productos = list(productos or [])
        self._proveedores = list(proveedores or [])

    def _nombre_proveedor(self, id_):
        return next((pr.nombre for pr in self._proveedores if pr.id == id_), "")

    def listar_productos(self):
        return [replace(p, proveedor=self._nombre_proveedor(p.proveedor_id)) for p in self._productos]

    def listar_proveedores(self):
        return [replace(p) for p in self._proveedores]

    def _insertar_producto(self, p): self._productos.append(replace(p))
    def _actualizar_producto(self, p): self._productos = [replace(p) if x.id == p.id else x for x in self._productos]
    def _insertar_proveedor(self, p): self._proveedores.append(replace(p))
    def _actualizar_proveedor(self, p): self._proveedores = [replace(p) if x.id == p.id else x for x in self._proveedores]
    def _borrar_producto(self, id_): self._productos = [x for x in self._productos if x.id != id_]
    def _borrar_proveedor(self, id_): self._proveedores = [x for x in self._proveedores if x.id != id_]

    def _reemplazar_todo(self, productos, proveedores):
        self._productos = [replace(p) for p in productos]
        self._proveedores = [replace(p) for p in proveedores]


class RepoLocal(RepoMemoria):
    modo_texto = "Datos guardados en este equipo (sin base de datos PostgreSQL)"

    def __init__(self, ruta=DATOS_LOCALES):
        super().__init__()
        self._ruta = ruta
        self._cargar()

    def _cargar(self):
        if not self._ruta.exists():
            return
        try:
            d = json.loads(self._ruta.read_text(encoding="utf-8"))
            self._proveedores = [Proveedor(**p) for p in d["proveedores"]]
            self._productos = [
                Producto(id=p["id"], nombre=p["nombre"], cantidad=p["cantidad"], alerta=p["alerta"],
                         precio=p["precio"], proveedor_id=p["proveedor_id"],
                         ultima_reposicion=date.fromisoformat(p["ultima_reposicion"]))
                for p in d["productos"]]
        except (OSError, ValueError, KeyError, TypeError):
            copia = self._ruta.with_suffix(".dañado.json")
            try:
                self._ruta.replace(copia)
            except OSError:
                pass
            self._productos, self._proveedores = [], []

    def _guardar(self):
        contenido = {
            "proveedores": [vars(p).copy() for p in self._proveedores],
            "productos": [{"id": p.id, "nombre": p.nombre, "cantidad": p.cantidad, "alerta": p.alerta,
                           "precio": p.precio, "proveedor_id": p.proveedor_id,
                           "ultima_reposicion": p.ultima_reposicion.isoformat()} for p in self._productos],
        }
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(contenido, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self._ruta)

    def _insertar_producto(self, p): super()._insertar_producto(p); self._guardar()
    def _actualizar_producto(self, p): super()._actualizar_producto(p); self._guardar()
    def _insertar_proveedor(self, p): super()._insertar_proveedor(p); self._guardar()
    def _actualizar_proveedor(self, p): super()._actualizar_proveedor(p); self._guardar()
    def _borrar_producto(self, id_): super()._borrar_producto(id_); self._guardar()
    def _borrar_proveedor(self, id_): super()._borrar_proveedor(id_); self._guardar()
    def _reemplazar_todo(self, productos, proveedores): super()._reemplazar_todo(productos, proveedores); self._guardar()


def leer_config_bd(ruta=CONFIG):
    cfg = configparser.ConfigParser()
    cfg.read(ruta, encoding="utf-8")
    if not cfg.has_section("base_datos"):
        return None
    sec = cfg["base_datos"]
    datos = {k: sec.get(k, "").strip() for k in ("host", "puerto", "nombre", "usuario", "password")}
    if not datos["host"] or not datos["nombre"] or any(v.startswith("CAMBIAR") for v in datos.values()):
        return None
    try:
        datos["puerto"] = int(datos["puerto"] or 5432)
    except ValueError:
        raise ErrorDatos("En config.ini, el puerto de [base_datos] tiene que ser un número.")
    return datos


def crear_repositorio(ruta_config=CONFIG):
    datos = leer_config_bd(ruta_config)
    if datos is None:
        return RepoLocal()
    from db import RepoPostgres
    return RepoPostgres(**datos)
