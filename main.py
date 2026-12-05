from pathlib import Path
from inventario.gestores import GestorInventario
from rutas_app.gestores import (
    GestorClientes,
    GestorRutas,
    GestorPedidos
)

DATOS = Path(__file__).resolve().parent / "datos"


def main():
    print("Sistema integrado de Gabinetes del Bajío")

    print("\n--- Módulo de pedidos y logística ---")

    clientes = GestorClientes(str(DATOS / "clientes.csv"))
    rutas = GestorRutas(str(DATOS / "rutas.csv"))
    pedidos = GestorPedidos(
        str(DATOS / "pedidos.csv"), clientes, rutas
    )

    print("Clientes:", len(clientes.listar_clientes()))
    print("Rutas:", len(rutas.listar_rutas()))
    print("Pedidos:", len(pedidos.listar_pedidos()))

    print("\nPedido del caso de estudio:")
    print(pedidos.buscar_pedido("PED-0101"))

    print("\n--- Módulo de inventario ---")

    inventario = GestorInventario(DATOS / "inventario.csv")

    for material in inventario.listar_materiales():
        print(
            material.material_id,
            material.inventario_actual,
            material.unidad
        )

    print("\nAlertas de stock mínimo:")

    for material in inventario.alertas_stock():
        print(material.material_id, "- Requiere reposición")


if __name__ == "__main__":
    main()
