from enum import StrEnum


class EstadoOrden(StrEnum):
    PENDIENTE = "pendiente"
    LIBERADA = "liberada"
    EN_PRODUCCION = "en_produccion"
    TERMINADA = "terminada"
    CANCELADA = "cancelada"


TRANSICIONES = {
    EstadoOrden.PENDIENTE: {
        EstadoOrden.LIBERADA,
        EstadoOrden.CANCELADA
    },
    EstadoOrden.LIBERADA: {
        EstadoOrden.EN_PRODUCCION
    },
    EstadoOrden.EN_PRODUCCION: {
        EstadoOrden.TERMINADA
    },
    EstadoOrden.TERMINADA: set(),
    EstadoOrden.CANCELADA: set()
}


class TransicionOrdenInvalidaError(Exception):
    pass


def validar_transicion(actual, nuevo):
    if nuevo not in TRANSICIONES[actual]:
        raise TransicionOrdenInvalidaError(
            f"No se permite cambiar de {actual} a {nuevo}"
        )
