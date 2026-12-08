"""Fixtures compartidas: cada prueba trabaja sobre una copia temporal de datos/."""
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from inventario.gestores import GestorInventario  # noqa: E402
from produccion.gestores import GestorEstaciones, GestorOrdenes  # noqa: E402
from produccion.integracion import ServicioIntegracion  # noqa: E402
from produccion.materiales import GestorListaMateriales  # noqa: E402
from rutas_app.gestores import GestorClientes, GestorPedidos, GestorRutas  # noqa: E402


@pytest.fixture
def datos(tmp_path):
    destino = tmp_path / "datos"
    shutil.copytree(RAIZ / "datos", destino)
    return destino


@pytest.fixture
def inventario(datos):
    return GestorInventario(datos / "inventario.csv")


@pytest.fixture
def materiales(datos):
    return GestorListaMateriales(datos / "materiales.csv")


@pytest.fixture
def estaciones(datos):
    return GestorEstaciones(datos / "estaciones.csv")


@pytest.fixture
def ordenes(datos):
    return GestorOrdenes(datos / "ordenes.csv")


@pytest.fixture
def clientes(datos):
    return GestorClientes(datos / "clientes.csv")


@pytest.fixture
def rutas(datos):
    return GestorRutas(datos / "rutas.csv")


@pytest.fixture
def pedidos(datos, clientes, rutas):
    return GestorPedidos(datos / "pedidos.csv", clientes, rutas)


@pytest.fixture
def servicio(pedidos, ordenes, materiales, inventario):
    return ServicioIntegracion(pedidos, ordenes, materiales, inventario)
