from dataclasses import dataclass
from math import isfinite
from .estados import EstadoOrden


@dataclass
class Estacion:
    estacion_id: str
    nombre: str
    tiempo_estandar: float
    requiere_inspeccion: bool

    def __post_init__(self):
        if not self.estacion_id.strip():
            raise ValueError("Identificador obligatorio")

        if not self.nombre.strip():
            raise ValueError("Nombre obligatorio")

        if not isfinite(self.tiempo_estandar) or self.tiempo_estandar <= 0:
            raise ValueError("Tiempo estándar inválido")


@dataclass
class OrdenProduccion:
    id_orden: str
    producto_id: str
    cantidad: int
    fecha_creacion: str
    id_pedido: str = ""
    estado: EstadoOrden = EstadoOrden.PENDIENTE

    def __post_init__(self):
        if not self.id_orden.strip():
            raise ValueError("Identificador obligatorio")

        if not self.producto_id.strip():
            raise ValueError("Producto obligatorio")

        if type(self.cantidad) is not int or self.cantidad <= 0:
            raise ValueError("La cantidad debe ser un entero positivo")

        self.estado = EstadoOrden(self.estado)
