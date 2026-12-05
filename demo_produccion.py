from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

from inventario.gestores import GestorInventario
from produccion.gestores import GestorOrdenes
from produccion.materiales import GestorListaMateriales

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

        orden = ordenes.crear_orden(
            "OP-0001",
            "GAB-400",
            20,
            "PED-0101"
        )

        print("Orden creada:", orden)

        print("\n--- Requerimientos ---")

        for resultado in materiales.verificar_disponibilidad(
            "GAB-400", 20, inventario
        ):
            print(resultado)

        ordenes.liberar_orden(
            "OP-0001", materiales, inventario
        )

        print("\n--- Inventario restante ---")

        for material in inventario.listar_materiales():
            print(
                material.material_id,
                material.inventario_actual,
                material.unidad
            )

        ordenes.iniciar_produccion("OP-0001")
        ordenes.terminar_produccion("OP-0001")

        print("\nOrden final:")
        print(ordenes.buscar_orden("OP-0001"))


if __name__ == "__main__":
    main()
