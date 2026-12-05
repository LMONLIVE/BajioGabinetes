"""Entidades del sistema Rutas del Bajío."""


class Cliente:
    """Representa un cliente que solicita traslados de mercancía."""

    def __init__(
        self,
        id_cliente: str,
        nombre: str,
        ciudad: str,
        telefono: str,
    ) -> None:
        """Inicializa un cliente con campos de texto obligatorios."""
        campos = {
            "id_cliente": id_cliente,
            "nombre": nombre,
            "ciudad": ciudad,
            "telefono": telefono,
        }

        for campo, valor in campos.items():
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(
                    f"El campo {campo} debe ser texto y no estar vacío."
                )

        self.id_cliente = id_cliente.strip().upper()
        self.nombre = " ".join(nombre.split())
        self.ciudad = " ".join(ciudad.split())
        self.telefono = telefono.strip()

    def to_dict(self) -> dict[str, str]:
        """Convierte el cliente en un diccionario para guardarlo en CSV."""
        return {
            "id_cliente": self.id_cliente,
            "nombre": self.nombre,
            "ciudad": self.ciudad,
            "telefono": self.telefono,
        }

    @classmethod
    def from_dict(cls, datos: dict[str, str]) -> "Cliente":
        """Reconstruye un cliente desde una fila de CSV."""
        return cls(
            id_cliente=datos["id_cliente"],
            nombre=datos["nombre"],
            ciudad=datos["ciudad"],
            telefono=datos["telefono"],
        )

    def __str__(self) -> str:
        """Devuelve una descripción legible del cliente."""
        return (
            f"[{self.id_cliente}] {self.nombre} | "
            f"{self.ciudad} | Teléfono: {self.telefono}"
        )

    def __repr__(self) -> str:
        """Devuelve una representación útil para depurar."""
        return (
            f"Cliente(id_cliente={self.id_cliente!r}, "
            f"nombre={self.nombre!r}, ciudad={self.ciudad!r}, "
            f"telefono={self.telefono!r})"
        )


class Ruta:
    """Representa un trayecto con un transportista responsable."""

    def __init__(
        self,
        id_ruta: str,
        origen: str,
        destino: str,
        distancia_km: float,
        tiempo_estimado: float,
        transportista: str,
    ) -> None:
        """Inicializa una ruta con textos y medidas válidas."""
        from math import isfinite

        campos_texto = {
            "id_ruta": id_ruta,
            "origen": origen,
            "destino": destino,
            "transportista": transportista,
        }

        for campo, valor in campos_texto.items():
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(
                    f"El campo {campo} debe ser texto y no estar vacío."
                )

        medidas = {
            "distancia_km": distancia_km,
            "tiempo_estimado": tiempo_estimado,
        }

        for campo, valor in medidas.items():
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                raise ValueError(f"El campo {campo} debe ser numérico.")
            if not isfinite(valor) or valor <= 0:
                raise ValueError(
                    f"El campo {campo} debe ser finito y mayor que cero."
                )

        self.id_ruta = id_ruta.strip().upper()
        self.origen = " ".join(origen.split())
        self.destino = " ".join(destino.split())
        self.distancia_km = float(distancia_km)
        self.tiempo_estimado = float(tiempo_estimado)
        self.transportista = " ".join(transportista.split())

    def to_dict(self) -> dict[str, str | float]:
        """Convierte la ruta en un diccionario para CSV."""
        return {
            "id_ruta": self.id_ruta,
            "origen": self.origen,
            "destino": self.destino,
            "distancia_km": self.distancia_km,
            "tiempo_estimado": self.tiempo_estimado,
            "transportista": self.transportista,
        }

    @classmethod
    def from_dict(cls, datos: dict[str, str]) -> "Ruta":
        """Reconstruye una ruta y convierte los números leídos del CSV."""
        return cls(
            id_ruta=datos["id_ruta"],
            origen=datos["origen"],
            destino=datos["destino"],
            distancia_km=float(datos["distancia_km"]),
            tiempo_estimado=float(datos["tiempo_estimado"]),
            transportista=datos["transportista"],
        )

    def __str__(self) -> str:
        """Devuelve una descripción legible de la ruta."""
        return (
            f"[{self.id_ruta}] {self.origen} → {self.destino} | "
            f"{self.distancia_km} km | {self.tiempo_estimado} h | "
            f"Transportista: {self.transportista}"
        )

    def __repr__(self) -> str:
        """Devuelve una representación útil para depurar."""
        return (
            f"Ruta(id_ruta={self.id_ruta!r}, origen={self.origen!r}, "
            f"destino={self.destino!r}, distancia_km={self.distancia_km!r}, "
            f"tiempo_estimado={self.tiempo_estimado!r}, "
            f"transportista={self.transportista!r})"
        )


