import sys
from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

import backup
from email_admin import EnvioMailThread, EnvioSolicitudThread
from estilos import cargar_estilos
from repositorio import ErrorDatos, crear_repositorio
from rutas import ASSETS, EMPAQUETADO, NOMBRE_APP, NOMBRE_VISIBLE, VERSION, preparar_datos
from ui.backup_dialog import BackupDialog
from ui.admin_usuarios import AdminUsuariosDialog, SolicitudCuentaDialog
from ui.formularios import (
    EliminarProductoDialog, EliminarProveedorDialog, ProductoDialog, ProveedorDialog,
)
from ui.lobby import LobbyWindow
from ui.main_window import MainWindow
from usuarios import PASSWORD_PREDETERMINADA, USUARIO_PREDETERMINADO, GestorUsuarios

ESPERA_OLVIDO = 60


class Controlador:
    def __init__(self):
        self.gestor = GestorUsuarios()
        self.lobby = LobbyWindow()
        self.repo = None
        self.ventana = None
        self.hilo_solicitud = None
        self._recuperacion = None
        self.hilo_mail = None

        self.lobby.login_solicitado.connect(self.intentar_login)
        self.lobby.olvido_contrasena.connect(self.pedir_contrasena)
        self.lobby.solicitar_cuenta.connect(self.solicitar_cuenta)

    def iniciar(self) -> bool:
        if self.gestor.crear_admin_predeterminado():
            self.lobby.mostrar_mensaje(
                f"Primer uso: ingresá con  {USUARIO_PREDETERMINADO}  /  {PASSWORD_PREDETERMINADA}", error=False)
        self.lobby.show()
        return True

    def intentar_login(self, identificador, password):
        if not identificador or not password:
            self.lobby.mostrar_mensaje("Completá e-mail y contraseña.")
            return

        if "@" in identificador and not self.gestor.email_registrado(identificador):
            r = QMessageBox.question(
                self.lobby, "E-mail no registrado",
                "Ese e-mail no está registrado en el sistema.\n\n"
                "¿Querés pedirle permiso al administrador para crear una cuenta?")
            if r == QMessageBox.Yes:
                self.solicitar_cuenta(identificador)
            return

        if not self.gestor.iniciar_sesion(identificador, password):
            self.lobby.mostrar_mensaje("E-mail/usuario o contraseña incorrectos.")
            self.lobby.foco_password()
            return

        self.abrir_principal()

    def solicitar_cuenta(self, email=""):
        dlg = SolicitudCuentaDialog(email, self.lobby)
        while dlg.exec() == QDialog.Accepted:
            try:
                self.gestor.solicitar_cuenta(dlg.email, dlg.usuario, dlg.password)
            except ValueError as e:
                dlg.lbl_error.setText(str(e))
                continue
            self.lobby.mostrar_mensaje("Pedido enviado. Cuando el administrador lo apruebe, podrás ingresar.",
                                       error=False)
            self.hilo_solicitud = EnvioSolicitudThread(dlg.email, dlg.usuario)
            self.hilo_solicitud.terminado.connect(self._solicitud_mail_terminado)
            self.hilo_solicitud.start()
            return

    def _solicitud_mail_terminado(self, ok, error):
        if not ok:
            QMessageBox.information(
                self.lobby, "Pedido guardado",
                "Tu pedido quedó registrado, pero no se pudo avisar por mail al administrador:\n"
                f"{error}\n\nAvisale vos directamente; lo verá al ingresar.")

    def abrir_principal(self):
        try:
            if self.repo is None:
                self.repo = crear_repositorio()
            productos, proveedores = self.repo.listar_productos(), self.repo.listar_proveedores()
        except ErrorDatos as e:
            self.repo = None
            self.gestor.cerrar_sesion()
            self.lobby.mostrar_mensaje("No se pudo abrir la base de datos (ver detalle).")
            QMessageBox.critical(self.lobby, "Base de datos", str(e))
            return

        self.ventana = MainWindow(self.gestor.sesion["usuario"], self.gestor.es_admin)
        self.ventana.texto_modo = self.repo.modo_texto
        self.ventana.crud_solicitado.connect(self.manejar_crud)
        self.ventana.administrar_usuarios_solicitado.connect(self.administrar_usuarios)
        self.ventana.cerrar_sesion_solicitado.connect(self.cerrar_sesion)
        self.ventana.backup_solicitado.connect(self.administrar_backups)
        self.ventana.cargar_datos(productos, proveedores)
        self._backup_automatico()
        self.lobby.hide()
        self.ventana.show()
        QTimer.singleShot(0, self._avisos_iniciales)

    def _avisos_iniciales(self):
        if self.ventana is None or not self.gestor.es_admin:
            return
        if self.gestor.usa_password_predeterminada():
            QMessageBox.warning(
                self.ventana, "Contraseña predeterminada",
                "Estás usando la contraseña de fábrica.\nPor seguridad, cambiala desde "
                "Archivo > Administrar usuarios > Cambiar contraseña.\n"
                "(Ahí también podés cargar tu e-mail.)")
        pendientes = self.gestor.cantidad_solicitudes()
        if pendientes and QMessageBox.question(
                self.ventana, "Solicitudes pendientes",
                f"Hay {pendientes} solicitud(es) de cuenta esperando tu aprobación.\n¿Revisarlas ahora?"
        ) == QMessageBox.Yes:
            self.administrar_usuarios()

    def cerrar_sesion(self):
        self.gestor.cerrar_sesion()
        self.lobby.limpiar()
        self.lobby.show()
        self.ventana.close()
        self.ventana = None

    def _backup_automatico(self):
        try:
            backup.backup_diario(self.repo, self.gestor.sesion["usuario"])
        except Exception:
            pass

    def administrar_backups(self):
        if not self.gestor.es_admin:
            return
        BackupDialog(self.repo, self.gestor.sesion["usuario"],
                     al_restaurar=lambda: self.recargar("productos"), parent=self.ventana).exec()

    def administrar_usuarios(self):
        AdminUsuariosDialog(self.gestor, self.ventana).exec()

    def manejar_crud(self, accion, entidad, id_fila):
        productos = entidad == "productos"
        try:
            registro = None
            if accion != "agregar":
                registro = (self.repo.obtener_producto if productos else self.repo.obtener_proveedor)(id_fila)
                if registro is None:
                    QMessageBox.warning(self.ventana, "No encontrado",
                                        "Ese registro ya no existe. Se actualiza la lista.")
                    self.recargar(entidad)
                    return
            clases = {
                "agregar": (ProductoDialog, ProveedorDialog),
                "modificar": (ProductoDialog, ProveedorDialog),
                "eliminar": (EliminarProductoDialog, EliminarProveedorDialog),
            }[accion]
            dialogo = clases[0 if productos else 1](self.repo, registro, self.ventana)
            if dialogo.exec() == QDialog.Accepted:
                self.recargar(entidad, None if accion == "eliminar" else dialogo.id_guardado)
        except ErrorDatos as e:
            QMessageBox.critical(self.ventana, "Base de datos", str(e))

    def recargar(self, entidad, id_a_seleccionar=None):
        try:
            self.ventana.cargar_datos(self.repo.listar_productos(), self.repo.listar_proveedores())
        except ErrorDatos as e:
            QMessageBox.critical(self.ventana, "Base de datos", str(e))
            return
        if id_a_seleccionar is not None:
            self.ventana.seleccionar(entidad, id_a_seleccionar)

    def pedir_contrasena(self, usuario):
        if not usuario:
            self.lobby.mostrar_mensaje("Escribí tu e-mail y volvé a tocar el enlace.")
            return

        preparada = self.gestor.preparar_recuperacion(usuario)
        if preparada is None:
            self.lobby.mostrar_mensaje("Ese e-mail/usuario no está registrado.")
            return
        self._recuperacion = preparada

        self.lobby.set_olvido_habilitado(False)
        self.lobby.mostrar_mensaje("Enviando mail al administrador...", error=False)

        self.hilo_mail = EnvioMailThread(usuario, preparada[1])
        self.hilo_mail.terminado.connect(self._mail_terminado)
        self.hilo_mail.start()

    def _mail_terminado(self, ok, error):
        if ok:
            usuario, temporal = self._recuperacion
            self.gestor.aplicar_recuperacion(usuario, temporal)
            self._recuperacion = None
            self.lobby.mostrar_mensaje(
                "Listo. Se envió un mail al administrador con los datos solicitados.", error=False)
            QTimer.singleShot(ESPERA_OLVIDO * 1000,
                              lambda: self.lobby.set_olvido_habilitado(True))
        else:
            self.lobby.mostrar_mensaje(error)
            self.lobby.set_olvido_habilitado(True)


def main():
    preparar_datos()
    app = QApplication(sys.argv)
    app.setApplicationName(NOMBRE_APP)
    app.setApplicationDisplayName(NOMBRE_VISIBLE)
    app.setApplicationVersion(VERSION)
    app.setWindowIcon(QIcon(str(ASSETS / "icono_app.png")))
    app.setStyleSheet(cargar_estilos())

    if "--verificar" in sys.argv:
        from verificar import ejecutar
        sys.exit(ejecutar())

    controlador = Controlador()
    if not controlador.iniciar():
        sys.exit(0)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
