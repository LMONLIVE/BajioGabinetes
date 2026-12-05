import csv
import os
import tempfile
from pathlib import Path
from dataclasses import asdict, replace
from datetime import date

from .modelos import Estacion, OrdenProduccion
from .estados import EstadoOrden, validar_transicion


class OrdenNoEncontradaError(Exception):
    pass


class OrdenDuplicadaError(Exception):
    pass


class OrdenNoEditableError(Exception):
    pass


class GestorEstaciones:

    def __init__(self, archivo):
        self.archivo = Path(archivo)
        self.estaciones = []
        self._cargar()

    def _cargar(self):
        with open(self.archivo, encoding="utf-8-sig", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                estacion = Estacion(
                    estacion_id=fila["estacion_id"],
                    nombre=fila["nombre"],
                    tiempo_estandar=float(fila["tiempo_estandar"]),
                    requiere_inspeccion=(
                        fila["requiere_inspeccion"].lower() == "true"
                    )
                )
                self.estaciones.append(estacion)

    def listar_estaciones(self):
        return [replace(e) for e in self.estaciones]

    def cuello_botella(self):
        return replace(
            max(self.estaciones, key=lambda e: e.tiempo_estandar)
        )

    def tiempo_ciclo(self):
        return self.cuello_botella().tiempo_estandar

    def tiempo_total_unidad(self):
        return sum(e.tiempo_estandar for e in self.estaciones)

    def capacidad_hora(self):
        return 60 / self.tiempo_ciclo()

    def tiempo_produccion(self, cantidad):
        if type(cantidad) is not int or cantidad <= 0:
            raise ValueError("Cantidad inválida")

        return (
            self.tiempo_total_unidad()
            + (cantidad - 1) * self.tiempo_ciclo()
        )

    def estaciones_inspeccion(self):
        return [
            replace(e) for e in self.estaciones
            if e.requiere_inspeccion
        ]


class GestorOrdenes:

    CAMPOS = [
        "id_orden",
        "producto_id",
        "cantidad",
        "fecha_creacion",
        "id_pedido",
        "estado"
    ]

    def __init__(self, archivo):
        self.archivo = Path(archivo)
        self.ordenes = {}
        self._cargar()

    def _cargar(self):
        if not self.archivo.exists():
            return

        with open(self.archivo, encoding="utf-8-sig", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                orden = OrdenProduccion(
                    id_orden=fila["id_orden"],
                    producto_id=fila["producto_id"],
                    cantidad=int(fila["cantidad"]),
                    fecha_creacion=fila["fecha_creacion"],
                    id_pedido=fila["id_pedido"],
                    estado=EstadoOrden(fila["estado"])
                )

                if orden.id_orden in self.ordenes:
                    raise OrdenDuplicadaError(orden.id_orden)

                self.ordenes[orden.id_orden] = orden

    def _guardar(self, ordenes):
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

                for orden in ordenes.values():
                    escritor.writerow(asdict(orden))

            os.replace(temporal, self.archivo)
            self.ordenes = ordenes

        finally:
            if temporal and os.path.exists(temporal):
                os.remove(temporal)

    def crear_orden(self, id_orden, producto_id, cantidad,
                    id_pedido=""):

        if id_orden in self.ordenes:
            raise OrdenDuplicadaError(id_orden)

        orden = OrdenProduccion(
            id_orden=id_orden,
            producto_id=producto_id,
            cantidad=cantidad,
            fecha_creacion=date.today().isoformat(),
            id_pedido=id_pedido
        )

        nuevas = self.ordenes.copy()
        nuevas[id_orden] = orden
        self._guardar(nuevas)

        return replace(orden)

    def buscar_orden(self, id_orden):
        orden = self.ordenes.get(id_orden)
        return replace(orden) if orden else None

    def listar_ordenes(self):
        return [replace(o) for o in self.ordenes.values()]

    def actualizar_orden(self, id_orden, cantidad):
        orden = self.buscar_orden(id_orden)

        if orden is None:
            raise OrdenNoEncontradaError(id_orden)

        if orden.estado != EstadoOrden.PENDIENTE:
            raise OrdenNoEditableError(id_orden)

        actualizada = replace(orden, cantidad=cantidad)

        nuevas = self.ordenes.copy()
        nuevas[id_orden] = actualizada
        self._guardar(nuevas)

        return replace(actualizada)

    def eliminar_orden(self, id_orden):
        orden = self.buscar_orden(id_orden)

        if orden is None:
            raise OrdenNoEncontradaError(id_orden)

        if orden.estado not in {
            EstadoOrden.PENDIENTE,
            EstadoOrden.CANCELADA
        }:
            raise OrdenNoEditableError(id_orden)

        nuevas = self.ordenes.copy()
        del nuevas[id_orden]
        self._guardar(nuevas)

    def cancelar_orden(self, id_orden):
        orden = self.buscar_orden(id_orden)

        if orden is None:
            raise OrdenNoEncontradaError(id_orden)

        validar_transicion(
            orden.estado, EstadoOrden.CANCELADA
        )

        actualizada = replace(
            orden, estado=EstadoOrden.CANCELADA
        )

        nuevas = self.ordenes.copy()
        nuevas[id_orden] = actualizada
        self._guardar(nuevas)

        return replace(actualizada)

    def liberar_orden(self, id_orden, lista_materiales, inventario):
        orden = self.buscar_orden(id_orden)

        if orden is None:
            raise OrdenNoEncontradaError(id_orden)

        validar_transicion(
            orden.estado, EstadoOrden.LIBERADA
        )

        requerimientos = lista_materiales.calcular_requerimientos(
            orden.producto_id, orden.cantidad
        )

        # Validación de unidades de medida
        for componente in lista_materiales.materiales_producto(
            orden.producto_id
        ):
            material = inventario.buscar_material(
                componente["material_id"]
            )

            if material is None:
                raise ValueError("Material inexistente")

            if material.unidad != componente["unidad"]:
                raise ValueError("Unidad de material incompatible")

        # Regla de todo o nada
        inventario.retirar_materiales(requerimientos)

        actualizada = replace(
            orden, estado=EstadoOrden.LIBERADA
        )

        nuevas = self.ordenes.copy()
        nuevas[id_orden] = actualizada

        try:
            self._guardar(nuevas)
        except Exception:
            # Compensar el retiro si falla el guardado
            for material_id, cantidad in requerimientos.items():
                inventario.ingresar_stock(material_id, cantidad)
            raise

        return replace(actualizada)

    def iniciar_produccion(self, id_orden):
        return self._cambiar_estado(
            id_orden, EstadoOrden.EN_PRODUCCION
        )

    def terminar_produccion(self, id_orden):
        return self._cambiar_estado(
            id_orden, EstadoOrden.TERMINADA
        )

    def _cambiar_estado(self, id_orden, nuevo_estado):
        orden = self.buscar_orden(id_orden)

        if orden is None:
            raise OrdenNoEncontradaError(id_orden)

        validar_transicion(orden.estado, nuevo_estado)

        actualizada = replace(
            orden, estado=nuevo_estado
        )

        nuevas = self.ordenes.copy()
        nuevas[id_orden] = actualizada
        self._guardar(nuevas)

        return replace(actualizada)