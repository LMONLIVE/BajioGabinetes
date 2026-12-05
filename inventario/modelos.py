from dataclasses import dataclass
from math import isfinite


@dataclass
class Material:
    material_id: str
    unidad: str
    inventario_actual: float
    stock_minimo: float

    def __post_init__(self):
        if not self.material_id.strip():
            raise ValueError("El identificador es obligatorio")

        if not self.unidad.strip():
            raise ValueError("La unidad es obligatoria")

        if not isfinite(self.inventario_actual) or self.inventario_actual < 0:
            raise ValueError("Inventario inválido")

        if not isfinite(self.stock_minimo) or self.stock_minimo < 0:
            raise ValueError("Stock mínimo inválido")

    @property
    def requiere_reposicion(self):
        return self.inventario_actual <= self.stock_minimo
