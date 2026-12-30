from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout,
)

import backup
from repositorio import ErrorDatos
from rutas import ASSETS, BACKUPS
from ui.formularios import confirmar_datos


class BackupDialog(QDialog):
    def __init__(self, repo, usuario, al_restaurar=None, carpeta=None, parent=None):
        super().__init__(parent)
        self.repo, self.usuario, self.al_restaurar = repo, usuario, al_restaurar
        self.carpeta = carpeta or BACKUPS
        self.setWindowTitle("Backup y restauración")
        self.setWindowIcon(QIcon(str(ASSETS / "icono_app.png")))
        self.resize(760, 480)

        explicacion = QLabel(
            "Un backup es una copia de todos los Productos y Proveedores. Si algo sale mal, "
            "elegí un backup y apretá «Restaurar» para volver a ese momento.\n"
            "Antes de restaurar se guarda solo una copia de lo actual, por si querés deshacerlo.")
        explicacion.setWordWrap(True)

        self.tabla = QTableWidget(0, 5)
        self.tabla.setHorizontalHeaderLabels(["Fecha y hora", "Tipo", "Usuario", "Productos", "Proveedores"])
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.verticalHeader().hide()
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabla.itemSelectionChanged.connect(self._actualizar_botones)

        self.lbl_estado = QLabel("")

        self.btn_crear = self._boton("Crear backup ahora", "btnAgregar", self._crear)
        self.btn_restaurar = self._boton("Restaurar", "btnModificar", self._restaurar)
        self.btn_eliminar = self._boton("Eliminar", "btnCancel", self._eliminar)
        btn_carpeta = self._boton("Abrir carpeta", "btnAccion", self._abrir_carpeta)
        btn_cerrar = self._boton("Cerrar", "btnAccion", self.accept)

        botones = QHBoxLayout()
        for b in (self.btn_crear, self.btn_restaurar, self.btn_eliminar, btn_carpeta):
            botones.addWidget(b)
        botones.addStretch()
        botones.addWidget(btn_cerrar)

        lay = QVBoxLayout(self)
        lay.addWidget(explicacion)
        lay.addWidget(self.tabla, 1)
        lay.addWidget(self.lbl_estado)
        lay.addLayout(botones)
        self._refrescar()

    @staticmethod
    def _boton(texto, estilo, funcion):
        b = QPushButton(texto)
        b.setObjectName(estilo)
        b.setCursor(Qt.PointingHandCursor)
        b.setAutoDefault(False)
        b.clicked.connect(funcion)
        return b

    def _refrescar(self):
        self._backups = backup.listar_backups(self.carpeta)
        self.tabla.setRowCount(len(self._backups))
        for fila, b in enumerate(self._backups):
            valores = (b.fecha.strftime("%d/%m/%Y %H:%M:%S"), b.motivo_texto, b.usuario or "-",
                       str(b.n_productos), str(b.n_proveedores))
            for col, v in enumerate(valores):
                item = QTableWidgetItem(v)
                if col >= 3:
                    item.setTextAlignment(Qt.AlignCenter)
                self.tabla.setItem(fila, col, item)
        self._actualizar_botones()

    def _elegido(self):
        fila = self.tabla.currentRow()
        return self._backups[fila] if 0 <= fila < len(self._backups) and self.tabla.selectedItems() else None

    def _actualizar_botones(self):
        hay = self._elegido() is not None
        self.btn_restaurar.setEnabled(hay)
        self.btn_eliminar.setEnabled(hay)

    def _aviso(self, texto, error=False):
        self.lbl_estado.setStyleSheet("color: #b00000;" if error else "color: #006400;")
        self.lbl_estado.setText(texto)

    def _crear(self):
        try:
            ruta = backup.crear_backup(self.repo, "manual", self.usuario, self.carpeta)
        except (ErrorDatos, OSError) as e:
            self._aviso(f"No se pudo crear el backup: {e}", error=True)
            return
        self._refrescar()
        self._aviso(f"Backup creado: {ruta.name}")

    def _restaurar(self):
        b = self._elegido()
        if b is None:
            return
        try:
            actuales = (len(self.repo.listar_productos()), len(self.repo.listar_proveedores()))
        except ErrorDatos as e:
            self._aviso(str(e), error=True)
            return
        texto = (f"¿Restaurar el backup del {b.fecha:%d/%m/%Y %H:%M}?\n\n"
                 f"Se van a REEMPLAZAR los datos actuales ({actuales[0]} productos y {actuales[1]} proveedores) "
                 f"por los del backup ({b.n_productos} productos y {b.n_proveedores} proveedores).\n"
                 "Antes se guarda una copia de lo actual para poder deshacerlo.")
        if not confirmar_datos(self, texto):
            return
        try:
            previo = backup.restaurar_backup(self.repo, b.ruta, self.usuario, self.carpeta)
        except (ErrorDatos, OSError) as e:
            QMessageBox.critical(self, "No se pudo restaurar", f"{e}\n\nLos datos actuales no se modificaron.")
            self._refrescar()
            return
        self._refrescar()
        self._aviso("Restauración lista. Los datos volvieron al backup elegido "
                    f"(copia de lo anterior: {previo.name}).")
        if self.al_restaurar:
            self.al_restaurar()

    def _eliminar(self):
        b = self._elegido()
        if b is None:
            return
        if not confirmar_datos(self, f"¿Eliminar el backup del {b.fecha:%d/%m/%Y %H:%M}?\nEsta acción no se puede deshacer."):
            return
        try:
            b.ruta.unlink()
        except OSError as e:
            self._aviso(f"No se pudo eliminar: {e}", error=True)
            return
        self._refrescar()
        self._aviso("Backup eliminado.")

    def _abrir_carpeta(self):
        self.carpeta.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.carpeta)))
