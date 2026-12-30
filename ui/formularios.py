from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractSpinBox, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from modelos import Producto, Proveedor
from repositorio import ErrorDatos
from ui.widgets import CampoFecha, SpinId, SpinPrecio, etiqueta_ayuda

from rutas import ASSETS, NOMBRE_VISIBLE
ANCHO_CAMPO = 220
ASTERISCO = '<span style="color:#d00000;">*</span>'


def confirmar_datos(parent, texto=None) -> bool:
    caja = QMessageBox(parent)
    caja.setWindowTitle("Confirmar")
    caja.setIconPixmap(QPixmap(str(ASSETS / "alerta_confirmar.png")))
    caja.setText(texto or "¿Está seguro que quiere confirmar los datos?")
    si = QPushButton("Sí"); si.setObjectName("btnOk")
    no = QPushButton("No"); no.setObjectName("btnCancel")
    caja.addButton(si, QMessageBox.AcceptRole)
    caja.addButton(no, QMessageBox.RejectRole)
    caja.setDefaultButton(si)
    caja.exec()
    return caja.clickedButton() is si


def numero_a_texto(valor) -> str:
    if valor is None:
        return ""
    return str(int(valor)) if float(valor).is_integer() else str(valor).replace(".", ",")


def texto_a_numero(texto, nombre_campo, campo, obligatorio=False, por_defecto=0.0):
    texto = texto.strip().replace(",", ".")
    if not texto:
        if obligatorio:
            raise ErrorDatos(f"{nombre_campo} es obligatoria.", campo)
        return por_defecto
    try:
        return float(texto)
    except ValueError:
        raise ErrorDatos(f"{nombre_campo} tiene que ser un número.", campo)


