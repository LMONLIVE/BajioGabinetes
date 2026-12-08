"""Pruebas de integración entre pedidos, producción e inventario (RN-06, RN-07)."""
import pytest

from inventario.gestores import StockInsuficienteError
from produccion.estados import EstadoOrden
from produccion.integracion import (
    PedidoNoDisponibleError,
    PedidoNoEncontradoError,
    ProduccionIncompletaError,
)
from rutas_app.modelos import Ruta


# CP-09 / RN-06: orden vinculada al pedido con mismo producto y cantidad
def test_cp09_generar_orden_desde_pedido(servicio):
    orden = servicio.generar_orden("OP-0001", "PED-0101")
    assert (orden.producto_id, orden.cantidad, orden.id_pedido) == (
        "GAB-400", 20, "PED-0101")


# CP-10 / RN-06: no se permite una segunda orden activa
def test_cp10_segunda_orden_rechazada(servicio):
    servicio.generar_orden("OP-0001", "PED-0101")
    with pytest.raises(ValueError, match="ya tiene"):
        servicio.generar_orden("OP-0002", "PED-0101")


def test_cp10_nueva_orden_tras_cancelar(servicio, ordenes):
    servicio.generar_orden("OP-0001", "PED-0101")
    ordenes.cancelar_orden("OP-0001")
    assert servicio.generar_orden("OP-0002", "PED-0101").id_orden == "OP-0002"


def test_pedido_inexistente_o_no_pendiente(servicio):
    with pytest.raises(PedidoNoEncontradoError):
        servicio.generar_orden("OP-X", "PED-9999")
    with pytest.raises(PedidoNoDisponibleError):
        servicio.generar_orden("OP-X", "PED-0001")


def test_liberar_orden_editada_no_coincide(servicio, ordenes):
    servicio.generar_orden("OP-0001", "PED-0101")
    ordenes.actualizar_orden("OP-0001", 21)
    with pytest.raises(PedidoNoDisponibleError):
        servicio.liberar_orden("OP-0001")


# CP-11 / RN-07: despacho anticipado rechazado
def test_cp11_despacho_anticipado(servicio, pedidos):
    servicio.generar_orden("OP-0001", "PED-0101")
    servicio.liberar_orden("OP-0001")
    with pytest.raises(ProduccionIncompletaError):
        servicio.despachar_pedido("PED-0101", "RUTA-03")
    with pytest.raises(ValueError, match="orden de producción terminada"):
        pedidos.cambiar_estado("PED-0101", "en_transito")
    assert pedidos.buscar_pedido("PED-0101").estado == "pendiente"


# CP-12 / RN-07: flujo completo PED-0101 hasta entregado
def test_cp12_flujo_completo_ped0101(servicio, ordenes, pedidos, rutas, inventario):
    rutas.crear_ruta(Ruta("RUTA-04", "Celaya", "Guanajuato Capital",
                          80, 1.5, "Ana López"))
    servicio.generar_orden("OP-0001", "PED-0101")
    servicio.liberar_orden("OP-0001")
    ordenes.iniciar_produccion("OP-0001")
    ordenes.terminar_produccion("OP-0001")
    assert servicio.pedido_listo("PED-0101") is True
    servicio.despachar_pedido("PED-0101", "RUTA-04")
    assert pedidos.buscar_pedido("PED-0101").estado == "en_transito"
    servicio.confirmar_entrega("PED-0101")
    assert pedidos.buscar_pedido("PED-0101").estado == "entregado"
    assert inventario.buscar_material("MP-003").inventario_actual == 70


# Integración con inventario: orden de 100 gabinetes (demo_validaciones)
def test_orden_100_gabinetes_rechazada(ordenes, materiales, inventario):
    ordenes.crear_orden("OP-0002", "GAB-400", 100)
    antes = inventario.archivo.read_bytes()
    with pytest.raises(StockInsuficienteError):
        ordenes.liberar_orden("OP-0002", materiales, inventario)
    assert inventario.archivo.read_bytes() == antes
    assert ordenes.buscar_orden("OP-0002").estado == EstadoOrden.PENDIENTE


def test_ped0101_sin_ruta_compatible_en_datos(servicio, ordenes):
    """Documenta que datos/rutas.csv no tiene ruta Celaya -> Guanajuato Capital."""
    servicio.generar_orden("OP-0001", "PED-0101")
    servicio.liberar_orden("OP-0001")
    ordenes.iniciar_produccion("OP-0001")
    ordenes.terminar_produccion("OP-0001")
    with pytest.raises(ValueError, match="no coincide"):
        servicio.despachar_pedido("PED-0101", "RUTA-03")
