import csv
from pathlib import Path
from math import isfinite


class ProductoNoEncontradoError(Exception):
    pass


class GestorListaMateriales:

    def __init__(self, archivo):
        self.archivo = Path(archivo)
        self.materiales = []
        self._cargar()

    def _cargar(self):
        with open(
            self.archivo,
            encoding="utf-8-sig",
            newline=""
        ) as archivo:

            for fila in csv.DictReader(archivo):
                cantidad = float(fila["cantidad_por_gabinete"])

                if not isfinite(cantidad) or cantidad <= 0:
                    raise ValueError("Consumo de material inválido")

                fila["cantidad_por_gabinete"] = cantidad
                self.materiales.append(fila)

    def materiales_producto(self, producto_id):
        resultado = [
            m.copy() for m in self.materiales
            if m["producto_id"] == producto_id
        ]

        if not resultado:
            raise ProductoNoEncontradoError(producto_id)

        return resultado

    def calcular_requerimientos(self, producto_id, cantidad):

        if type(cantidad) is not int or cantidad <= 0:
            raise ValueError("Cantidad inválida")

        requerimientos = {}

        for material in self.materiales_producto(producto_id):
            material_id = material["material_id"]

            consumo = (
                material["cantidad_por_gabinete"] * cantidad
            )

            requerimientos[material_id] = (
                requerimientos.get(material_id, 0) + consumo
            )

        return requerimientos

    def verificar_disponibilidad(
        self, producto_id, cantidad, inventario
    ):
        resultado = []

        for material_id, requerido in (
            self.calcular_requerimientos(
                producto_id, cantidad
            ).items()
        ):
            material = inventario.buscar_material(material_id)

            disponible = (
                material.inventario_actual if material else 0
            )

            resultado.append({
                "material_id": material_id,
                "requerido": requerido,
                "disponible": disponible,
                "suficiente": disponible >= requerido
            })

        return resultado