class FormularioBase(QDialog):
    ENTIDAD = ""
    TEXTO_ACEPTAR = "Guardar"
    BOTONES_EN_ESQUINA = False
    VERBO = None
    ALTO, ALTO_MIN = 660, 520
    NOTA = ""
    PEDIR_CONFIRMACION = True

    def __init__(self, repo, registro=None, parent=None):
        super().__init__(parent)
        self.repo = repo
        self.registro = registro
        self.modificando = registro is not None
        self.id_guardado = None
        self._campos = {}
        self.setObjectName("formulario")
        self.setWindowTitle(NOMBRE_VISIBLE)
        self.setWindowIcon(QIcon(str(ASSETS / "icono_app.png")))
        self.setModal(True)
        self.resize(830, self.ALTO)
        self.setMinimumSize(700, self.ALTO_MIN)
        self._armar()

    def _armar(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        barra = QFrame(); barra.setObjectName("barraSuperior"); barra.setFixedHeight(90)
        lay_barra = QHBoxLayout(barra); lay_barra.setContentsMargins(16, 4, 16, 4)
        escudo = QLabel()
        escudo.setPixmap(QPixmap(str(ASSETS / "lola_stock.png")).scaledToHeight(80, Qt.SmoothTransformation))
        lay_barra.addWidget(escudo); lay_barra.addStretch()
        raiz.addWidget(barra)

        cuerpo = QVBoxLayout(); cuerpo.setContentsMargins(30, 10, 30, 14)
        verbo = self.VERBO or ("Modificar" if self.modificando else "Agregar")
        self.lbl_titulo = QLabel(f"{verbo} {self.ENTIDAD}")
        self.lbl_titulo.setObjectName("tituloVentana")
        self.lbl_titulo.setAlignment(Qt.AlignCenter)
        cuerpo.addWidget(self.lbl_titulo)
        if self.NOTA:
            nota = QLabel(self.NOTA)
            nota.setAlignment(Qt.AlignCenter); nota.setWordWrap(True)
            cuerpo.addWidget(nota)
        cuerpo.addStretch(1)

        self.grilla = QGridLayout()
        self.grilla.setHorizontalSpacing(14); self.grilla.setVerticalSpacing(13)
        self._crear_campos()
        centrado = QHBoxLayout(); centrado.addStretch(); centrado.addLayout(self.grilla); centrado.addStretch()
        cuerpo.addLayout(centrado)

        self.lbl_error = QLabel("")
        self.lbl_error.setObjectName("errorForm")
        self.lbl_error.setAlignment(Qt.AlignCenter); self.lbl_error.setWordWrap(True)
        cuerpo.addSpacing(8); cuerpo.addWidget(self.lbl_error); cuerpo.addStretch(1)

        self.btn_aceptar = QPushButton(self.TEXTO_ACEPTAR)
        self.btn_aceptar.setObjectName("btnOk"); self.btn_aceptar.setDefault(True)
        self.btn_aceptar.clicked.connect(self._aceptar)
        self.btn_cancelar = QPushButton("Cancelar")
        self.btn_cancelar.setObjectName("btnCancel"); self.btn_cancelar.setAutoDefault(False)
        self.btn_cancelar.clicked.connect(self.reject)
        for b in (self.btn_aceptar, self.btn_cancelar):
            b.setMinimumSize(110, 36); b.setCursor(Qt.PointingHandCursor)
        botones = QHBoxLayout()
        botones.addStretch(); botones.addWidget(self.btn_aceptar)
        botones.addSpacing(12); botones.addWidget(self.btn_cancelar)
        if not self.BOTONES_EN_ESQUINA:
            botones.addSpacing(110)
        cuerpo.addLayout(botones)
        raiz.addLayout(cuerpo, stretch=1)

        inferior = QFrame(); inferior.setObjectName("barraInferior"); inferior.setFixedHeight(24)
        raiz.addWidget(inferior)

    def _crear_campos(self):
        raise NotImplementedError

    def _etiqueta(self, html):
        lbl = QLabel(html)
        lbl.setObjectName("etiquetaForm"); lbl.setTextFormat(Qt.RichText)
        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        return lbl

    def _fila(self, n, html, widget, nombre, extra=None):
        self.grilla.addWidget(self._etiqueta(html), n, 0)
        self.grilla.addWidget(widget, n, 1, Qt.AlignLeft | Qt.AlignVCenter)
        if extra is not None:
            self.grilla.addWidget(extra, n, 2, Qt.AlignLeft | Qt.AlignVCenter)
        self._campos[nombre] = widget

    def _texto(self, valor=""):
        campo = QLineEdit(valor); campo.setFixedWidth(ANCHO_CAMPO)
        return campo

    def _spin_id(self, valor, bloquear=None):
        bloquear = self.modificando if bloquear is None else bloquear
        spin = SpinId()
        spin.setRange(1, 999999); spin.setValue(valor)
        spin.setAlignment(Qt.AlignCenter); spin.setFixedWidth(90)
        if bloquear:
            spin.setReadOnly(True)
            spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
            spin.setProperty("bloqueado", True)
            spin.setToolTip("El Nº de ID no se puede cambiar al modificar")
        return spin

    def _aceptar(self):
        self.lbl_error.clear()
        try:
            dato = self._leer()
            self._validar(dato)
        except ErrorDatos as e:
            self._mostrar_error(e); return
        if self.PEDIR_CONFIRMACION and not confirmar_datos(self, self._texto_confirmacion(dato)):
            return
        try:
            self._guardar(dato)
        except ErrorDatos as e:
            self._mostrar_error(e); return
        self.id_guardado = dato.id
        self.accept()

    def _mostrar_error(self, error: ErrorDatos):
        self.lbl_error.setText(str(error))
        campo = self._campos.get(error.campo)
        if campo is not None:
            campo.setFocus()

    def _texto_confirmacion(self, dato):
        return None

    def _leer(self): raise NotImplementedError
    def _validar(self, dato): raise NotImplementedError
    def _guardar(self, dato): raise NotImplementedError


class ProductoDialog(FormularioBase):
    ENTIDAD = "Producto"
    TEXTO_ACEPTAR = "Guardar"

    def _crear_campos(self):
        self._prov_nuevo = None
        p = self.registro
        self.spin_id = self._spin_id(p.id if p else self.repo.siguiente_id_producto())
        self.txt_nombre = self._texto(p.nombre if p else "")
        self.txt_cantidad = self._texto(numero_a_texto(p.cantidad) if p else "")
        self.txt_alerta = self._texto(numero_a_texto(p.alerta) if p else "")
        self.spin_precio = SpinPrecio(); self.spin_precio.setFixedWidth(130)
        self.spin_precio.setValue(p.precio if p else 0)
        self.txt_fecha = CampoFecha(p.ultima_reposicion if p else None)
        self.txt_fecha.setFixedWidth(ANCHO_CAMPO)

        self.cmb_proveedor = QComboBox(); self.cmb_proveedor.setFixedWidth(ANCHO_CAMPO)
        self.cmb_proveedor.setEditable(True)
        self.cmb_proveedor.setInsertPolicy(QComboBox.NoInsert)
        for prov in sorted(self.repo.listar_proveedores(), key=lambda x: x.nombre.lower()):
            self.cmb_proveedor.addItem(prov.nombre, prov.id)
        self.cmb_proveedor.lineEdit().setPlaceholderText("Elegí o escribí uno")
        self.cmb_proveedor.setCurrentIndex(
            self.cmb_proveedor.findData(p.proveedor_id) if p and p.proveedor_id is not None else -1)
        if not (p and p.proveedor_id is not None):
            self.cmb_proveedor.setEditText("")

        self.btn_nuevo_prov = QPushButton()
        self.btn_nuevo_prov.setObjectName("btnAgregar")
        self.btn_nuevo_prov.setIcon(QIcon(str(ASSETS / "btn_agregar.png")))
        self.btn_nuevo_prov.setFixedSize(34, 30)
        self.btn_nuevo_prov.setCursor(Qt.PointingHandCursor)
        self.btn_nuevo_prov.setToolTip("Agregar un proveedor nuevo")
        self.btn_nuevo_prov.setAutoDefault(False)
        self.btn_nuevo_prov.clicked.connect(lambda: self._abrir_proveedor_nuevo())
        ayuda = etiqueta_ayuda("Elegí el distribuidor de la lista o escribí uno nuevo.\n"
                               "Si no existe, se abre una ventana para cargarlo y se guarda junto con el producto.")
        extra = QWidget()
        lay_extra = QHBoxLayout(extra); lay_extra.setContentsMargins(0, 0, 0, 0); lay_extra.setSpacing(8)
        lay_extra.addWidget(self.btn_nuevo_prov); lay_extra.addWidget(ayuda)
        self._fila(0, f"Nº de ID{ASTERISCO}", self.spin_id, "id")
        self._fila(1, f"Nombre del Producto{ASTERISCO}", self.txt_nombre, "nombre")
        self._fila(2, "Cantidad en Stock", self.txt_cantidad, "cantidad")
        self._fila(3, f'<span style="color:#d00000;">Alerta</span> de Stock{ASTERISCO}', self.txt_alerta, "alerta")
        self._fila(4, 'Precio x Kg./Unid. <span style="font-size:22px;">$</span>', self.spin_precio, "precio")
        self._fila(5, "Fecha de Carga", self.txt_fecha, "fecha", extra=self.txt_fecha.boton)
        self._fila(6, "Distribuidor", self.cmb_proveedor, "proveedor", extra=extra)

    def _indice_proveedor(self, nombre):
        return self.cmb_proveedor.findText(nombre.strip(), Qt.MatchFixedString)

    def _abrir_proveedor_nuevo(self, nombre="") -> bool:
        nombre = nombre or self.cmb_proveedor.currentText().strip()
        dlg = ProveedorDialog(self.repo, None, self, diferido=True, nombre_inicial=nombre,
                              id_inicial=self._id_proveedor_libre())
        if dlg.exec() != QDialog.Accepted:
            return False
        if self._prov_nuevo is not None:
            self.cmb_proveedor.removeItem(self._indice_proveedor(self._prov_nuevo.nombre))
        self._prov_nuevo = dlg.proveedor_resultado
        self.cmb_proveedor.addItem(self._prov_nuevo.nombre, self._prov_nuevo.id)
        self.cmb_proveedor.setCurrentIndex(self.cmb_proveedor.count() - 1)
        self.lbl_error.clear()
        return True

    def _id_proveedor_libre(self):
        return self.repo.siguiente_id_proveedor()

    def _resolver_proveedor(self) -> bool:
        texto = self.cmb_proveedor.currentText().strip()
        if not texto:
            if self.cmb_proveedor.count() == 0:
                self.lbl_error.setText("Todavía no hay proveedores: cargá el primero en la ventana que se abre.")
                return self._abrir_proveedor_nuevo()
            return True
        if self._indice_proveedor(texto) >= 0:
            return True
        r = QMessageBox.question(
            self, "Proveedor nuevo",
            f"El proveedor «{texto}» no existe.\n\n¿Querés cargarlo ahora? "
            "Se guardará junto con el producto.")
        return r == QMessageBox.Yes and self._abrir_proveedor_nuevo(texto)

    def _aceptar(self):
        if not self._resolver_proveedor():
            return
        super()._aceptar()

    def _proveedor_pendiente(self):
        if self._prov_nuevo is not None and \
                self.cmb_proveedor.currentText().strip().lower() == self._prov_nuevo.nombre.strip().lower():
            return self._prov_nuevo
        return None

    def _texto_confirmacion(self, dato):
        nuevo = self._proveedor_pendiente()
        if nuevo is None:
            return None
        return ("¿Está seguro que quiere confirmar los datos?\n"
                f"Se va a agregar también el proveedor nuevo «{nuevo.nombre}».")

    def _leer(self) -> Producto:
        fecha = self.txt_fecha.fecha()
        if fecha is None:
            raise ErrorDatos("La fecha no es válida. Usá el formato dd/mm/aaaa (por ejemplo 02/11/2022).", "fecha")
        indice = self._indice_proveedor(self.cmb_proveedor.currentText())
        return Producto(
            id=self.spin_id.value(),
            nombre=self.txt_nombre.text().strip(),
            cantidad=texto_a_numero(self.txt_cantidad.text(), "La cantidad en stock", "cantidad", por_defecto=0.0),
            alerta=texto_a_numero(self.txt_alerta.text(), "La alerta de stock", "alerta", obligatorio=True),
            precio=self.spin_precio.value(),
            proveedor_id=self.cmb_proveedor.itemData(indice) if indice >= 0 else None,
            proveedor=self.cmb_proveedor.itemText(indice) if indice >= 0 else "",
            ultima_reposicion=fecha,
        )

    def _validar(self, p):
        nuevo_prov = self._proveedor_pendiente()
        if nuevo_prov is not None:
            self.repo.validar_proveedor(nuevo_prov, nuevo=True)
        self.repo.validar_producto(p, nuevo=not self.modificando, proveedor_extra=nuevo_prov)

    def _guardar(self, p):
        nuevo_prov = self._proveedor_pendiente()
        if nuevo_prov is not None:
            self.repo.guardar_producto_con_proveedor(nuevo_prov, p, nuevo=not self.modificando)
        else:
            (self.repo.modificar_producto if self.modificando else self.repo.agregar_producto)(p)


class ProveedorDialog(FormularioBase):
    ENTIDAD = "Proveedor"
    TEXTO_ACEPTAR = "Aceptar"
    BOTONES_EN_ESQUINA = True
    ALTO, ALTO_MIN = 560, 470

    def __init__(self, repo, registro=None, parent=None, diferido=False, nombre_inicial="", id_inicial=None):
        self.diferido = diferido
        self.nombre_inicial = nombre_inicial
        self.id_inicial = id_inicial
        self.proveedor_resultado = None
        if diferido:
            self.PEDIR_CONFIRMACION = False
            self.NOTA = ("Este proveedor no existe todavía.\nSe va a guardar junto con el producto.")
        super().__init__(repo, registro, parent)

    def _crear_campos(self):
        p = self.registro
        self.spin_id = self._spin_id(p.id if p else (self.id_inicial or self.repo.siguiente_id_proveedor()))
        self.txt_nombre = self._texto(p.nombre if p else self.nombre_inicial)
        self.txt_direccion = self._texto(p.direccion if p else "")
        self.txt_email = self._texto(p.email if p else "")
        self.txt_telefono = self._texto(p.telefono if p else "")
        self._fila(0, f"Nº de ID{ASTERISCO}", self.spin_id, "id")
        self._fila(1, f"Nombre del Proveedor{ASTERISCO}", self.txt_nombre, "nombre")
        self._fila(2, "Dirección", self.txt_direccion, "direccion")
        self._fila(3, "E-Mail", self.txt_email, "email")
        self._fila(4, "Teléfono", self.txt_telefono, "telefono")

    def _leer(self) -> Proveedor:
        return Proveedor(id=self.spin_id.value(), nombre=self.txt_nombre.text().strip(),
                         direccion=self.txt_direccion.text().strip(), email=self.txt_email.text().strip(),
                         telefono=self.txt_telefono.text().strip())

    def _validar(self, p):
        self.repo.validar_proveedor(p, nuevo=not self.modificando)

    def _guardar(self, p):
        if self.diferido:
            self.proveedor_resultado = p
            return
        (self.repo.modificar_proveedor if self.modificando else self.repo.agregar_proveedor)(p)


class EliminarBase(FormularioBase):
    TEXTO_ACEPTAR = "Aceptar"
    BOTONES_EN_ESQUINA = True
    VERBO = "Eliminar"
    ALTO, ALTO_MIN = 560, 470

    def __init__(self, repo, registro, parent=None):
        super().__init__(repo, registro, parent)
        self._cargar_registro()

    def _buscar(self, id_):
        raise NotImplementedError

    def _mostrar_datos(self, registro):
        raise NotImplementedError

    def _cargar_registro(self):
        registro = self._buscar(self.spin_id.value())
        self.lbl_error.setText("" if registro else f"No existe ningún {self.ENTIDAD.lower()} con ese Nº de ID.")
        self._mostrar_datos(registro)
        self.btn_aceptar.setEnabled(registro is not None)

    def _solo_lectura(self, valor=""):
        campo = self._texto(valor)
        campo.setReadOnly(True)
        campo.setProperty("bloqueado", True)
        return campo

    def _leer(self):
        registro = self._buscar(self.spin_id.value())
        if registro is None:
            raise ErrorDatos(f"No existe ningún {self.ENTIDAD.lower()} con ese Nº de ID.", "id")
        return registro


class EliminarProductoDialog(EliminarBase):
    ENTIDAD = "Producto"

    def _crear_campos(self):
        p = self.registro
        self.spin_id = self._spin_id(p.id, bloquear=False)
        self.txt_nombre = self._solo_lectura(p.nombre)
        self.cmb_proveedor = QComboBox(); self.cmb_proveedor.setFixedWidth(ANCHO_CAMPO)
        self.cmb_proveedor.setEnabled(False)
        self.cmb_proveedor.addItem(p.proveedor)
        ayuda = etiqueta_ayuda("Distribuidor al que pertenece el producto.\nSe completa solo según el Nº de ID.")
        self._fila(0, f"Nº de ID{ASTERISCO}", self.spin_id, "id")
        self._fila(1, f"Nombre del Producto{ASTERISCO}", self.txt_nombre, "nombre")
        self._fila(2, "Distribuidor", self.cmb_proveedor, "proveedor", extra=ayuda)
        self.spin_id.valueChanged.connect(lambda _=0: self._cargar_registro())

    def _buscar(self, id_):
        return self.repo.obtener_producto(id_)

    def _mostrar_datos(self, p):
        self.txt_nombre.setText(p.nombre if p else "")
        self.cmb_proveedor.clear()
        self.cmb_proveedor.addItem(p.proveedor if p else "")

    def _validar(self, p):
        self.repo.validar_eliminar_producto(p.id)

    def _texto_confirmacion(self, p):
        return (f"¿Está seguro que quiere eliminar el producto «{p.nombre}» (Nº de ID {p.id})?\n"
                "Esta acción no se puede deshacer.")

    def _guardar(self, p):
        self.repo.eliminar_producto(p.id)


class EliminarProveedorDialog(EliminarBase):
    ENTIDAD = "Proveedor"

    def _crear_campos(self):
        p = self.registro
        self.spin_id = self._spin_id(p.id, bloquear=False)
        self.txt_nombre = self._solo_lectura(p.nombre)
        self._fila(0, f"Nº de ID{ASTERISCO}", self.spin_id, "id")
        self._fila(1, f"Nombre del Proveedor{ASTERISCO}", self.txt_nombre, "nombre")
        self.spin_id.valueChanged.connect(lambda _=0: self._cargar_registro())

    def _buscar(self, id_):
        return self.repo.obtener_proveedor(id_)

    def _mostrar_datos(self, p):
        self.txt_nombre.setText(p.nombre if p else "")

    def _validar(self, p):
        self.repo.validar_eliminar_proveedor(p.id)

    def _texto_confirmacion(self, p):
        return (f"¿Está seguro que quiere eliminar al proveedor «{p.nombre}» (Nº de ID {p.id})?\n"
                "Esta acción no se puede deshacer.")

    def _guardar(self, p):
        self.repo.eliminar_proveedor(p.id)
