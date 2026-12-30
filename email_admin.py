import configparser
import smtplib
import socket
import ssl
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from rutas import CONFIG


class ErrorEnvio(Exception):
    pass


def _leer_config(ruta=CONFIG):
    cfg = configparser.ConfigParser()
    if not cfg.read(ruta, encoding="utf-8"):
        raise ErrorEnvio("No se encontró el archivo config.ini.")
    try:
        datos = {
            "servidor": cfg["smtp"]["servidor"].strip(),
            "puerto": int(cfg["smtp"]["puerto"]),
            "seguridad": cfg["smtp"]["seguridad"].strip().lower(),
            "usuario": cfg["smtp"]["usuario"].strip(),
            "password": cfg["smtp"]["password"].strip(),
            "destino": cfg["admin"]["email"].strip(),
        }
    except (KeyError, ValueError):
        raise ErrorEnvio("El archivo config.ini está incompleto o mal escrito.")
    if any(v.startswith("CAMBIAR") for v in (datos["usuario"], datos["password"], datos["destino"])):
        raise ErrorEnvio("Falta configurar el correo en config.ini.")
    return datos


def enviar_mail_olvido(identificador: str, password: str, ruta_config=CONFIG):
    cfg = _leer_config(ruta_config)

    msg = EmailMessage()
    msg["Subject"] = f"[Gestión de Stock] Solicitud de contraseña - {identificador}"
    msg["From"] = cfg["usuario"]
    msg["To"] = cfg["destino"]
    msg.set_content(
        "Se solicito el correo/usuario y la contraseña al administrador del sistema.\n"
        "Los datos solicitados son los siguientes:\n"
        f"Usuario/Email: {identificador}\n"
        f"Contraseña: {password}\n"
    )
    _enviar(cfg, msg)


def _enviar(cfg, msg):
    try:
        if cfg["seguridad"] == "ssl":
            servidor = smtplib.SMTP_SSL(
                cfg["servidor"], cfg["puerto"], timeout=15,
                context=ssl.create_default_context(),
            )
        else:
            servidor = smtplib.SMTP(cfg["servidor"], cfg["puerto"], timeout=15)
            if cfg["seguridad"] == "starttls":
                servidor.starttls(context=ssl.create_default_context())
        with servidor:
            if cfg["seguridad"] != "ninguna":
                servidor.login(cfg["usuario"], cfg["password"])
            servidor.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise ErrorEnvio("El servidor rechazó el usuario/contraseña del correo (config.ini).")
    except (socket.gaierror, socket.timeout, ConnectionError, TimeoutError):
        raise ErrorEnvio("No se pudo conectar al servidor de correo. ¿Hay internet?")
    except smtplib.SMTPException as e:
        raise ErrorEnvio(f"Error de correo: {e}")


def enviar_mail_solicitud_cuenta(email: str, usuario: str, ruta_config=CONFIG):
    cfg = _leer_config(ruta_config)
    msg = EmailMessage()
    msg["Subject"] = f"[Gestión de Stock] Solicitud de cuenta nueva - {email}"
    msg["From"] = cfg["usuario"]
    msg["To"] = cfg["destino"]
    msg.set_content(
        f"Hola,\n\n"
        f"Alguien con el e-mail \"{email}\" (usuario pedido: \"{usuario}\") no figura en el sistema "
        f"y pidió que le crees una cuenta.\n\n"
        f"Fecha y hora: {datetime.now():%d/%m/%Y %H:%M}\n\n"
        f"Cómo resolverlo: ingresá como administrador, abrí 'Administrar usuarios' y en "
        f"'Solicitudes pendientes' elegí Aprobar o Rechazar. Si no lo conocés, rechazalo.\n"
    )
    _enviar(cfg, msg)


class EnvioMailThread(QThread):

    terminado = Signal(bool, str)

    def __init__(self, identificador, password, parent=None):
        super().__init__(parent)
        self.identificador = identificador
        self.password = password

    def run(self):
        try:
            enviar_mail_olvido(self.identificador, self.password)
            self.terminado.emit(True, "")
        except ErrorEnvio as e:
            self.terminado.emit(False, str(e))
        except Exception as e:
            self.terminado.emit(False, f"Error inesperado: {e}")


class EnvioSolicitudThread(QThread):

    terminado = Signal(bool, str)

    def __init__(self, email, usuario, parent=None):
        super().__init__(parent)
        self.email = email
        self.usuario = usuario

    def run(self):
        try:
            enviar_mail_solicitud_cuenta(self.email, self.usuario)
            self.terminado.emit(True, "")
        except ErrorEnvio as e:
            self.terminado.emit(False, str(e))
        except Exception as e:
            self.terminado.emit(False, f"Error inesperado: {e}")
