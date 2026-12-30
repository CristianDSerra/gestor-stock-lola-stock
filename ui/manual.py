from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QSpinBox, QVBoxLayout,
)

from rutas import ASSETS

ARCHIVO_MANUAL = ASSETS / "manual_usuario.pdf"
ZOOM_PASO = 1.25


class ManualDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manual de usuario")
        self.setWindowIcon(QIcon(str(ASSETS / "icono_app.png")))
        self.resize(900, 700)
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)

        self.doc = QPdfDocument(self)
        self.visor = QPdfView(self)
        self.visor.setDocument(self.doc)
        self.visor.setPageMode(QPdfView.PageMode.MultiPage)
        self.visor.setZoomMode(QPdfView.ZoomMode.FitToWidth)

        barra = QHBoxLayout()
        barra.addWidget(self._boton("−", self._alejar, "Achicar"))
        barra.addWidget(self._boton("+", self._acercar, "Agrandar"))
        barra.addWidget(self._boton("Ajustar al ancho", self._ajustar_ancho))
        barra.addStretch()
        barra.addWidget(self._boton("◀", self._anterior, "Página anterior"))
        self.spin = QSpinBox()
        self.spin.setMinimum(1)
        self.spin.valueChanged.connect(self._ir_a_pagina)
        barra.addWidget(self.spin)
        self.lbl_total = QLabel("de 0")
        barra.addWidget(self.lbl_total)
        barra.addWidget(self._boton("▶", self._siguiente, "Página siguiente"))

        lay = QVBoxLayout(self)
        lay.addLayout(barra)
        lay.addWidget(self.visor, 1)

        self.visor.pageNavigator().currentPageChanged.connect(self._pagina_cambio)
        self.cargado = self._cargar()

    @staticmethod
    def _boton(texto, funcion, ayuda=""):
        b = QPushButton(texto)
        b.setObjectName("btnAccion")
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(ayuda)
        b.clicked.connect(funcion)
        return b

    def _cargar(self) -> bool:
        if not ARCHIVO_MANUAL.exists():
            QMessageBox.warning(self, "Manual de usuario", "No se encontró el archivo del manual.")
            return False
        if self.doc.load(str(ARCHIVO_MANUAL)) != QPdfDocument.Error.None_:
            QMessageBox.warning(self, "Manual de usuario", "No se pudo abrir el archivo del manual (PDF).")
            return False
        self.spin.setMaximum(max(1, self.doc.pageCount()))
        self.lbl_total.setText(f"de {self.doc.pageCount()}")
        return True

    def _acercar(self):
        self._zoom(ZOOM_PASO)

    def _alejar(self):
        self._zoom(1 / ZOOM_PASO)

    def _zoom(self, factor):
        self.visor.setZoomMode(QPdfView.ZoomMode.Custom)
        self.visor.setZoomFactor(max(0.2, min(5.0, self.visor.zoomFactor() * factor)))

    def _ajustar_ancho(self):
        self.visor.setZoomMode(QPdfView.ZoomMode.FitToWidth)

    def _ir_a_pagina(self, numero):
        self.visor.pageNavigator().jump(numero - 1, self.visor.pageNavigator().currentLocation(), 0)

    def _pagina_cambio(self, pagina):
        self.spin.blockSignals(True)
        self.spin.setValue(pagina + 1)
        self.spin.blockSignals(False)

    def _anterior(self):
        self.spin.setValue(self.spin.value() - 1)

    def _siguiente(self):
        self.spin.setValue(self.spin.value() + 1)

    def exec(self):
        return super().exec() if self.cargado else 0
