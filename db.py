import psycopg2
import psycopg2.errors

from modelos import Producto, Proveedor
from repositorio import ErrorDatos, RepositorioBase
from rutas import SCHEMA


class RepoPostgres(RepositorioBase):
    def __init__(self, host, puerto, nombre, usuario, password):
        self._params = dict(host=host, port=puerto, dbname=nombre, user=usuario,
                            password=password, connect_timeout=5)
        self.modo_texto = f"Base de datos: PostgreSQL ({nombre})"
        self._conn = None
        self._conectar()
        self._ejecutar(SCHEMA.read_text(encoding="utf-8"))

    def _conectar(self):
        try:
            self._conn = psycopg2.connect(**self._params)
        except psycopg2.OperationalError as e:
            self._conn = None
            raise ErrorDatos("No se pudo conectar a PostgreSQL.\n"
                             "Revisá los datos de [base_datos] en config.ini y que el servidor esté encendido.\n\n"
                             f"Detalle: {str(e).strip()}")

    def cerrar(self):
        if self._conn is not None and not self._conn.closed:
            self._conn.close()

    def _ejecutar(self, sql, params=None, traer=False):
        try:
            if self._conn is None or self._conn.closed:
                self._conectar()
            with self._conn:
                with self._conn.cursor() as cur:
                    cur.execute(sql, params)
                    return cur.fetchall() if traer else None
        except psycopg2.errors.UniqueViolation:
            raise ErrorDatos("Ya existe un registro con esos datos (ID o nombre repetido).")
        except psycopg2.errors.ForeignKeyViolation:
            raise ErrorDatos("Operación no permitida: el registro está relacionado con otros datos "
                             "(un distribuidor que no existe, o que todavía tiene productos).", "proveedor")
        except psycopg2.errors.CheckViolation:
            raise ErrorDatos("Algún número tiene un valor no permitido (negativo).")
        except psycopg2.OperationalError as e:
            self._conn = None
            raise ErrorDatos(f"Se perdió la conexión con PostgreSQL. Probá de nuevo.\n\nDetalle: {str(e).strip()}")
        except psycopg2.Error as e:
            raise ErrorDatos(f"Error de la base de datos: {str(e).strip()}")

    def listar_productos(self):
        filas = self._ejecutar("""
            SELECT p.id, p.nombre, p.cantidad, p.alerta, p.precio, p.proveedor_id,
                   COALESCE(pr.nombre, ''), p.ultima_reposicion
              FROM productos p LEFT JOIN proveedores pr ON pr.id = p.proveedor_id
             ORDER BY p.id""", traer=True)
        return [Producto(i, n, float(c), None if a is None else float(a), float(pr), pid, pn, f)
                for i, n, c, a, pr, pid, pn, f in filas]

    def listar_proveedores(self):
        filas = self._ejecutar(
            "SELECT id, nombre, direccion, email, telefono FROM proveedores ORDER BY id", traer=True)
        return [Proveedor(*f) for f in filas]

    def _insertar_producto(self, p):
        self._ejecutar("""INSERT INTO productos (id, nombre, cantidad, alerta, precio, proveedor_id, ultima_reposicion)
            VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                       (p.id, p.nombre.strip(), p.cantidad, p.alerta, p.precio, p.proveedor_id, p.ultima_reposicion))

    def _actualizar_producto(self, p):
        self._ejecutar("""UPDATE productos SET nombre=%s, cantidad=%s, alerta=%s, precio=%s,
            proveedor_id=%s, ultima_reposicion=%s WHERE id=%s""",
                       (p.nombre.strip(), p.cantidad, p.alerta, p.precio, p.proveedor_id, p.ultima_reposicion, p.id))

    def _insertar_proveedor(self, p):
        self._ejecutar("INSERT INTO proveedores (id, nombre, direccion, email, telefono) VALUES (%s, %s, %s, %s, %s)",
                       (p.id, p.nombre.strip(), p.direccion.strip(), p.email.strip(), p.telefono.strip()))

    def _actualizar_proveedor(self, p):
        self._ejecutar("UPDATE proveedores SET nombre=%s, direccion=%s, email=%s, telefono=%s WHERE id=%s",
                       (p.nombre.strip(), p.direccion.strip(), p.email.strip(), p.telefono.strip(), p.id))

    def _transaccion(self, pasos):
        try:
            if self._conn is None or self._conn.closed:
                self._conectar()
            with self._conn:
                with self._conn.cursor() as cur:
                    for sql, params in pasos:
                        cur.execute(sql, params)
        except psycopg2.errors.UniqueViolation:
            raise ErrorDatos("Ya existe un registro con esos datos (ID o nombre repetido).")
        except psycopg2.errors.ForeignKeyViolation:
            raise ErrorDatos("Operación no permitida: el registro está relacionado con otros datos.", "proveedor")
        except psycopg2.errors.CheckViolation:
            raise ErrorDatos("Algún número tiene un valor no permitido (negativo).")
        except psycopg2.OperationalError as e:
            self._conn = None
            raise ErrorDatos(f"Se perdió la conexión con PostgreSQL. Probá de nuevo.\n\nDetalle: {str(e).strip()}")
        except psycopg2.Error as e:
            raise ErrorDatos(f"Error de la base de datos: {str(e).strip()}")

    def _insertar_proveedor_y_producto(self, prov, prod, nuevo):
        pasos = [("INSERT INTO proveedores (id, nombre, direccion, email, telefono) VALUES (%s, %s, %s, %s, %s)",
                  (prov.id, prov.nombre.strip(), prov.direccion.strip(), prov.email.strip(), prov.telefono.strip()))]
        if nuevo:
            pasos.append(("""INSERT INTO productos (id, nombre, cantidad, alerta, precio, proveedor_id, ultima_reposicion)
                VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                          (prod.id, prod.nombre.strip(), prod.cantidad, prod.alerta, prod.precio,
                           prod.proveedor_id, prod.ultima_reposicion)))
        else:
            pasos.append(("""UPDATE productos SET nombre=%s, cantidad=%s, alerta=%s, precio=%s,
                proveedor_id=%s, ultima_reposicion=%s WHERE id=%s""",
                          (prod.nombre.strip(), prod.cantidad, prod.alerta, prod.precio,
                           prod.proveedor_id, prod.ultima_reposicion, prod.id)))
        self._transaccion(pasos)

    def _reemplazar_todo(self, productos, proveedores):
        pasos = [("DELETE FROM productos", None), ("DELETE FROM proveedores", None)]
        for p in proveedores:
            pasos.append(("INSERT INTO proveedores (id, nombre, direccion, email, telefono) VALUES (%s, %s, %s, %s, %s)",
                          (p.id, p.nombre, p.direccion, p.email, p.telefono)))
        for p in productos:
            pasos.append(("""INSERT INTO productos (id, nombre, cantidad, alerta, precio, proveedor_id, ultima_reposicion)
                VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                          (p.id, p.nombre, p.cantidad, p.alerta, p.precio, p.proveedor_id, p.ultima_reposicion)))
        self._transaccion(pasos)

    def _borrar_producto(self, id_):
        self._ejecutar("DELETE FROM productos WHERE id=%s", (id_,))

    def _borrar_proveedor(self, id_):
        self._ejecutar("DELETE FROM proveedores WHERE id=%s", (id_,))
