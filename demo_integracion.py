from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

from inventario.gestores import GestorInventario
from rutas_app.gestores import (
    GestorClientes,
    GestorRutas,
    GestorPedidos
)
from produccion.gestores import GestorOrdenes
from produccion.materiales import GestorListaMateriales
from produccion.integracion import ServicioIntegracion

DATOS = Path(__file__).resolve().parent / "datos"


def main():
    with TemporaryDirectory() as carpeta:
        temporal = Path(carpeta)

        for archivo in [
            "inventario.csv",
            "clientes.csv",
            "rutas.csv",
            "pedidos.csv"
        ]:
            copyfile(DATOS / archivo, temporal / archivo)

        clientes = GestorClientes(temporal / "clientes.csv")
        rutas = GestorRutas(temporal / "rutas.csv")

        pedidos = GestorPedidos(
            temporal / "pedidos.csv", clientes, rutas
        )

        inventario = GestorInventario(
            temporal / "inventario.csv"
        )

        ordenes = GestorOrdenes(
            temporal / "ordenes.csv"
        )

        materiales = GestorListaMateriales(
            DATOS / "materiales.csv"
        )

        servicio = ServicioIntegracion(
            pedidos, ordenes, materiales, inventario
        )

        print("--- Pedido original ---")
        print(pedidos.buscar_pedido("PED-0101"))

        print("\n--- Generar orden ---")
        print(servicio.generar_orden(
            "OP-0001", "PED-0101"
        ))

        print("\nPedido listo antes de producir:")
        print(servicio.pedido_listo("PED-0101"))

        # Validar despacho anticipado
        print("\n--- Intento de despacho anticipado ---")

        try:
            pedidos.cambiar_estado("PED-0101", "en_transito")
        except ValueError as error:
            print("Despacho rechazado:", error)
            assert "orden de producción terminada" in str(error)
        else:
            raise AssertionError("El despacho debió rechazarse")

        print("\n--- Liberar orden ---")
        print(servicio.liberar_orden("OP-0001"))

        print("\n--- Iniciar producción ---")
        print(ordenes.iniciar_produccion("OP-0001"))

        print("\n--- Terminar producción ---")
        print(ordenes.terminar_produccion("OP-0001"))

        print("\nPedido listo después de producir:")
        print(servicio.pedido_listo("PED-0101"))

        assert pedidos.verificador_produccion("PED-0101")

        print("\n--- Inventario restante ---")

        for material in inventario.listar_materiales():
            print(
                material.material_id,
                material.inventario_actual,
                material.unidad
            )

        print("\nValidación de integración superada")


if __name__ == "__main__":
    main()
