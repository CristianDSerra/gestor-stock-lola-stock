from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class Producto:
    id: int
    nombre: str
    cantidad: float
    alerta: Optional[float]
    precio: float
    proveedor_id: Optional[int] = None
    proveedor: str = ""
    ultima_reposicion: date = field(default_factory=date.today)

    @property
    def en_alerta(self) -> bool:
        return self.alerta is not None and self.cantidad <= self.alerta


@dataclass
class Proveedor:
    id: int
    nombre: str
    direccion: str = ""
    email: str = ""
    telefono: str = ""
