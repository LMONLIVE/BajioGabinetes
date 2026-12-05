import csv
import os
import tempfile
from dataclasses import asdict, replace
from pathlib import Path
from math import isfinite

from .modelos import Material


class MaterialNoEncontradoError(Exception):
    pass


class MaterialDuplicadoError(Exception):
    pass


class StockInsuficienteError(Exception):
    pass


class GestorInventario:

    CAMPOS = [
        "material_id",
        "unidad",
        "inventario_actual",
        "stock_minimo"
    ]

    def __init__(self, archivo):
        self.archivo = Path(archivo)
        self.materiales = {}
        self._cargar()

    def _cargar(self):
        if not self.archivo.exists():
            return

        with open(self.archivo, encoding="utf-8-sig", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                material = Material(
                    fila["material_id"],
                    fila["unidad"],
                    float(fila["inventario_actual"]),
                    float(fila["stock_minimo"])
                )

                if material.material_id in self.materiales:
                    raise MaterialDuplicadoError(material.material_id)

                self.materiales[material.material_id] = material

    def _guardar(self, materiales):
        self.archivo.parent.mkdir(parents=True, exist_ok=True)

        temporal = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=self.archivo.parent,
                delete=False
            ) as archivo:
                temporal = archivo.name

                escritor = csv.DictWriter(
                    archivo, fieldnames=self.CAMPOS
                )

                escritor.writeheader()

                for material in materiales.values():
                    escritor.writerow(asdict(material))

            os.replace(temporal, self.archivo)
            self.materiales = materiales

        finally:
            if temporal and os.path.exists(temporal):
                os.remove(temporal)

    def crear_material(self, material):
        if material.material_id in self.materiales:
            raise MaterialDuplicadoError(material.material_id)

        nuevos = self.materiales.copy()
        nuevos[material.material_id] = replace(material)
        self._guardar(nuevos)
        return replace(material)

    def buscar_material(self, material_id):
        material = self.materiales.get(material_id)
        return replace(material) if material else None

    def listar_materiales(self):
        return [replace(m) for m in self.materiales.values()]

    def actualizar_material(self, material_id, stock_minimo):
        material = self.buscar_material(material_id)

        if material is None:
            raise MaterialNoEncontradoError(material_id)

        actualizado = replace(material, stock_minimo=stock_minimo)

        nuevos = self.materiales.copy()
        nuevos[material_id] = actualizado
        self._guardar(nuevos)
        return replace(actualizado)

    def eliminar_material(self, material_id):
        if material_id not in self.materiales:
            raise MaterialNoEncontradoError(material_id)

        nuevos = self.materiales.copy()
        del nuevos[material_id]
        self._guardar(nuevos)

    def ingresar_stock(self, material_id, cantidad):
        if not isfinite(cantidad) or cantidad <= 0:
            raise ValueError("La cantidad debe ser positiva y finita")

        material = self.buscar_material(material_id)

        if material is None:
            raise MaterialNoEncontradoError(material_id)

        nuevos = self.materiales.copy()
        nuevos[material_id] = replace(
            material,
            inventario_actual=material.inventario_actual + cantidad
        )

        self._guardar(nuevos)

    def retirar_stock(self, material_id, cantidad):
        self.retirar_materiales({material_id: cantidad})

    def retirar_materiales(self, requerimientos):
        nuevos = self.materiales.copy()

        for material_id, cantidad in requerimientos.items():
            if not isfinite(cantidad) or cantidad <= 0:
                raise ValueError("La cantidad debe ser positiva y finita")

            material = self.buscar_material(material_id)

            if material is None:
                raise MaterialNoEncontradoError(material_id)

            if material.inventario_actual < cantidad:
                raise StockInsuficienteError(material_id)

            nuevos[material_id] = replace(
                material,
                inventario_actual=material.inventario_actual - cantidad
            )

        self._guardar(nuevos)

    def alertas_stock(self):
        return [
            replace(material)
            for material in self.materiales.values()
            if material.requiere_reposicion
        ]
