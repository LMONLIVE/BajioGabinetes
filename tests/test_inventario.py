"""Pruebas unitarias del módulo de inventario (RN-01, RN-02, RN-03)."""
import math

import pytest

from inventario.gestores import (
    MaterialDuplicadoError,
    MaterialNoEncontradoError,
    StockInsuficienteError,
)
from inventario.modelos import Material


# CP-01 / RN-01: retiro de todo o nada exitoso
def test_cp01_retiro_completo_descuenta_todos(inventario):
    inventario.retirar_materiales({"MP-001": 120, "MP-003": 10})
    assert inventario.buscar_material("MP-001").inventario_actual == 330
    assert inventario.buscar_material("MP-003").inventario_actual == 70


# CP-02 / RN-01: si un material falta, no se descuenta ninguno ni cambia el CSV
def test_cp02_retiro_parcial_no_modifica_nada(inventario):
    antes = inventario.archivo.read_bytes()
    with pytest.raises(StockInsuficienteError):
        inventario.retirar_materiales({"MP-001": 10, "MP-003": 81})
    assert inventario.buscar_material("MP-001").inventario_actual == 450
    assert inventario.archivo.read_bytes() == antes


# CP-03 / RN-02: valores límite del retiro (igual al disponible y uno más)
def test_cp03_limite_retiro_igual_al_disponible(inventario):
    inventario.retirar_stock("MP-003", 80)
    assert inventario.buscar_material("MP-003").inventario_actual == 0


def test_cp03_limite_retiro_supera_por_una_unidad(inventario):
    with pytest.raises(StockInsuficienteError):
        inventario.retirar_stock("MP-003", 80.01)


# CP-04 / RN-02: cantidades no válidas
@pytest.mark.parametrize("cantidad", [0, -1, math.inf, math.nan])
def test_cp04_cantidad_invalida_en_ingreso(inventario, cantidad):
    with pytest.raises(ValueError):
        inventario.ingresar_stock("MP-001", cantidad)


@pytest.mark.parametrize("cantidad", [0, -5, math.inf])
def test_cp04_cantidad_invalida_en_retiro(inventario, cantidad):
    with pytest.raises(ValueError):
        inventario.retirar_stock("MP-001", cantidad)


@pytest.mark.parametrize("inv, minimo", [(-1, 10), (10, -1), (math.nan, 0)])
def test_cp04_material_con_valores_negativos(inv, minimo):
    with pytest.raises(ValueError):
        Material("MP-900", "kg", inv, minimo)


# CP-05 / RN-03: alerta cuando existencia <= mínimo (MP-003 del caso)
def test_cp05_alerta_mp003(inventario):
    ids = [m.material_id for m in inventario.alertas_stock()]
    assert ids == ["MP-003"]


# CP-06 / RN-03: valores límite de la alerta
@pytest.mark.parametrize(
    "existencia, esperado", [(99, True), (100, True), (101, False)]
)
def test_cp06_limite_alerta(existencia, esperado):
    assert Material("MP-X", "L", existencia, 100).requiere_reposicion is esperado


# CRUD de materiales
def test_crud_material(inventario):
    inventario.crear_material(Material("MP-005", "pieza", 10, 5))
    with pytest.raises(MaterialDuplicadoError):
        inventario.crear_material(Material("MP-005", "pieza", 1, 1))
    assert inventario.actualizar_material("MP-005", 8).stock_minimo == 8
    inventario.eliminar_material("MP-005")
    assert inventario.buscar_material("MP-005") is None
    with pytest.raises(MaterialNoEncontradoError):
        inventario.eliminar_material("MP-005")


def test_retiro_material_inexistente(inventario):
    with pytest.raises(MaterialNoEncontradoError):
        inventario.retirar_materiales({"MP-999": 1})
