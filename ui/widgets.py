from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QToolButton

from rutas import ASSETS

TAMANO_ICONO = 26


def agregar_boton_ver_password(campo: QLineEdit) -> QToolButton:
    icono_oculta = QIcon(str(ASSETS / "ojo_cerrado.png"))
    icono_visible = QIcon(str(ASSETS / "ojo_abierto.png"))

    campo.setEchoMode(QLineEdit.Password)

    boton = QToolButton(campo)
    boton.setCheckable(True)
    boton.setIcon(icono_oculta)
    boton.setIconSize(QSize(TAMANO_ICONO, TAMANO_ICONO))
    boton.setCursor(Qt.PointingHandCursor)
    boton.setFocusPolicy(Qt.NoFocus)
    boton.setToolTip("Mostrar contraseña")
    boton.setStyleSheet("QToolButton { border: none; background: transparent; padding: 0 4px; }")

    capa = QHBoxLayout(campo)
    capa.setContentsMargins(0, 0, 2, 0)
    capa.addStretch()
    capa.addWidget(boton)
    campo.setTextMargins(0, 0, TAMANO_ICONO + 10, 0)

    def alternar(visible: bool):
        if visible:
            campo.setEchoMode(QLineEdit.Normal)
            boton.setIcon(icono_visible)
            boton.setToolTip("Ocultar contraseña")
        else:
            campo.setEchoMode(QLineEdit.Password)
            boton.setIcon(icono_oculta)
            boton.setToolTip("Mostrar contraseña")

    boton.toggled.connect(alternar)
    return boton


from datetime import date, datetime

from PySide6.QtCore import QDate, QLocale
from PySide6.QtWidgets import QCalendarWidget, QDoubleSpinBox, QLabel, QSpinBox

from ui.iconos import icono_ayuda, icono_calendario

LOCALE_AR = QLocale(QLocale.Spanish, QLocale.Argentina)


class CampoFecha(QLineEdit):

    def __init__(self, fecha_inicial: date = None, parent=None):
        super().__init__(parent)
        self.setInputMask("00/00/0000")
        self.set_fecha(fecha_inicial or date.today())
        self.boton = QToolButton()
        self.boton.setIcon(icono_calendario())
        self.boton.setIconSize(QSize(28, 28))
        self.boton.setCursor(Qt.PointingHandCursor)
        self.boton.setFocusPolicy(Qt.NoFocus)
        self.boton.setToolTip("Elegir fecha en el calendario")
        self.boton.setStyleSheet("QToolButton { border: none; background: transparent; }")
        self.boton.clicked.connect(self._abrir_calendario)

    def set_fecha(self, f: date):
        self.setText(f.strftime("%d/%m/%Y"))

    def fecha(self):
        try:
            return datetime.strptime(self.text(), "%d/%m/%Y").date()
        except ValueError:
            return None

    def _abrir_calendario(self):
        cal = QCalendarWidget()
        cal.setWindowFlags(Qt.Popup)
        cal.setLocale(LOCALE_AR)
        cal.setFirstDayOfWeek(Qt.Monday)
        cal.setGridVisible(True)
        cal.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        actual = self.fecha()
        if actual:
            cal.setSelectedDate(QDate(actual.year, actual.month, actual.day))
        cal.clicked.connect(lambda q: self._elegir(q, cal))
        self._calendario = cal
        cal.move(self.boton.mapToGlobal(self.boton.rect().bottomLeft()))
        cal.show()

    def _elegir(self, q: QDate, cal):
        self.set_fecha(date(q.year(), q.month(), q.day()))
        cal.close()


class SpinPrecio(QDoubleSpinBox):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLocale(LOCALE_AR)
        self.setDecimals(2)
        self.setRange(0, 9_999_999.99)
        self.setSingleStep(10)
        self.setAlignment(Qt.AlignRight)
        self.setGroupSeparatorShown(False)

    def textFromValue(self, valor):
        texto = f"{valor:.2f}"
        return texto[:-3] if texto.endswith(".00") else texto.replace(".", ",")


class SpinId(QSpinBox):

    def textFromValue(self, valor):
        return f"{valor:02d}"


def etiqueta_ayuda(texto: str) -> QLabel:
    lbl = QLabel()
    lbl.setPixmap(icono_ayuda().pixmap(24, 24))
    lbl.setToolTip(texto)
    lbl.setCursor(Qt.WhatsThisCursor)
    return lbl
