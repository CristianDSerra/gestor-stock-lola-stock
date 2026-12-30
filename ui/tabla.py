import unicodedata
from dataclasses import dataclass

from PySide6.QtCore import QSize, QSortFilterProxyModel, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPen, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QStyle, QStyledItemDelegate, QTableView

from estilos import TONOS, oscurecer
from ui.iconos import icono_alerta


def normalizar(texto) -> str:
    t = unicodedata.normalize("NFD", str(texto).lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _miles_arg(numero_formateado: str) -> str:
    return numero_formateado.translate(str.maketrans(",.", ".,"))


def formato_numero(v) -> str:
    if float(v).is_integer():
        return _miles_arg(f"{int(v):,}")
    return _miles_arg(f"{v:,.2f}")


def formato_dinero(v) -> str:
    return "$" + formato_numero(v)


@dataclass
class Columna:
    titulo: str
    tipo: str = "texto"


def _celda(valor, tipo) -> QStandardItem:
    if tipo == "dinero":
        texto, orden, alin = formato_dinero(valor), float(valor), Qt.AlignRight
    elif tipo == "numero":
        texto, orden, alin = formato_numero(valor), float(valor), Qt.AlignRight
    elif tipo == "id":
        texto, orden, alin = str(valor), int(valor), Qt.AlignHCenter
    elif tipo == "fecha":
        texto, orden, alin = valor.strftime("%d/%m/%Y"), valor.isoformat(), Qt.AlignRight
    else:
        texto, orden, alin = str(valor), normalizar(valor), Qt.AlignLeft

    item = QStandardItem(texto)
    item.setData(orden, Qt.UserRole)
    item.setTextAlignment(alin | Qt.AlignVCenter)
    return item


class ProxyFiltro(QSortFilterProxyModel):
    def __init__(self, color_base="#ffffff"):
        super().__init__()
        self.color_a = QBrush(QColor(color_base))
        self.color_b = QBrush(QColor(oscurecer(color_base, 106)))
        self._palabras = []
        self.setSortRole(Qt.UserRole)

    def set_texto(self, texto: str):
        self._palabras = normalizar(texto).split()
        self.invalidateFilter()

    def filterAcceptsRow(self, fila, padre):
        if not self._palabras:
            return True
        modelo = self.sourceModel()
        contenido = " ".join(
            normalizar(modelo.index(fila, c, padre).data(Qt.DisplayRole) or "")
            for c in range(modelo.columnCount())
        )
        return all(p in contenido for p in self._palabras)

    def data(self, index, role=Qt.DisplayRole):
        if role == Qt.BackgroundRole:
            return self.color_a if index.row() % 2 == 0 else self.color_b
        return super().data(index, role)


class DelegadoCeldas(QStyledItemDelegate):
    def __init__(self, color_fila_elegida, parent=None):
        super().__init__(parent)
        self.color_elegida = QColor(color_fila_elegida)

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        r = option.rect
        elegida = bool(option.state & QStyle.State_Selected)
        painter.save()
        painter.setPen(QPen(self.color_elegida if elegida else QColor("black"), 1))
        painter.drawLine(r.right(), r.top(), r.right(), r.bottom())
        painter.setPen(QPen(QColor("black"), 1))
        painter.drawLine(r.left(), r.bottom(), r.right(), r.bottom())
        painter.restore()


class TablaFiltrable(QTableView):
    seleccion_cambiada = Signal()

    def __init__(self, columnas, col_icono=None, ordenar_por=None, tono="productos", con_marco=True, parent=None):
        super().__init__(parent)
        self.setObjectName("tabla")
        self.setProperty("tono", tono)
        self.setProperty("marco", "si" if con_marco else "no")
        self.columnas = columnas
        self.col_icono = col_icono

        self.modelo = QStandardItemModel(0, len(columnas))
        self.modelo.setHorizontalHeaderLabels([c.titulo for c in columnas])
        self.proxy = ProxyFiltro(TONOS[tono])
        self.proxy.setSourceModel(self.modelo)
        self.setModel(self.proxy)

        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(False)
        self.setItemDelegate(DelegadoCeldas(TONOS[tono], self))
        self.setIconSize(QSize(18, 18))
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(34)
        self.setSortingEnabled(True)
        cab = self.horizontalHeader()
        cab.setSectionResizeMode(QHeaderView.Stretch)
        for i, c in enumerate(columnas):
            if c.tipo == "id":
                cab.setSectionResizeMode(i, QHeaderView.Fixed)
                self.setColumnWidth(i, 60)
        if ordenar_por:
            self.sortByColumn(*ordenar_por)

        self.selectionModel().selectionChanged.connect(lambda *_: self.seleccion_cambiada.emit())

    def cargar(self, filas, alertas=None):
        self.modelo.setRowCount(0)
        for n, fila in enumerate(filas):
            celdas = [_celda(v, c.tipo) for v, c in zip(fila, self.columnas)]
            if alertas and alertas[n] and self.col_icono is not None:
                celdas[self.col_icono].setIcon(icono_alerta())
                texto = alertas[n] if isinstance(alertas[n], str) else "Stock bajo"
                celdas[self.col_icono].setToolTip(texto)
            self.modelo.appendRow(celdas)
        self.seleccion_cambiada.emit()

    def filtrar(self, texto: str):
        self.proxy.set_texto(texto)

    def contar(self):
        return self.proxy.rowCount(), self.modelo.rowCount()

    def seleccionar_id(self, id_):
        for fila in range(self.proxy.rowCount()):
            if self.proxy.index(fila, 0).data(Qt.UserRole) == id_:
                self.selectRow(fila)
                self.scrollTo(self.proxy.index(fila, 0))
                return True
        return False

    def id_seleccionado(self):
        filas = self.selectionModel().selectedRows(0)
        return filas[0].data(Qt.UserRole) if filas else None
