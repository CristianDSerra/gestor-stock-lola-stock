from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QSpacerItem, QTabWidget, QVBoxLayout, QWidget,
)

from ui.iconos import icono_backup, icono_carpeta, icono_libro, icono_lupa
from ui.tabla import Columna, TablaFiltrable, formato_dinero, formato_numero

from rutas import ASSETS, NOMBRE_VISIBLE, DIR_DATOS, VERSION

ALTO_BARRA = 64

PESTANAS = [
    ("productos", "Productos", "producto"),
    ("proveedores", "Proveedores", "proveedor"),
    ("resumen", "Resumen", ""),
]

ICONOS_PESTANAS = {
    "productos": "tab_productos.png",
    "proveedores": "tab_proveedores.png",
    "resumen": "tab_resumen.png",
}
ICONOS_MENU = {
    "usuarios": "menu_usuario.png",
    "info": "menu_info.png",
    "cerrar_sesion": "menu_cerrar_sesion.png",
    "salir": "menu_salir.png",
}
ICONOS_CRUD = {
    "agregar": "btn_agregar.png",
    "modificar": "btn_modificar.png",
    "eliminar": "btn_eliminar.png",
}

COLUMNAS_PRODUCTOS = [
    Columna("ID", "id"),
    Columna("Nombre del Producto"),
    Columna("Cantidad en Stock", "numero"),
    Columna("Precio x Kg./Unid.", "dinero"),
    Columna("Proveedor"),
    Columna("Última Vez Repuesto", "fecha"),
]
COLUMNAS_PROVEEDORES = [
    Columna("ID", "id"),
    Columna("Nombre del Proveedor"),
    Columna("Dirección"),
    Columna("E-Mail"),
    Columna("Teléfono"),
]
COLUMNAS_RESUMEN = [
    Columna("Proveedor"),
    Columna("Productos", "numero"),
    Columna("Valor del Stock", "dinero"),
    Columna("En Alerta", "numero"),
]


class PaginaResumen(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("paginaResumen")
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)

        fila = QHBoxLayout()
        fila.setSpacing(10)
        self._valores = {}
        for clave, titulo in (("productos", "Productos"), ("proveedores", "Proveedores"),
                              ("alertas", "En alerta de stock"), ("valor", "Valor del stock")):
            tarjeta = QFrame()
            tarjeta.setObjectName("tarjeta")
            tarjeta.setFixedHeight(58)
            v = QVBoxLayout(tarjeta)
            v.setContentsMargins(6, 2, 6, 2)
            v.setSpacing(0)
            lbl_valor = QLabel("0")
            lbl_valor.setObjectName("tarjetaValor")
            lbl_valor.setAlignment(Qt.AlignCenter)
            lbl_titulo = QLabel(titulo)
            lbl_titulo.setObjectName("tarjetaTitulo")
            lbl_titulo.setAlignment(Qt.AlignCenter)
            v.addWidget(lbl_valor)
            v.addWidget(lbl_titulo)
            fila.addWidget(tarjeta)
            self._valores[clave] = lbl_valor
        lay.addLayout(fila)

        sub = QLabel("Resumen por proveedor")
        sub.setObjectName("subtitulo")
        lay.addWidget(sub)
        self.tabla = TablaFiltrable(COLUMNAS_RESUMEN, col_icono=3, ordenar_por=(0, Qt.AscendingOrder), tono="resumen")
        lay.addWidget(self.tabla, 1)

    def cargar(self, productos, proveedores):
        por_prov = {p.nombre: [0, 0.0, 0] for p in proveedores}
        for pr in productos:
            datos = por_prov.setdefault(pr.proveedor, [0, 0.0, 0])
            datos[0] += 1
            datos[1] += pr.cantidad * pr.precio
            datos[2] += 1 if pr.en_alerta else 0

        filas = [(nombre, d[0], d[1], d[2]) for nombre, d in por_prov.items()]
        self.tabla.cargar(filas, alertas=[
            f"{f[3]} producto(s) con stock en alerta" if f[3] else None for f in filas])

        en_alerta = sum(1 for pr in productos if pr.en_alerta)
        self._valores["productos"].setText(str(len(productos)))
        self._valores["proveedores"].setText(str(len(proveedores)))
        self._valores["alertas"].setText(str(en_alerta))
        self._valores["alertas"].setStyleSheet("color: #c00000;" if en_alerta else "")
        self._valores["valor"].setText(formato_dinero(sum(p.cantidad * p.precio for p in productos)))

    def filtrar(self, texto):
        self.tabla.filtrar(texto)

    def contar(self):
        return self.tabla.contar()


