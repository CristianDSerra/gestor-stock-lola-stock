import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime
from pathlib import Path

from rutas import SOLICITUDES as ARCHIVO_SOLICITUDES
from rutas import USUARIOS as ARCHIVO

ITERACIONES = 200_000

MIN_PASSWORD = 4

ROLES = ("admin", "usuario")

USUARIO_PREDETERMINADO = "admin"
PASSWORD_PREDETERMINADA = "root"

ALFABETO_TEMPORAL = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"

_PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalizar_email(email: str) -> str:
    return (email or "").strip().lower()


class GestorUsuarios:
    def __init__(self, archivo=ARCHIVO, archivo_solicitudes=None):
        self.archivo = Path(archivo)
        if archivo_solicitudes is None:
            archivo_solicitudes = self.archivo.with_name("solicitudes.json")
        self.archivo_solicitudes = Path(archivo_solicitudes)
        self.sesion = None
        self._usuarios = self._cargar()
        self._solicitudes = self._cargar_solicitudes()

    def _cargar(self):
        if self.archivo.exists():
            return json.loads(self.archivo.read_text(encoding="utf-8"))
        return {}

    def _guardar(self):
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        self.archivo.write_text(
            json.dumps(self._usuarios, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _cargar_solicitudes(self):
        if self.archivo_solicitudes.exists():
            return json.loads(self.archivo_solicitudes.read_text(encoding="utf-8"))
        return {}

    def _guardar_solicitudes(self):
        self.archivo_solicitudes.parent.mkdir(parents=True, exist_ok=True)
        self.archivo_solicitudes.write_text(
            json.dumps(self._solicitudes, indent=2, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def _hashear(password: str, salt: bytes) -> str:
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, ITERACIONES
        ).hex()

    def _armar_registro(self, usuario, password, rol, email=""):
        salt = secrets.token_bytes(16)
        return {
            "usuario": usuario,
            "email": normalizar_email(email),
            "rol": rol,
            "salt": salt.hex(),
            "hash": self._hashear(password, salt),
        }

    @property
    def es_admin(self) -> bool:
        return bool(self.sesion) and self.sesion["rol"] == "admin"

    def _exigir_admin(self):
        if not self.es_admin:
            raise PermissionError("Solo el administrador puede hacer esto.")

    @staticmethod
    def _validar(usuario, password):
        if not usuario or " " in usuario:
            raise ValueError("El usuario no puede estar vacío ni tener espacios.")
        if len(password) < MIN_PASSWORD:
            raise ValueError(f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres.")

    @staticmethod
    def _validar_email(email, obligatorio=True):
        email = normalizar_email(email)
        if not email:
            if obligatorio:
                raise ValueError("Ingresá un e-mail.")
            return ""
        if not _PATRON_EMAIL.match(email):
            raise ValueError("El e-mail no es válido (ej.: nombre@dominio.com).")
        return email

    def _usuario_con_email(self, email):
        email = normalizar_email(email)
        for r in self._usuarios.values():
            if email and r.get("email", "") == email:
                return r
        return None

    def hay_usuarios(self) -> bool:
        return len(self._usuarios) > 0

    def existe(self, identificador: str) -> bool:
        return self._buscar(identificador) is not None

    def email_registrado(self, email: str) -> bool:
        return self._usuario_con_email(email) is not None

    def _buscar(self, identificador: str):
        ident = (identificador or "").strip().lower()
        if "@" in ident:
            return self._usuario_con_email(ident)
        return self._usuarios.get(ident)

    def iniciar_sesion(self, identificador: str, password: str) -> bool:
        registro = self._buscar(identificador)
        if registro is None:
            self._hashear(password, b"0" * 16)
            return False
        hash_ingresado = self._hashear(password, bytes.fromhex(registro["salt"]))
        if hmac.compare_digest(hash_ingresado, registro["hash"]):
            self.sesion = {"usuario": registro["usuario"], "rol": registro["rol"],
                           "email": registro.get("email", "")}
            return True
        return False

    def cerrar_sesion(self):
        self.sesion = None

    def preparar_recuperacion(self, identificador: str):
        r = self._buscar(identificador)
        if r is None:
            return None
        return r["usuario"], "".join(secrets.choice(ALFABETO_TEMPORAL) for _ in range(10))

    def aplicar_recuperacion(self, usuario: str, password_temporal: str):
        r = self._usuarios.get(usuario.lower())
        if r is None:
            raise ValueError("El usuario no existe.")
        self._usuarios[usuario.lower()] = self._armar_registro(
            r["usuario"], password_temporal, r["rol"], r.get("email", ""))
        self._guardar()

    def crear_primer_admin(self, usuario: str, password: str):
        if self.hay_usuarios():
            raise PermissionError("Ya existe un administrador.")
        self._validar(usuario, password)
        self._usuarios[usuario.lower()] = self._armar_registro(usuario, password, "admin")
        self._guardar()

    def crear_admin_predeterminado(self):
        if any(r["rol"] == "admin" for r in self._usuarios.values()):
            return False
        self._usuarios[USUARIO_PREDETERMINADO] = self._armar_registro(
            USUARIO_PREDETERMINADO, PASSWORD_PREDETERMINADA, "admin")
        self._guardar()
        return True

    def usa_password_predeterminada(self) -> bool:
        if not self.sesion:
            return False
        r = self._usuarios.get(self.sesion["usuario"].lower())
        return bool(r) and hmac.compare_digest(
            self._hashear(PASSWORD_PREDETERMINADA, bytes.fromhex(r["salt"])), r["hash"])

    def solicitar_cuenta(self, email: str, usuario: str, password: str):
        email = self._validar_email(email)
        usuario = usuario.strip()
        self._validar(usuario, password)
        if self.email_registrado(email):
            raise ValueError("Ese e-mail ya tiene una cuenta. Ingresá con él.")
        if usuario.lower() in self._usuarios or any(
                s["usuario"].lower() == usuario.lower() for s in self._solicitudes.values()):
            raise ValueError(f"El usuario '{usuario}' ya está en uso. Elegí otro nombre.")
        if email in self._solicitudes:
            raise ValueError("Ya hay un pedido pendiente para ese e-mail. Esperá la respuesta del administrador.")
        reg = self._armar_registro(usuario, password, "usuario", email)
        reg["fecha"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        self._solicitudes[email] = reg
        self._guardar_solicitudes()

    def listar(self):
        self._exigir_admin()
        return sorted((r["usuario"], r["rol"]) for r in self._usuarios.values())

    def listar_detalle(self):
        self._exigir_admin()
        return sorted((r["usuario"], r.get("email", ""), r["rol"]) for r in self._usuarios.values())

    def listar_solicitudes(self):
        self._exigir_admin()
        return sorted((e, s["usuario"], s.get("fecha", "")) for e, s in self._solicitudes.items())

    def cantidad_solicitudes(self) -> int:
        self._exigir_admin()
        return len(self._solicitudes)

    def aprobar_solicitud(self, email: str):
        self._exigir_admin()
        email = normalizar_email(email)
        s = self._solicitudes.get(email)
        if s is None:
            raise ValueError("Esa solicitud ya no existe.")
        if s["usuario"].lower() in self._usuarios or self.email_registrado(email):
            raise ValueError("El usuario o el e-mail ya existen: rechazá la solicitud.")
        self._usuarios[s["usuario"].lower()] = {
            k: s[k] for k in ("usuario", "email", "rol", "salt", "hash")}
        del self._solicitudes[email]
        self._guardar()
        self._guardar_solicitudes()

    def rechazar_solicitud(self, email: str):
        self._exigir_admin()
        email = normalizar_email(email)
        if self._solicitudes.pop(email, None) is None:
            raise ValueError("Esa solicitud ya no existe.")
        self._guardar_solicitudes()

    def cambiar_email(self, usuario: str, email: str):
        self._exigir_admin()
        registro = self._usuarios.get(usuario.lower())
        if registro is None:
            raise ValueError("El usuario no existe.")
        email = self._validar_email(email)
        otro = self._usuario_con_email(email)
        if otro is not None and otro["usuario"].lower() != usuario.lower():
            raise ValueError("Ese e-mail ya pertenece a otro usuario.")
        registro["email"] = email
        if self.sesion and self.sesion["usuario"].lower() == usuario.lower():
            self.sesion["email"] = email
        self._guardar()

    def agregar(self, usuario: str, password: str, rol: str = "usuario", email: str = ""):
        self._exigir_admin()
        usuario = usuario.strip()
        self._validar(usuario, password)
        email = self._validar_email(email, obligatorio=False)
        if rol not in ROLES:
            raise ValueError("Rol inválido.")
        if usuario.lower() in self._usuarios:
            raise ValueError(f"El usuario '{usuario}' ya existe.")
        if email and self.email_registrado(email):
            raise ValueError("Ese e-mail ya pertenece a otro usuario.")
        self._usuarios[usuario.lower()] = self._armar_registro(usuario, password, rol, email)
        self._guardar()

    def cambiar_password(self, usuario: str, nueva_password: str):
        self._exigir_admin()
        registro = self._usuarios.get(usuario.lower())
        if registro is None:
            raise ValueError("El usuario no existe.")
        self._validar(usuario, nueva_password)
        self._usuarios[usuario.lower()] = self._armar_registro(
            registro["usuario"], nueva_password, registro["rol"], registro.get("email", "")
        )
        self._guardar()

    def eliminar(self, usuario: str):
        self._exigir_admin()
        clave = usuario.lower()
        registro = self._usuarios.get(clave)
        if registro is None:
            raise ValueError("El usuario no existe.")
        if clave == self.sesion["usuario"].lower():
            raise ValueError("No podés eliminar tu propio usuario.")
        admins = [r for r in self._usuarios.values() if r["rol"] == "admin"]
        if registro["rol"] == "admin" and len(admins) == 1:
            raise ValueError("No se puede eliminar al único administrador.")
        del self._usuarios[clave]
        self._guardar()
