from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

from inventario.gestores import (
    GestorInventario,
    StockInsuficienteError
)
from produccion.gestores import GestorOrdenes
from produccion.materiales import GestorListaMateriales
from produccion.estados import EstadoOrden

DATOS = Path(__file__).resolve().parent / "datos"


def main():
    with TemporaryDirectory() as carpeta:
        temporal = Path(carpeta)

        copyfile(
            DATOS / "inventario.csv",
            temporal / "inventario.csv"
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

        # Orden que supera el inventario disponible
        ordenes.crear_orden(
            "OP-0002", "GAB-400", 100
        )

        antes = inventario.listar_materiales()
        csv_antes = inventario.archivo.read_bytes()

        print("--- Validación de todo o nada ---")

        try:
            ordenes.liberar_orden(
                "OP-0002", materiales, inventario
            )
        except StockInsuficienteError as error:
            print("Liberación rechazada:", error)
        else:
            raise AssertionError(
                "La orden no debió liberarse"
            )

        despues = inventario.listar_materiales()
        orden = ordenes.buscar_orden("OP-0002")

        assert antes == despues
        assert csv_antes == inventario.archivo.read_bytes()
        assert orden.estado == EstadoOrden.PENDIENTE

        print("Inventario sin modificaciones:", antes == despues)
        print("Estado de la orden:", orden.estado)
        print("Validación superada correctamente")


if __name__ == "__main__":
    main()
