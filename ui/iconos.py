from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF


def _lienzo(tam):
    pm = QPixmap(tam, tam)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    return pm, p


def icono_alerta(tam=64):
    pm, p = _lienzo(tam)
    m = tam * 0.07
    triangulo = QPolygonF([
        QPointF(tam / 2, m), QPointF(tam - m, tam - m * 1.6), QPointF(m, tam - m * 1.6),
    ])
    rojo = QColor("#d32020")
    p.setBrush(rojo)
    p.setPen(QPen(rojo, tam * 0.08, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolygon(triangulo)
    p.setPen(QPen(QColor("white"), tam * 0.10, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(tam / 2, tam * 0.36), QPointF(tam / 2, tam * 0.62))
    p.drawPoint(QPointF(tam / 2, tam * 0.79))
    p.end()
    icono = QIcon(pm)
    icono.addPixmap(pm, QIcon.Selected)
    icono.addPixmap(pm, QIcon.Active)
    return icono


def icono_lupa(tam=64):
    pm, p = _lienzo(tam)
    p.setPen(QPen(QColor("#222222"), tam * 0.09, Qt.SolidLine, Qt.RoundCap))
    p.drawEllipse(QPointF(tam * 0.42, tam * 0.42), tam * 0.27, tam * 0.27)
    p.drawLine(QPointF(tam * 0.62, tam * 0.62), QPointF(tam * 0.88, tam * 0.88))
    p.end()
    return QIcon(pm)


def icono_calendario(tam=64):
    pm, p = _lienzo(tam)
    negro = QColor("#111111")
    p.setPen(QPen(negro, tam * 0.07, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(tam * 0.10, tam * 0.18, tam * 0.80, tam * 0.74), tam * 0.06, tam * 0.06)
    p.drawLine(QPointF(tam * 0.10, tam * 0.38), QPointF(tam * 0.90, tam * 0.38))
    p.drawLine(QPointF(tam * 0.30, tam * 0.08), QPointF(tam * 0.30, tam * 0.26))
    p.drawLine(QPointF(tam * 0.70, tam * 0.08), QPointF(tam * 0.70, tam * 0.26))
    p.setPen(Qt.NoPen)
    p.setBrush(negro)
    lado = tam * 0.12
    for fila in range(3):
        for col in range(4):
            p.drawRect(QRectF(tam * (0.18 + col * 0.19), tam * (0.46 + fila * 0.15), lado, lado * 0.8))
    p.end()
    return QIcon(pm)


def icono_ayuda(tam=64):
    pm, p = _lienzo(tam)
    negro = QColor("#111111")
    p.setPen(QPen(negro, tam * 0.07))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(tam / 2, tam / 2), tam * 0.43, tam * 0.43)
    fuente = QFont()
    fuente.setBold(True)
    fuente.setPixelSize(int(tam * 0.62))
    p.setFont(fuente)
    p.drawText(QRectF(0, 0, tam, tam * 1.02), Qt.AlignCenter, "?")
    p.end()
    return QIcon(pm)


def icono_carpeta(tam=64):
    pm, p = _lienzo(tam)
    amarillo, borde = QColor("#f2b632"), QColor("#7a5a10")
    p.setPen(QPen(borde, tam * 0.05, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(amarillo)
    p.drawPolygon(QPolygonF([QPointF(tam * .08, tam * .22), QPointF(tam * .38, tam * .22), QPointF(tam * .46, tam * .32),
                             QPointF(tam * .92, tam * .32), QPointF(tam * .92, tam * .82), QPointF(tam * .08, tam * .82)]))
    p.setBrush(QColor("#ffd566"))
    p.drawPolygon(QPolygonF([QPointF(tam * .08, tam * .44), QPointF(tam * .92, tam * .44),
                             QPointF(tam * .86, tam * .82), QPointF(tam * .14, tam * .82)]))
    p.end()
    return QIcon(pm)


def icono_libro(tam=64):
    pm, p = _lienzo(tam)
    azul, borde = QColor("#2f6fb5"), QColor("#16355c")
    p.setPen(QPen(borde, tam * 0.05, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor("#ffffff"))
    p.drawPolygon(QPolygonF([QPointF(tam * .50, tam * .24), QPointF(tam * .12, tam * .18), QPointF(tam * .12, tam * .78),
                             QPointF(tam * .50, tam * .84)]))
    p.drawPolygon(QPolygonF([QPointF(tam * .50, tam * .24), QPointF(tam * .88, tam * .18), QPointF(tam * .88, tam * .78),
                             QPointF(tam * .50, tam * .84)]))
    p.setPen(QPen(azul, tam * 0.045, Qt.SolidLine, Qt.RoundCap))
    for y in (.36, .50, .64):
        p.drawLine(QPointF(tam * .20, tam * y), QPointF(tam * .42, tam * (y + .03)))
        p.drawLine(QPointF(tam * .58, tam * (y + .03)), QPointF(tam * .80, tam * y))
    p.end()
    return QIcon(pm)


def icono_backup(tam=64):
    pm, p = _lienzo(tam)
    borde = QColor("#16355c")
    p.setPen(QPen(borde, tam * 0.045, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor("#4a90d9"))
    p.drawRect(QRectF(tam * .16, tam * .22, tam * .52, tam * .46))
    p.setBrush(QColor("#7fb5ec"))
    p.drawEllipse(QRectF(tam * .16, tam * .12, tam * .52, tam * .20))
    p.setBrush(QColor("#4a90d9"))
    p.drawArc(QRectF(tam * .16, tam * .38, tam * .52, tam * .20), 180 * 16, 180 * 16)
    p.drawArc(QRectF(tam * .16, tam * .54, tam * .52, tam * .20), 180 * 16, 180 * 16)
    p.setPen(QPen(QColor("#00a000"), tam * 0.07, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(tam * .46, tam * .52, tam * .42, tam * .38), 60 * 16, 250 * 16)
    p.setBrush(QColor("#00a000"))
    p.drawPolygon(QPolygonF([QPointF(tam * .90, tam * .50), QPointF(tam * .84, tam * .70), QPointF(tam * .70, tam * .56)]))
    p.end()
    return QIcon(pm)
