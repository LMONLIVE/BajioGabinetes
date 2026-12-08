"""Pruebas del módulo de pedidos y logística (RN-08, RN-09, RN-11)."""
import pytest

from rutas_app.estados import TransicionInvalidaError, validar_transicion
from rutas_app.limpieza import FilaInvalidaError, limpiar_fila_pedido
from rutas_app.modelos import Cliente, Pedido, Ruta


def _pedido(clientes, id_pedido="PED-0200", origen="León", destino="Irapuato"):
    return Pedido(id_pedido, clientes.buscar_cliente("CLI-011"),
                  "Tornillos", 10, origen, destino, "2026-12-01")


# CP-13 / RN-08: ruta compatible
def test_cp13_asignar_ruta_compatible(pedidos, clientes):
    pedidos.crear_pedido(_pedido(clientes))
    assert pedidos.asignar_ruta("PED-0200", "RUTA-01") is True
    assert pedidos.buscar_pedido("PED-0200").ruta.id_ruta == "RUTA-01"


# CP-14 / RN-08: origen/destino distintos o pedido no pendiente
def test_cp14_ruta_incompatible(pedidos, clientes):
    pedidos.crear_pedido(_pedido(clientes))
    with pytest.raises(ValueError, match="no coincide"):
        pedidos.asignar_ruta("PED-0200", "RUTA-02")


def test_cp14_ruta_a_pedido_en_transito(pedidos):
    with pytest.raises(ValueError, match="pendiente"):
        pedidos.asignar_ruta("PED-0001", "RUTA-03")


# CP-15 / CP-16 / RN-09: protección de clientes y rutas con pedidos
def test_cp15_no_eliminar_cliente_con_pedidos(clientes, pedidos):
    with pytest.raises(ValueError, match="pedidos asociados"):
        clientes.eliminar_cliente("CLI-010", pedidos)


def test_cp16_no_modificar_ni_eliminar_ruta_en_uso(rutas, pedidos):
    with pytest.raises(ValueError):
        rutas.actualizar_ruta("RUTA-01", pedidos, distancia_km=31.0)
    with pytest.raises(ValueError):
        rutas.eliminar_ruta("RUTA-01", pedidos)


def test_crud_cliente(clientes, pedidos):
    clientes.crear_cliente(Cliente("CLI-099", "Prueba S.A.", "Celaya", "461-000-0000"))
    with pytest.raises(ValueError):
        clientes.crear_cliente(Cliente("CLI-099", "Otro", "León", "1"))
    assert clientes.actualizar_cliente("CLI-099", ciudad="León") is True
    assert clientes.eliminar_cliente("CLI-099", pedidos) is True
    assert clientes.buscar_cliente("CLI-099") is None


def test_crud_ruta_libre(rutas, pedidos):
    rutas.crear_ruta(Ruta("RUTA-09", "Celaya", "Guanajuato Capital", 80, 1.5, "Ana"))
    assert rutas.actualizar_ruta("RUTA-09", pedidos, tiempo_estimado=1.4) is True
    assert rutas.eliminar_ruta("RUTA-09", pedidos) is True


# Transiciones del pedido
@pytest.mark.parametrize("actual, nuevo", [
    ("pendiente", "entregado"), ("en_transito", "pendiente"),
    ("en_transito", "cancelado"), ("entregado", "pendiente"),
    ("cancelado", "pendiente"), ("entregado", "cancelado"),
])
def test_transiciones_invalidas_pedido(actual, nuevo):
    with pytest.raises(TransicionInvalidaError):
        validar_transicion(actual, nuevo)


def test_estado_desconocido():
    with pytest.raises(ValueError):
        validar_transicion("pendiente", "perdido")


def test_en_transito_requiere_ruta(pedidos):
    with pytest.raises(ValueError, match="ruta"):
        pedidos.cambiar_estado("PED-0006", "en_transito")


def test_eliminar_pedido_segun_estado(pedidos):
    with pytest.raises(ValueError):
        pedidos.eliminar_pedido("PED-0001")
    assert pedidos.eliminar_pedido("PED-0006") is True


# CP-19 / RN-11: partición de filas del lote
FILA_OK = {
    "id_pedido": " ped-0300 ", "id_cliente": "cli-011",
    "producto": "Tornillos  1/4", "cantidad": "15", "origen": "León",
    "destino": "Irapuato", "fecha_pedido": "2026-12-01",
    "estado": "", "id_ruta": "",
}


def test_cp19_fila_valida_se_normaliza():
    limpia = limpiar_fila_pedido(dict(FILA_OK))
    assert limpia["id_pedido"] == "PED-0300"
    assert limpia["producto"] == "Tornillos 1/4"
    assert limpia["estado"] == "pendiente"


@pytest.mark.parametrize("campo, valor", [
    ("cantidad", "0"), ("cantidad", "-1"), ("cantidad", "1.5"),
    ("fecha_pedido", "2026-13-01"), ("fecha_pedido", "01/12/2026"),
    ("estado", "entregado"), ("id_cliente", ""),
])
def test_cp19_filas_invalidas(campo, valor):
    fila = dict(FILA_OK)
    fila[campo] = valor
    with pytest.raises(FilaInvalidaError):
        limpiar_fila_pedido(fila)


def test_cp19_cargar_lote_aisla_rechazos(tmp_path, pedidos):
    lote = tmp_path / "lote.csv"
    lote.write_text(
        "id_pedido,id_cliente,producto,cantidad,origen,destino,fecha_pedido,estado,id_ruta\n"
        "PED-0300,CLI-011,Tornillos,15,León,Irapuato,2026-12-01,,\n"
        "PED-0301,CLI-999,Tornillos,15,León,Irapuato,2026-12-01,,\n"
        "PED-0302,CLI-011,Tornillos,0,León,Irapuato,2026-12-01,,\n"
        "PED-0303,CLI-012,Cable,5,León,Celaya,2026-12-02,,RUTA-02\n",
        encoding="utf-8")
    reporte = pedidos.cargar_lote(lote)
    assert (reporte["leidas"], reporte["aceptadas"], reporte["rechazadas"]) == (4, 2, 2)
    assert pedidos.buscar_pedido("PED-0303") is not None
    assert pedidos.buscar_pedido("PED-0301") is None
