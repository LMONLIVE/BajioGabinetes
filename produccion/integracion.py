from .estados import EstadoOrden


class PedidoNoEncontradoError(Exception):
    pass


class PedidoNoDisponibleError(Exception):
    pass


class ProduccionIncompletaError(Exception):
    pass


class ServicioIntegracion:

    def __init__(self, pedidos, ordenes, materiales, inventario):
        self.pedidos = pedidos
        self.ordenes = ordenes
        self.materiales = materiales
        self.inventario = inventario
        self.pedidos.verificador_produccion = self.pedido_listo

    def generar_orden(self, id_orden, id_pedido):
        pedido = self.pedidos.buscar_pedido(id_pedido)

        if pedido is None:
            raise PedidoNoEncontradoError(id_pedido)

        if pedido.estado != "pendiente":
            raise PedidoNoDisponibleError(id_pedido)

        for orden in self.ordenes.listar_ordenes():
            if (
                orden.id_pedido == pedido.id_pedido
                and orden.estado != EstadoOrden.CANCELADA
            ):
                raise ValueError(
                    "El pedido ya tiene una orden de producción"
                )

        return self.ordenes.crear_orden(
            id_orden,
            pedido.producto,
            pedido.cantidad,
            pedido.id_pedido
        )

    def liberar_orden(self, id_orden):
        orden = self.ordenes.buscar_orden(id_orden)

        if orden is None:
            raise ValueError("Orden inexistente")

        if orden.id_pedido:
            pedido = self.pedidos.buscar_pedido(orden.id_pedido)

            if pedido is None:
                raise PedidoNoEncontradoError(orden.id_pedido)

            if (
                pedido.estado != "pendiente"
                or pedido.producto != orden.producto_id
                or pedido.cantidad != orden.cantidad
            ):
                raise PedidoNoDisponibleError(orden.id_pedido)

        return self.ordenes.liberar_orden(
            id_orden,
            self.materiales,
            self.inventario
        )

    def pedido_listo(self, id_pedido):
        pedido = self.pedidos.buscar_pedido(id_pedido)

        if pedido is None:
            raise PedidoNoEncontradoError(id_pedido)

        return any(
            orden.id_pedido == pedido.id_pedido
            and orden.producto_id == pedido.producto
            and orden.cantidad == pedido.cantidad
            and orden.estado == EstadoOrden.TERMINADA
            for orden in self.ordenes.listar_ordenes()
        )

    def despachar_pedido(self, id_pedido, id_ruta):
        pedido = self.pedidos.buscar_pedido(id_pedido)

        if pedido is None:
            raise PedidoNoEncontradoError(id_pedido)

        if pedido.estado != "pendiente":
            raise PedidoNoDisponibleError(id_pedido)

        if not self.pedido_listo(id_pedido):
            raise ProduccionIncompletaError(
                "La producción del pedido no ha terminado"
            )

        self.pedidos.asignar_ruta(id_pedido, id_ruta)

        return self.pedidos.cambiar_estado(
            id_pedido, "en_transito"
        )

    def confirmar_entrega(self, id_pedido):
        return self.pedidos.cambiar_estado(
            id_pedido, "entregado"
        )
