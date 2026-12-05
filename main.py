from pathlib import Path
from inventario.gestores import GestorInventario
from rutas_app.gestores import (
    GestorClientes,
    GestorRutas,
    GestorPedidos
)
from produccion.gestores import (
    GestorEstaciones,
    GestorOrdenes
)

DATOS = Path(__file__).resolve().parent / "datos"


def main():
    print("Sistema integrado de Gabinetes del Bajío")

    # P2 - Pedidos y logística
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

    # P1 - Inventario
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

    # P3 - Producción y calidad
    print("\n--- Módulo de producción ---")

    estaciones = GestorEstaciones(DATOS / "estaciones.csv")
    ordenes = GestorOrdenes(DATOS / "ordenes.csv")

    print("Estaciones:", len(estaciones.listar_estaciones()))
    print("Órdenes:", len(ordenes.listar_ordenes()))

    print("Cuello de botella:", estaciones.cuello_botella().nombre)
    print("Tiempo de ciclo:", estaciones.tiempo_ciclo(), "min")
    print("Capacidad por hora:", estaciones.capacidad_hora())
    print("Tiempo para 20 gabinetes:",
          estaciones.tiempo_produccion(20), "min")

    print("\nEstaciones que requieren inspección:")

    for estacion in estaciones.estaciones_inspeccion():
        print(estacion.estacion_id, "-", estacion.nombre)


if __name__ == "__main__":
    main()
