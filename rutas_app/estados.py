"""Estados y transiciones del ciclo de vida del pedido."""

from types import MappingProxyType


ESTADOS = (
    "pendiente",
    "en_transito",
    "entregado",
    "cancelado",
)

ESTADO_INICIAL = "pendiente"

TRANSICIONES = MappingProxyType({
    "pendiente": frozenset({"en_transito", "cancelado"}),
    "en_transito": frozenset({"entregado"}),
    "entregado": frozenset(),
    "cancelado": frozenset(),
})


class TransicionInvalidaError(ValueError):
    """Indica que un cambio no está permitido desde el estado actual."""


def validar_transicion(actual: str, nuevo: str) -> None:
    """Valida un cambio de estado sin modificar datos.

    Raises:
        ValueError: Si alguno de los estados no pertenece al catálogo.
        TransicionInvalidaError: Si la transición no está permitida.
    """
    if actual not in ESTADOS:
        raise ValueError(f"Estado actual inválido: {actual!r}")

    if nuevo not in ESTADOS:
        raise ValueError(f"Estado nuevo inválido: {nuevo!r}")

    if nuevo not in TRANSICIONES[actual]:
        raise TransicionInvalidaError(
            f"No se permite cambiar de {actual!r} a {nuevo!r}."
        )