class Pedido:
    """Representa un traslado solicitado por un cliente."""

    def __init__(
        self,
        id_pedido: str,
        cliente: Cliente,
        producto: str,
        cantidad: int,
        origen: str,
        destino: str,
        fecha_pedido: str,
        ruta: Ruta | None = None,
    ) -> None:
        """Crea un pedido pendiente con datos y relaciones válidos."""
        from datetime import date

        from .estados import ESTADO_INICIAL

        campos = {
            "id_pedido": id_pedido,
            "producto": producto,
            "origen": origen,
            "destino": destino,
            "fecha_pedido": fecha_pedido,
        }

        for campo, valor in campos.items():
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(
                    f"El campo {campo} debe ser texto y no estar vacío."
                )

        if not isinstance(cliente, Cliente):
            raise ValueError("El pedido debe pertenecer a un Cliente.")

        if isinstance(cantidad, bool) or not isinstance(cantidad, int):
            raise ValueError("La cantidad debe ser un número entero.")

        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")

        fecha_texto = fecha_pedido.strip()
        try:
            fecha = date.fromisoformat(fecha_texto)
        except ValueError as error:
            raise ValueError(
                "La fecha debe ser válida y tener formato AAAA-MM-DD."
            ) from error

        if fecha.isoformat() != fecha_texto:
            raise ValueError("La fecha debe tener formato AAAA-MM-DD.")

        self.id_pedido = id_pedido.strip().upper()
        self.cliente = cliente
        self.producto = " ".join(producto.split())
        self.cantidad = cantidad
        self.origen = " ".join(origen.split())
        self.destino = " ".join(destino.split())
        self.fecha_pedido = fecha
        self._estado = ESTADO_INICIAL
        self._ruta = None

        if ruta is not None:
            self.asignar_ruta(ruta)

    @property
    def estado(self) -> str:
        """Permite consultar el estado sin asignarlo directamente."""
        return self._estado

    @property
    def ruta(self) -> Ruta | None:
        """Devuelve la ruta asignada, si existe."""
        return self._ruta

    def asignar_ruta(self, ruta: Ruta) -> None:
        """Asigna una ruta compatible mientras el pedido está pendiente."""
        if self.estado != "pendiente":
            raise ValueError(
                "Solo se puede asignar ruta a un pedido pendiente."
            )

        if not isinstance(ruta, Ruta):
            raise ValueError("Se debe proporcionar un objeto Ruta.")

        if (
            ruta.origen.casefold() != self.origen.casefold()
            or ruta.destino.casefold() != self.destino.casefold()
        ):
            raise ValueError(
                "La ruta no coincide con el origen y destino del pedido."
            )

        self._ruta = ruta

    def cambiar_estado(self, nuevo: str) -> None:
        """Valida la transición y los requisitos antes de cambiar el estado."""
        from .estados import validar_transicion

        validar_transicion(self.estado, nuevo)

        if nuevo == "en_transito":
            if self.ruta is None:
                raise ValueError(
                    "El pedido necesita una ruta antes de salir."
                )
            if (
                self.ruta.origen.casefold() != self.origen.casefold()
                or self.ruta.destino.casefold() != self.destino.casefold()
            ):
                raise ValueError(
                    "La ruta asignada ya no coincide con el pedido."
                )

        self._estado = nuevo

    def __str__(self) -> str:
        """Devuelve una descripción legible del pedido."""
        id_ruta = self.ruta.id_ruta if self.ruta else "sin ruta"
        return (
            f"[{self.id_pedido}] {self.producto} | "
            f"Cantidad: {self.cantidad} | Cliente: {self.cliente.id_cliente} | "
            f"Estado: {self.estado} | Ruta: {id_ruta}"
        )

    def to_dict(self) -> dict[str, str]:
        """Convierte el pedido a una fila CSV con referencias por ID."""
        return {
            "id_pedido": self.id_pedido,
            "id_cliente": self.cliente.id_cliente,
            "producto": self.producto,
            "cantidad": str(self.cantidad),
            "origen": self.origen,
            "destino": self.destino,
            "fecha_pedido": self.fecha_pedido.isoformat(),
            "estado": self.estado,
            "id_ruta": self.ruta.id_ruta if self.ruta else "",
        }

    @classmethod
    def from_dict(
        cls,
        datos: dict[str, str],
        clientes: dict[str, Cliente],
        rutas: dict[str, Ruta],
    ) -> "Pedido":
        """Reconstruye un pedido usando clientes y rutas ya cargados.

        Raises:
            KeyError: Si falta una columna requerida.
            ValueError: Si los datos o las referencias son inválidos.
        """
        from .estados import ESTADOS

        id_cliente = datos["id_cliente"].strip().upper()
        id_ruta = datos["id_ruta"].strip().upper()
        estado = datos["estado"]

        if id_cliente not in clientes:
            raise ValueError(f"No existe el cliente {id_cliente!r}.")

        if id_ruta and id_ruta not in rutas:
            raise ValueError(f"No existe la ruta {id_ruta!r}.")

        if estado not in ESTADOS:
            raise ValueError(f"Estado guardado inválido: {estado!r}.")

        if estado in ("en_transito", "entregado") and not id_ruta:
            raise ValueError(
                "Un pedido en tránsito o entregado debe tener ruta."
            )

        try:
            cantidad = int(datos["cantidad"])
        except (ValueError, TypeError) as error:
            raise ValueError(
                "La cantidad guardada debe representar un entero."
            ) from error

        pedido = cls(
            id_pedido=datos["id_pedido"],
            cliente=clientes[id_cliente],
            producto=datos["producto"],
            cantidad=cantidad,
            origen=datos["origen"],
            destino=datos["destino"],
            fecha_pedido=datos["fecha_pedido"],
            ruta=rutas[id_ruta] if id_ruta else None,
        )

        # Restauración de un registro existente previamente validado.
        pedido._estado = estado
        return pedido

    def __repr__(self) -> str:
        """Devuelve una representación técnica sin expandir relaciones."""
        id_ruta = self.ruta.id_ruta if self.ruta else None
        return (
            f"Pedido(id_pedido={self.id_pedido!r}, "
            f"id_cliente={self.cliente.id_cliente!r}, "
            f"estado={self.estado!r}, id_ruta={id_ruta!r})"
        )