class MainWindow(QMainWindow):
    crud_solicitado = Signal(str, str, object)
    administrar_usuarios_solicitado = Signal()
    cerrar_sesion_solicitado = Signal()
    backup_solicitado = Signal()

    def __init__(self, usuario: str, es_admin: bool):
        super().__init__()
        self.usuario = usuario
        self.es_admin = es_admin
        self.texto_modo = ""
        self._filtros = {clave: "" for clave, _, _ in PESTANAS}

        self.setWindowTitle(NOMBRE_VISIBLE)
        self.setWindowIcon(QIcon(str(ASSETS / "icono_app.png")))
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.resize(980, 700)
        self.setMinimumSize(820, 580)

        self.lbl_estado = QLabel()
        self.statusBar().addWidget(self.lbl_estado, 1)

        self._crear_acciones()
        self._crear_menu()
        self._crear_centro()
        self._cambio_pestana(0)

    def _crear_acciones(self):
        self.act_agregar = QAction(QIcon(str(ASSETS / ICONOS_CRUD["agregar"])), "Agregar", self)
        self.act_agregar.setShortcut("Ctrl+N")
        self.act_modificar = QAction(QIcon(str(ASSETS / ICONOS_CRUD["modificar"])), "Modificar", self)
        self.act_modificar.setShortcut("Ctrl+E")
        self.act_eliminar = QAction(QIcon(str(ASSETS / ICONOS_CRUD["eliminar"])), "Eliminar", self)

        self.act_agregar.triggered.connect(lambda: self._emitir_crud("agregar"))
        self.act_modificar.triggered.connect(lambda: self._emitir_crud("modificar"))
        self.act_eliminar.triggered.connect(lambda: self._emitir_crud("eliminar"))

    def _emitir_crud(self, accion):
        clave = self._clave_actual()
        id_fila = None if accion == "agregar" else self._paginas[clave].id_seleccionado()
        self.crud_solicitado.emit(accion, clave, id_fila)

    def _crear_menu(self):
        barra = self.menuBar()

        m_archivo = barra.addMenu("Archivo")
        if self.es_admin:
            a = m_archivo.addAction(QIcon(str(ASSETS / ICONOS_MENU["usuarios"])), "Administrar usuarios...")
            a.triggered.connect(self.administrar_usuarios_solicitado)
            c = m_archivo.addAction(icono_carpeta(), "Abrir carpeta de configuración...")
            c.triggered.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(DIR_DATOS))))
            b = m_archivo.addAction(icono_backup(), "Backup y restauración...")
            b.triggered.connect(self.backup_solicitado)
            m_archivo.addSeparator()
        m_archivo.addAction(QIcon(str(ASSETS / ICONOS_MENU["cerrar_sesion"])), "Cerrar sesión") \
            .triggered.connect(self.cerrar_sesion_solicitado)
        m_archivo.addAction(QIcon(str(ASSETS / ICONOS_MENU["salir"])), "Salir") \
            .triggered.connect(QApplication.quit)

        m_edicion = barra.addMenu("Edición")
        m_edicion.addAction(self.act_agregar)
        m_edicion.addAction(self.act_modificar)
        m_edicion.addAction(self.act_eliminar)

        self._m_vista = barra.addMenu("Vista")

        m_ayuda = barra.addMenu("Ayuda")
        act_manual = m_ayuda.addAction(icono_libro(), "Manual de usuario")
        act_manual.triggered.connect(self._abrir_manual)
        act_manual.setEnabled(False)
        m_ayuda.addAction(QIcon(str(ASSETS / ICONOS_MENU["info"])), "Acerca de...").triggered.connect(self._acerca_de)

    def _abrir_manual(self):
        from ui.manual import ManualDialog
        ManualDialog(self).exec()

    def _acerca_de(self):
        QMessageBox.about(self, "Acerca de",
                          f"{NOMBRE_VISIBLE} - Version {VERSION}\n"
                          "Creado por Cristian D. Serra")

    def _crear_centro(self):
        centro = QWidget()
        centro.setObjectName("centro")
        self.setCentralWidget(centro)
        raiz = QVBoxLayout(centro)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        raiz.addWidget(self._crear_barra_superior())

        contenido = QVBoxLayout()
        contenido.setContentsMargins(30, 8, 30, 14)

        self.lbl_titulo = QLabel("")
        self.lbl_titulo.setObjectName("tituloPestana")
        self.lbl_titulo.setAlignment(Qt.AlignCenter)
        contenido.addWidget(self.lbl_titulo)

        self._tabla_productos = TablaFiltrable(
            COLUMNAS_PRODUCTOS, col_icono=2, ordenar_por=(4, Qt.AscendingOrder), tono="productos",
            con_marco=False)
        self._tabla_proveedores = TablaFiltrable(COLUMNAS_PROVEEDORES, ordenar_por=(1, Qt.AscendingOrder),
                                                 tono="proveedores", con_marco=False)
        self._pagina_resumen = PaginaResumen()
        self._paginas = {
            "productos": self._tabla_productos,
            "proveedores": self._tabla_proveedores,
            "resumen": self._pagina_resumen,
        }

        self.tabs = QTabWidget()
        self.tabs.setIconSize(QSize(18, 18))
        for clave, nombre, _ in PESTANAS:
            icono = QIcon(str(ASSETS / ICONOS_PESTANAS[clave]))
            self.tabs.addTab(self._paginas[clave], icono, nombre)
        contenido.addWidget(self.tabs, stretch=1)

        self._barra_crud = QWidget()
        botones = QHBoxLayout(self._barra_crud)
        botones.setContentsMargins(0, 12, 0, 0)
        botones.setSpacing(16)
        botones.addStretch()
        botones.addWidget(self._boton_crud(self.act_agregar, "btnAgregar"))
        botones.addWidget(self._boton_crud(self.act_modificar, "btnModificar"))
        botones.addWidget(self._boton_crud(self.act_eliminar, "btnCancel"))
        botones.addStretch()
        contenido.addWidget(self._barra_crud)

        raiz.addLayout(contenido, stretch=1)

        for i, (_, nombre, _) in enumerate(PESTANAS):
            a = self._m_vista.addAction(QIcon(str(ASSETS / ICONOS_PESTANAS[PESTANAS[i][0]])), nombre)
            a.setShortcut(f"Ctrl+{i + 1}")
            a.triggered.connect(lambda _=False, n=i: self.tabs.setCurrentIndex(n))
        self._m_vista.addSeparator()
        a_filtro = self._m_vista.addAction(icono_lupa(), "Ir al filtro")
        a_filtro.setShortcut("Ctrl+F")
        a_filtro.triggered.connect(lambda: (self.txt_filtro.setFocus(), self.txt_filtro.selectAll()))

        self.tabs.currentChanged.connect(self._cambio_pestana)
        self.txt_filtro.textChanged.connect(self._filtro_cambiado)
        self._tabla_productos.seleccion_cambiada.connect(self._refrescar_estado)
        self._tabla_proveedores.seleccion_cambiada.connect(self._refrescar_estado)

    def _crear_barra_superior(self):
        barra = QFrame()
        barra.setObjectName("barraSuperior")
        barra.setFixedHeight(ALTO_BARRA)
        lay = QHBoxLayout(barra)
        lay.setContentsMargins(16, 4, 16, 4)

        escudo = QLabel()
        pix = QPixmap(str(ASSETS / "gestor_de_stock.png")).scaledToHeight(ALTO_BARRA - 8, Qt.SmoothTransformation)
        escudo.setPixmap(pix)
        lay.addWidget(escudo)
        lay.addStretch()

        self.txt_filtro = QLineEdit()
        self.txt_filtro.setObjectName("filtro")
        self.txt_filtro.setFixedWidth(280)
        self.txt_filtro.setClearButtonEnabled(True)
        self.txt_filtro.addAction(icono_lupa(), QLineEdit.LeadingPosition)
        lay.addWidget(self.txt_filtro)
        lay.addStretch()

        lay.addItem(QSpacerItem(pix.width(), 1))
        return barra

    def _boton_crud(self, accion: QAction, nombre_estilo: str) -> QPushButton:
        b = QPushButton("  " + accion.text())
        b.setObjectName(nombre_estilo)
        b.setIcon(accion.icon())
        b.setIconSize(QSize(28, 28))
        b.setMinimumSize(190, 44)
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(accion.trigger)

        def sincronizar():
            b.setText("  " + accion.text())
            b.setEnabled(accion.isEnabled())
        accion.changed.connect(sincronizar)
        return b

    def _clave_actual(self) -> str:
        return PESTANAS[self.tabs.currentIndex()][0]

    def _cambio_pestana(self, indice: int):
        clave, nombre, singular = PESTANAS[indice]
        self.lbl_titulo.setText(nombre)
        self.txt_filtro.setPlaceholderText(f"Filtrar en {nombre}...")
        self.txt_filtro.setText(self._filtros[clave])

        self._barra_crud.setVisible(clave != "resumen")
        sufijo = f" {singular}" if singular else ""
        self.act_agregar.setText("Agregar" + sufijo)
        self.act_modificar.setText("Modificar" + sufijo)
        self.act_eliminar.setText("Eliminar" + sufijo)
        self._refrescar_estado()

    def _filtro_cambiado(self, texto: str):
        clave = self._clave_actual()
        self._filtros[clave] = texto
        self._paginas[clave].filtrar(texto)
        self._refrescar_estado()

    def _refrescar_estado(self):
        clave = self._clave_actual()
        pagina = self._paginas[clave]
        editable = clave in ("productos", "proveedores")
        hay_seleccion = editable and pagina.id_seleccionado() is not None
        self.act_agregar.setEnabled(editable)
        self.act_modificar.setEnabled(hay_seleccion)
        self.act_eliminar.setEnabled(hay_seleccion)

        visibles, total = pagina.contar()
        rol = "administrador" if self.es_admin else "usuario"
        modo = f"     |     {self.texto_modo}" if self.texto_modo else ""
        self.lbl_estado.setText(
            f"  Sesión: {self.usuario} ({rol})     |     Mostrando {visibles} de {total} registros{modo}")

    def seleccionar(self, entidad: str, id_):
        pagina = self._paginas.get(entidad)
        if hasattr(pagina, "seleccionar_id"):
            pagina.seleccionar_id(id_)

    def cargar_datos(self, productos, proveedores):
        self._tabla_productos.cargar(
            [(p.id, p.nombre, p.cantidad, p.precio, p.proveedor, p.ultima_reposicion) for p in productos],
            alertas=[f"Stock bajo: la alerta está configurada en {formato_numero(p.alerta)}"
                     if p.en_alerta else None for p in productos],
        )
        self._tabla_proveedores.cargar(
            [(p.id, p.nombre, p.direccion, p.email, p.telefono) for p in proveedores])
        self._pagina_resumen.cargar(productos, proveedores)
        self._refrescar_estado()
