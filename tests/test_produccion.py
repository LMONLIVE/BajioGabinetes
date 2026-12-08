"""Pruebas de producción: capacidad, lista de materiales y órdenes."""
import pytest

from inventario.gestores import StockInsuficienteError
from produccion.estados import (
    EstadoOrden,
    TransicionOrdenInvalidaError,
    validar_transicion,
)
from produccion.gestores import (
    OrdenDuplicadaError,
    OrdenNoEditableError,
    OrdenNoEncontradaError,
)
from produccion.materiales import ProductoNoEncontradoError


# Capacidad de la línea (caso PED-0101)
def test_capacidad_caso_ped0101(estaciones):
    assert estaciones.cuello_botella().estacion_id == "EST-03"
    assert estaciones.tiempo_ciclo() == 12
    assert estaciones.tiempo_total_unidad() == 50
    assert estaciones.capacidad_hora() == 5
    assert estaciones.tiempo_produccion(20) == 278


@pytest.mark.parametrize("cantidad, minutos", [(1, 50), (2, 62), (20, 278)])
def test_limite_tiempo_produccion(estaciones, cantidad, minutos):
    assert estaciones.tiempo_produccion(cantidad) == minutos


@pytest.mark.parametrize("cantidad", [0, -1, 2.5, "20"])
def test_limite_tiempo_produccion_invalido(estaciones, cantidad):
    with pytest.raises(ValueError):
        estaciones.tiempo_produccion(cantidad)


def test_estaciones_con_inspeccion(estaciones):
    ids = [e.estacion_id for e in estaciones.estaciones_inspeccion()]
    assert ids == ["EST-03", "EST-04", "EST-06"]


# Lista de materiales
def test_requerimientos_20_gabinetes(materiales):
    assert materiales.calcular_requerimientos("GAB-400", 20) == {
        "MP-001": 120, "MP-002": 320, "MP-003": 10, "MP-004": 60,
    }


def test_producto_sin_lista(materiales):
    with pytest.raises(ProductoNoEncontradoError):
        materiales.calcular_requerimientos("GAB-999", 1)


# Valor límite de stock: MP-001 (450 kg, 6 kg por gabinete) alcanza para 75
@pytest.mark.parametrize("cantidad, libera", [(75, True), (76, False)])
def test_limite_liberacion_por_mp001(ordenes, materiales, inventario,
                                     cantidad, libera):
    # MP-001: 450 kg / 6 kg = 75 gabinetes es el máximo
    ordenes.crear_orden("OP-L", "GAB-400", cantidad)
    if libera:
        orden = ordenes.liberar_orden("OP-L", materiales, inventario)
        assert orden.estado == EstadoOrden.LIBERADA
    else:
        with pytest.raises(StockInsuficienteError):
            ordenes.liberar_orden("OP-L", materiales, inventario)
        assert ordenes.buscar_orden("OP-L").estado == EstadoOrden.PENDIENTE


# CP-07 / RN-04: unidades incompatibles
def test_cp07_unidad_incompatible(datos, ordenes, materiales, inventario):
    texto = (datos / "inventario.csv").read_text(encoding="utf-8")
    (datos / "inventario.csv").write_text(
        texto.replace("MP-003,L,", "MP-003,gal,"), encoding="utf-8")
    from inventario.gestores import GestorInventario
    inventario = GestorInventario(datos / "inventario.csv")
    ordenes.crear_orden("OP-U", "GAB-400", 1)
    with pytest.raises(ValueError, match="Unidad"):
        ordenes.liberar_orden("OP-U", materiales, inventario)
    assert inventario.buscar_material("MP-001").inventario_actual == 450


# CP-08 / RN-05: si falla el guardado de la orden, se reingresa el material
def test_cp08_compensacion_si_falla_guardado(ordenes, materiales,
                                            inventario, monkeypatch):
    ordenes.crear_orden("OP-F", "GAB-400", 20)

    def falla(_):
        raise OSError("disco lleno")

    monkeypatch.setattr(ordenes, "_guardar", falla)
    with pytest.raises(OSError):
        ordenes.liberar_orden("OP-F", materiales, inventario)
    assert inventario.buscar_material("MP-001").inventario_actual == 450
    assert inventario.buscar_material("MP-003").inventario_actual == 80


# CP-17 / CP-18 / RN-10: edición y borrado según estado
def test_cp17_editar_solo_pendiente(ordenes, materiales, inventario):
    ordenes.crear_orden("OP-E", "GAB-400", 5)
    assert ordenes.actualizar_orden("OP-E", 6).cantidad == 6
    ordenes.liberar_orden("OP-E", materiales, inventario)
    with pytest.raises(OrdenNoEditableError):
        ordenes.actualizar_orden("OP-E", 7)


def test_cp18_eliminar_pendiente_o_cancelada(ordenes, materiales, inventario):
    ordenes.crear_orden("OP-A", "GAB-400", 1)
    ordenes.cancelar_orden("OP-A")
    ordenes.eliminar_orden("OP-A")
    assert ordenes.buscar_orden("OP-A") is None
    ordenes.crear_orden("OP-B", "GAB-400", 1)
    ordenes.liberar_orden("OP-B", materiales, inventario)
    with pytest.raises(OrdenNoEditableError):
        ordenes.eliminar_orden("OP-B")


def test_orden_duplicada_e_inexistente(ordenes):
    ordenes.crear_orden("OP-D", "GAB-400", 1)
    with pytest.raises(OrdenDuplicadaError):
        ordenes.crear_orden("OP-D", "GAB-400", 1)
    with pytest.raises(OrdenNoEncontradaError):
        ordenes.cancelar_orden("OP-X")


@pytest.mark.parametrize("cantidad", [0, -3, 1.5])
def test_orden_cantidad_invalida(ordenes, cantidad):
    with pytest.raises(ValueError):
        ordenes.crear_orden("OP-Q", "GAB-400", cantidad)


# Transiciones de la orden: recorrido válido y todas las inválidas
def test_recorrido_valido_orden(ordenes, materiales, inventario):
    ordenes.crear_orden("OP-R", "GAB-400", 20)
    ordenes.liberar_orden("OP-R", materiales, inventario)
    ordenes.iniciar_produccion("OP-R")
    assert ordenes.terminar_produccion("OP-R").estado == EstadoOrden.TERMINADA


VALIDAS = {
    ("pendiente", "liberada"), ("pendiente", "cancelada"),
    ("liberada", "en_produccion"), ("en_produccion", "terminada"),
}
INVALIDAS = [
    (a, b) for a in EstadoOrden for b in EstadoOrden
    if (a.value, b.value) not in VALIDAS
]


@pytest.mark.parametrize("actual, nuevo", INVALIDAS)
def test_transiciones_invalidas_orden(actual, nuevo):
    with pytest.raises(TransicionOrdenInvalidaError):
        validar_transicion(actual, nuevo)


def test_orden_persistida_se_recarga(datos, ordenes):
    from produccion.gestores import GestorOrdenes
    ordenes.crear_orden("OP-P", "GAB-400", 3, "PED-0101")
    otra = GestorOrdenes(datos / "ordenes.csv")
    assert otra.buscar_orden("OP-P").id_pedido == "PED-0101"
