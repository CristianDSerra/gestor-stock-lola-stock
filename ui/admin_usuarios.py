from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFormLayout, QHBoxLayout, QHeaderView,
    QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout,
)

from ui.widgets import agregar_boton_ver_password
from usuarios import ROLES, GestorUsuarios


def _boton(texto, nombre_objeto, funcion):
    b = QPushButton(texto)
    b.setObjectName(nombre_objeto)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(funcion)
    return b


class DatosUsuarioDialog(QDialog):

    def __init__(self, titulo, usuario_fijo=None, pedir_rol=False, pedir_email=False,
                 email_inicial="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.setMinimumWidth(380)

        self.txt_usuario = QLineEdit(usuario_fijo or "")
        self.txt_usuario.setReadOnly(usuario_fijo is not None)
        self.txt_email = QLineEdit(email_inicial)
        self.txt_email.setPlaceholderText("nombre@dominio.com")
        self.txt_pass = QLineEdit()
        agregar_boton_ver_password(self.txt_pass)
        self.txt_pass2 = QLineEdit()
        agregar_boton_ver_password(self.txt_pass2)
        self.cmb_rol = QComboBox()
        self.cmb_rol.addItems(ROLES)
        self.cmb_rol.setCurrentText("usuario")

        form = QFormLayout()
        form.addRow("Usuario", self.txt_usuario)
        if pedir_email:
            form.addRow("E-mail", self.txt_email)
        form.addRow("Contraseña", self.txt_pass)
        form.addRow("Repetir contraseña", self.txt_pass2)
        if pedir_rol:
            form.addRow("Rol", self.cmb_rol)

        self.lbl_error = QLabel("")
        self.lbl_error.setStyleSheet("color: #b00000;")

        botones = QHBoxLayout()
        botones.addStretch()
        botones.addWidget(_boton("Guardar", "btnOk", self._validar_y_aceptar))
        botones.addWidget(_boton("Cancelar", "btnCancel", self.reject))

        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(self.lbl_error)
        lay.addLayout(botones)

    def _validar_y_aceptar(self):
        if self.txt_pass.text() != self.txt_pass2.text():
            self.lbl_error.setText("Las contraseñas no coinciden.")
            return
        self.usuario = self.txt_usuario.text().strip()
        self.email = self.txt_email.text().strip()
        self.password = self.txt_pass.text()
        self.rol = self.cmb_rol.currentText()
        self.accept()


class SolicitudCuentaDialog(DatosUsuarioDialog):

    def __init__(self, email="", parent=None):
        super().__init__("Solicitar acceso", pedir_email=True, email_inicial=email, parent=parent)
        self.layout().insertWidget(0, QLabel(
            "Ese e-mail no está registrado.\nCompletá los datos: el administrador va a\n"
            "recibir tu pedido y, si lo aprueba, podrás ingresar."))


class AdminUsuariosDialog(QDialog):
    def __init__(self, gestor: GestorUsuarios, parent=None):
        super().__init__(parent)
        self.gestor = gestor
        self.setWindowTitle("Administrar usuarios")
        self.setObjectName("adminUsuarios")
        self.resize(620, 560)

        self.tabla = QTableWidget(0, 3)
        self.tabla.setHorizontalHeaderLabels(["Usuario", "E-mail", "Rol"])
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.SingleSelection)

        botones = QHBoxLayout()
        botones.addWidget(_boton("Agregar", "btnAgregar", self._agregar))
        botones.addWidget(_boton("Cambiar contraseña", "btnAccion", self._cambiar_password))
        botones.addWidget(_boton("Cambiar e-mail", "btnAccion", self._cambiar_email))
        botones.addWidget(_boton("Eliminar", "btnCancel", self._eliminar))
        botones.addStretch()

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"Sesión de administrador: {gestor.sesion['usuario']}"))
        lay.addWidget(self.tabla)
        lay.addLayout(botones)

        self.lbl_solicitudes = QLabel("")
        self.lbl_solicitudes.setStyleSheet("font-weight: bold;")
        self.tabla_sol = QTableWidget(0, 3)
        self.tabla_sol.setHorizontalHeaderLabels(["E-mail", "Usuario pedido", "Fecha"])
        self.tabla_sol.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla_sol.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabla_sol.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla_sol.setSelectionMode(QAbstractItemView.SingleSelection)
        botones_sol = QHBoxLayout()
        botones_sol.addWidget(_boton("Aprobar", "btnOk", self._aprobar))
        botones_sol.addWidget(_boton("Rechazar", "btnCancel", self._rechazar))
        botones_sol.addStretch()
        botones_sol.addWidget(_boton("Cerrar", "btnAccion", self.accept))
        lay.addSpacing(8)
        lay.addWidget(self.lbl_solicitudes)
        lay.addWidget(self.tabla_sol)
        lay.addLayout(botones_sol)

        self._refrescar()

    def _refrescar(self):
        datos = self.gestor.listar_detalle()
        self.tabla.setRowCount(len(datos))
        for fila, (usuario, email, rol) in enumerate(datos):
            self.tabla.setItem(fila, 0, QTableWidgetItem(usuario))
            self.tabla.setItem(fila, 1, QTableWidgetItem(email or "(sin e-mail)"))
            self.tabla.setItem(fila, 2, QTableWidgetItem(rol))

        pedidos = self.gestor.listar_solicitudes()
        self.tabla_sol.setRowCount(len(pedidos))
        for fila, fila_datos in enumerate(pedidos):
            for col, valor in enumerate(fila_datos):
                self.tabla_sol.setItem(fila, col, QTableWidgetItem(valor))
        self.lbl_solicitudes.setText(f"Solicitudes de cuenta pendientes ({len(pedidos)})")

    def _usuario_elegido(self):
        fila = self.tabla.currentRow()
        if fila < 0:
            QMessageBox.information(self, "Atención", "Primero seleccioná un usuario de la lista.")
            return None
        return self.tabla.item(fila, 0).text()

    def _ejecutar(self, accion):
        try:
            accion()
        except (ValueError, PermissionError) as e:
            QMessageBox.warning(self, "No se pudo completar", str(e))
        self._refrescar()

    def _agregar(self):
        dlg = DatosUsuarioDialog("Agregar usuario", pedir_rol=True, pedir_email=True, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._ejecutar(lambda: self.gestor.agregar(dlg.usuario, dlg.password, dlg.rol, dlg.email))

    def _cambiar_email(self):
        usuario = self._usuario_elegido()
        if usuario is None:
            return
        actual = self.tabla.item(self.tabla.currentRow(), 1).text()
        actual = "" if actual.startswith("(") else actual
        email, ok = QInputDialog.getText(self, "Cambiar e-mail", f"Nuevo e-mail de '{usuario}':", text=actual)
        if ok:
            self._ejecutar(lambda: self.gestor.cambiar_email(usuario, email))

    def _solicitud_elegida(self):
        fila = self.tabla_sol.currentRow()
        if fila < 0:
            QMessageBox.information(self, "Atención", "Primero seleccioná una solicitud de la lista.")
            return None
        return self.tabla_sol.item(fila, 0).text()

    def _aprobar(self):
        email = self._solicitud_elegida()
        if email and QMessageBox.question(
                self, "Aprobar", f"¿Crear la cuenta para {email}?") == QMessageBox.Yes:
            self._ejecutar(lambda: self.gestor.aprobar_solicitud(email))

    def _rechazar(self):
        email = self._solicitud_elegida()
        if email and QMessageBox.question(
                self, "Rechazar", f"¿Rechazar el pedido de {email}?") == QMessageBox.Yes:
            self._ejecutar(lambda: self.gestor.rechazar_solicitud(email))

    def _cambiar_password(self):
        usuario = self._usuario_elegido()
        if usuario is None:
            return
        dlg = DatosUsuarioDialog("Cambiar contraseña", usuario_fijo=usuario, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._ejecutar(lambda: self.gestor.cambiar_password(usuario, dlg.password))

    def _eliminar(self):
        usuario = self._usuario_elegido()
        if usuario is None:
            return
        r = QMessageBox.question(self, "Confirmar", f"¿Eliminar al usuario '{usuario}'?")
        if r == QMessageBox.Yes:
            self._ejecutar(lambda: self.gestor.eliminar(usuario))
