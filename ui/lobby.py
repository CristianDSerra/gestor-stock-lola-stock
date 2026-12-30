from pathlib import Path

from PySide6.QtCore import QMargins, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from ui.widgets import agregar_boton_ver_password

from rutas import ASSETS, NOMBRE_VISIBLE


class OutlinedLabel(QLabel):

    def __init__(self, text="", size=40, parent=None):
        super().__init__(text, parent)
        fuente = QFont("Roboto", size)
        fuente.setBold(True)
        self.setFont(fuente)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(int(size * 2))

    def sizeHint(self):
        return self.fontMetrics().boundingRect(self.text()).size().grownBy(QMargins(0, 0, 12, 12))

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fm = self.fontMetrics()
        x = (self.width() - fm.horizontalAdvance(self.text())) / 2
        y = (self.height() + fm.ascent() - fm.descent()) / 2
        trazo = QPainterPath()
        trazo.setFillRule(Qt.WindingFill)
        trazo.addText(x, y, self.font(), self.text())
        p.setPen(QPen(QColor("black"), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(trazo)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("white"))
        p.drawPath(trazo)


class LobbyWindow(QWidget):
    login_solicitado = Signal(str, str)
    olvido_contrasena = Signal(str)
    solicitar_cuenta = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("lobby")
        self.setWindowTitle(NOMBRE_VISIBLE)
        self.setWindowIcon(QPixmap(str(ASSETS / "icono_app.png")))
        self.resize(820, 700)
        self.setMinimumSize(700, 640)
        self._construir_ui()

    def _construir_ui(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(40, 25, 40, 25)

        superior = QHBoxLayout()
        superior.addStretch()
        logo = QLabel()
        logo.setPixmap(
            QPixmap(str(ASSETS / "gestor_de_stock.png")).scaledToHeight(230, Qt.SmoothTransformation)
        )
        superior.addWidget(logo)
        superior.addStretch()
        raiz.addLayout(superior)
        raiz.addStretch()

        raiz.addWidget(self._etiqueta("Usuario/Email"))
        self.txt_usuario = QLineEdit()
        self.txt_usuario.setFixedWidth(300)
        self.txt_usuario.setPlaceholderText("usuario o nombre@dominio.com")
        self.txt_usuario.returnPressed.connect(lambda: self.txt_password.setFocus())
        raiz.addWidget(self.txt_usuario, alignment=Qt.AlignHCenter)
        raiz.addSpacing(8)

        raiz.addWidget(self._etiqueta("Contraseña"))
        self.txt_password = QLineEdit()
        agregar_boton_ver_password(self.txt_password)
        self.txt_password.setFixedWidth(300)
        self.txt_password.returnPressed.connect(self._ingresar)
        raiz.addWidget(self.txt_password, alignment=Qt.AlignHCenter)

        self.lbl_mensaje = QLabel("")
        self.lbl_mensaje.setAlignment(Qt.AlignCenter)
        self.lbl_mensaje.setMinimumHeight(24)
        raiz.addWidget(self.lbl_mensaje)

        self.btn_ingresar = QPushButton("Ingresar")
        self.btn_ingresar.setObjectName("btnIngresar")
        self.btn_ingresar.setFixedSize(300, 50)
        self.btn_ingresar.setCursor(Qt.PointingHandCursor)
        self.btn_ingresar.clicked.connect(self._ingresar)
        raiz.addWidget(self.btn_ingresar, alignment=Qt.AlignHCenter)
        raiz.addSpacing(10)

        inferior = QHBoxLayout()
        self.btn_olvido = QPushButton("¿Olvidó su Contraseña?")
        self.btn_olvido.setObjectName("btnLink")
        self.btn_olvido.setFlat(True)
        self.btn_olvido.setCursor(Qt.PointingHandCursor)
        self.btn_olvido.clicked.connect(self._olvido)
        inferior.addWidget(self.btn_olvido, alignment=Qt.AlignBottom)
        self.btn_solicitar = QPushButton("¿No tiene cuenta? Solicitar acceso")
        self.btn_solicitar.setObjectName("btnLink")
        self.btn_solicitar.setFlat(True)
        self.btn_solicitar.setCursor(Qt.PointingHandCursor)
        self.btn_solicitar.clicked.connect(lambda: self.solicitar_cuenta.emit(self.txt_usuario.text().strip()))
        inferior.addWidget(self.btn_solicitar, alignment=Qt.AlignBottom)
        inferior.addStretch()

        escudo = QLabel()
        escudo.setPixmap(QPixmap(str(ASSETS / "lola_stock.png")).scaledToHeight(90, Qt.SmoothTransformation))
        inferior.addWidget(escudo)
        raiz.addLayout(inferior)

    @staticmethod
    def _etiqueta(texto):
        lbl = QLabel(texto)
        lbl.setObjectName("lobbyEtiqueta")
        lbl.setAlignment(Qt.AlignCenter)
        return lbl

    def _ingresar(self):
        self.lbl_mensaje.clear()
        self.login_solicitado.emit(self.txt_usuario.text().strip(), self.txt_password.text())

    def _olvido(self):
        self.lbl_mensaje.clear()
        self.olvido_contrasena.emit(self.txt_usuario.text().strip())

    def mostrar_mensaje(self, texto: str, error: bool = True):
        color = "#b00000" if error else "#0a6b0a"
        self.lbl_mensaje.setStyleSheet(f"color: {color}; font-size: 13px;")
        self.lbl_mensaje.setText(texto)

    def set_olvido_habilitado(self, habilitado: bool):
        self.btn_olvido.setEnabled(habilitado)

    def foco_password(self):
        self.txt_password.selectAll()
        self.txt_password.setFocus()

    def limpiar(self):
        self.txt_usuario.clear()
        self.txt_password.clear()
        self.lbl_mensaje.clear()
        self.txt_usuario.setFocus()
