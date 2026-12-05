"""Limpieza y validación de filas para importar pedidos nuevos."""

import re
from datetime import date


COLUMNAS_PEDIDOS = [
    "id_pedido", "id_cliente", "producto", "cantidad",
    "origen", "destino", "fecha_pedido", "estado", "id_ruta",
]


class FilaInvalidaError(ValueError):
    """Indica que una fila debe rechazarse y explica el motivo."""


def limpiar_fila_pedido(
    fila: dict[str, str | None],
) -> dict[str, str]:
    """Devuelve una fila normalizada o lanza FilaInvalidaError."""
    if None in fila:
        raise FilaInvalidaError("La fila contiene columnas adicionales.")

    limpia: dict[str, str] = {}

    for campo in COLUMNAS_PEDIDOS:
        valor = fila.get(campo)

        if valor is None:
            valor = ""

        if not isinstance(valor, str):
            raise FilaInvalidaError(
                f"El campo {campo} debe llegar como texto."
            )

        limpia[campo] = valor.strip()

    for campo in ("id_pedido", "id_cliente", "id_ruta"):
        limpia[campo] = limpia[campo].upper()

    for campo in ("producto", "origen", "destino"):
        limpia[campo] = " ".join(limpia[campo].split())

    obligatorios = (
        "id_pedido", "id_cliente", "producto",
        "origen", "destino", "fecha_pedido",
    )

    for campo in obligatorios:
        if not limpia[campo]:
            raise FilaInvalidaError(
                f"El campo {campo} es obligatorio."
            )

    if not re.fullmatch(r"[0-9]+", limpia["cantidad"]):
        raise FilaInvalidaError(
            "La cantidad debe contener únicamente dígitos enteros."
        )

    try:
        cantidad = int(limpia["cantidad"])
    except ValueError as error:
        raise FilaInvalidaError(
            "La cantidad no puede convertirse a un entero."
        ) from error

    if cantidad <= 0:
        raise FilaInvalidaError(
            "La cantidad debe ser mayor que cero."
        )

    limpia["cantidad"] = str(cantidad)

    try:
        fecha = date.fromisoformat(limpia["fecha_pedido"])
    except ValueError as error:
        raise FilaInvalidaError(
            "La fecha debe ser válida y tener formato AAAA-MM-DD."
        ) from error

    if fecha.isoformat() != limpia["fecha_pedido"]:
        raise FilaInvalidaError(
            "La fecha debe tener formato AAAA-MM-DD."
        )

    limpia["estado"] = limpia["estado"].lower() or "pendiente"

    if limpia["estado"] != "pendiente":
        raise FilaInvalidaError(
            "Los pedidos nuevos del lote deben comenzar en pendiente."
        )

    return limpia
