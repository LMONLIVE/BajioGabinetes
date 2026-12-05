"""Gestores del sistema y persistencia en archivos CSV."""

import csv
import os
import tempfile
from pathlib import Path

from .modelos import Cliente, Ruta, Pedido


class GestorClientes:
    """Administra clientes con persistencia en CSV."""

    CAMPOS_CSV = ["id_cliente", "nombre", "ciudad", "telefono"]

    def __init__(self, ruta_archivo: str | Path) -> None:
        """Establece el archivo y carga los clientes existentes."""
        self.ruta_archivo = Path(ruta_archivo)
        self._clientes: dict[str, Cliente] = {}
        self.rechazos_carga: list[dict[str, str | int]] = []
        self.cargar()

    def cargar(self) -> None:
        """Carga clientes y registra las filas inválidas sin sobrescribir CSV."""
        clientes: dict[str, Cliente] = {}
        rechazos: list[dict[str, str | int]] = []

        try:
            archivo = self.ruta_archivo.open(
                "r", encoding="utf-8-sig", newline=""
            )
        except FileNotFoundError:
            self._clientes = {}
            self.rechazos_carga = []
            return

        with archivo:
            lector = csv.DictReader(archivo)
            if lector.fieldnames != self.CAMPOS_CSV:
                raise ValueError(
                    f"El CSV de clientes debe tener estas columnas "
                    f"en este orden: {self.CAMPOS_CSV}"
                )

            for fila in lector:
                try:
                    if None in fila:
                        raise ValueError("La fila contiene columnas adicionales.")

                    cliente = Cliente.from_dict(fila)
                    if cliente.id_cliente in clientes:
                        raise ValueError("Identificador de cliente duplicado.")

                    clientes[cliente.id_cliente] = cliente
                except (ValueError, KeyError, TypeError) as error:
                    rechazos.append({
                        "linea": lector.line_num,
                        "motivo": str(error),
                    })

        self._clientes = clientes
        self.rechazos_carga = rechazos

    def _guardar_coleccion(self, clientes: dict[str, Cliente]) -> None:
        """Escribe un archivo temporal y reemplaza el CSV al terminar."""
        if self.rechazos_carga:
            raise ValueError(
                "Guardado bloqueado: el CSV principal tiene filas rechazadas. "
                "Corrige el archivo y vuelve a ejecutar cargar()."
            )

        self.ruta_archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=self.ruta_archivo.parent,
                prefix="clientes_",
                suffix=".tmp",
                delete=False,
            ) as archivo:
                temporal = Path(archivo.name)
                escritor = csv.DictWriter(
                    archivo, fieldnames=self.CAMPOS_CSV
                )
                escritor.writeheader()
                for cliente in clientes.values():
                    escritor.writerow(cliente.to_dict())

            os.replace(temporal, self.ruta_archivo)
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)

    def guardar(self) -> None:
        """Guarda los clientes actualmente cargados."""
        self._guardar_coleccion(self._clientes)

    def buscar_cliente(self, id_cliente: str) -> Cliente | None:
        """Devuelve el cliente solicitado o None si no existe."""
        if not isinstance(id_cliente, str) or not id_cliente.strip():
            raise ValueError("El identificador debe ser texto no vacío.")

        return self._clientes.get(id_cliente.strip().upper())

    def listar_clientes(self) -> list[Cliente]:
        """Devuelve una lista de los clientes cargados."""
        return list(self._clientes.values())

    def crear_cliente(self, cliente: Cliente) -> None:
        """Agrega y guarda un cliente; rechaza identificadores duplicados."""
        if not isinstance(cliente, Cliente):
            raise ValueError("Se debe proporcionar un objeto Cliente.")

        if self.buscar_cliente(cliente.id_cliente) is not None:
            raise ValueError(
                f"Ya existe el cliente {cliente.id_cliente!r}."
            )

        nuevos = dict(self._clientes)
        nuevos[cliente.id_cliente] = cliente

        self._guardar_coleccion(nuevos)
        self._clientes = nuevos

    def actualizar_cliente(
        self,
        id_cliente: str,
        **nuevos_datos: str,
    ) -> bool:
        """Actualiza campos permitidos y persiste antes de confirmar.

        Returns:
            True si se actualizó; False si el cliente no existe.

        Raises:
            ValueError: Si un campo no está permitido o un dato es inválido.
            OSError: Si no se puede guardar el archivo.
        """
        permitidos = {"nombre", "ciudad", "telefono"}
        desconocidos = set(nuevos_datos) - permitidos

        if desconocidos:
            raise ValueError(
                f"No se pueden actualizar estos campos: "
                f"{sorted(desconocidos)}"
            )

        cliente = self.buscar_cliente(id_cliente)
        if cliente is None:
            return False

        if not nuevos_datos:
            raise ValueError("Se debe indicar al menos un campo.")

        datos = cliente.to_dict()
        datos.update(nuevos_datos)

        actualizado = Cliente.from_dict(datos)

        nuevos = dict(self._clientes)
        nuevos[cliente.id_cliente] = actualizado
        self._guardar_coleccion(nuevos)

        cliente.nombre = actualizado.nombre
        cliente.ciudad = actualizado.ciudad
        cliente.telefono = actualizado.telefono

        return True


    def eliminar_cliente(
        self,
        id_cliente: str,
        gestor_pedidos: "GestorPedidos",
    ) -> bool:
        """Elimina un cliente únicamente si ningún pedido lo utiliza."""
        if not isinstance(gestor_pedidos, GestorPedidos):
            raise ValueError("Se requiere un GestorPedidos.")

        if gestor_pedidos.gestor_clientes is not self:
            raise ValueError(
                "El gestor de pedidos debe utilizar este gestor de clientes."
            )

        cliente = self.buscar_cliente(id_cliente)
        if cliente is None:
            return False

        if any(
            pedido.cliente.id_cliente == cliente.id_cliente
            for pedido in gestor_pedidos.listar_pedidos()
        ):
            raise ValueError(
                "No se puede eliminar un cliente con pedidos asociados."
            )

        nuevos = dict(self._clientes)
        del nuevos[cliente.id_cliente]

        self._guardar_coleccion(nuevos)
        self._clientes = nuevos
        return True


class GestorRutas:
    """Administra el catálogo de rutas con persistencia en CSV."""

    CAMPOS_CSV = [
        "id_ruta", "origen", "destino", "distancia_km",
        "tiempo_estimado", "transportista",
    ]

    def __init__(self, ruta_archivo: str | Path) -> None:
        """Establece el archivo y carga las rutas existentes."""
        self.ruta_archivo = Path(ruta_archivo)
        self._rutas: dict[str, Ruta] = {}
        self.rechazos_carga: list[dict[str, str | int]] = []
        self.cargar()

    def cargar(self) -> None:
        """Carga las rutas y registra las filas inválidas."""
        rutas: dict[str, Ruta] = {}
        rechazos: list[dict[str, str | int]] = []

        try:
            archivo = self.ruta_archivo.open(
                "r", encoding="utf-8-sig", newline=""
            )
        except FileNotFoundError:
            self._rutas = {}
            self.rechazos_carga = []
            return

        with archivo:
            lector = csv.DictReader(archivo)
            if lector.fieldnames != self.CAMPOS_CSV:
                raise ValueError(
                    f"El CSV de rutas debe tener estas columnas "
                    f"en este orden: {self.CAMPOS_CSV}"
                )

            for fila in lector:
                try:
                    if None in fila:
                        raise ValueError("La fila contiene columnas adicionales.")

                    ruta = Ruta.from_dict(fila)
                    if ruta.id_ruta in rutas:
                        raise ValueError("Identificador de ruta duplicado.")

                    rutas[ruta.id_ruta] = ruta
                except (ValueError, KeyError, TypeError) as error:
                    rechazos.append({
                        "linea": lector.line_num,
                        "motivo": str(error),
                    })

        self._rutas = rutas
        self.rechazos_carga = rechazos

    def _guardar_coleccion(self, rutas: dict[str, Ruta]) -> None:
        """Prepara el CSV y reemplaza el anterior al terminar."""
        if self.rechazos_carga:
            raise ValueError(
                "Guardado bloqueado: el CSV principal tiene filas rechazadas. "
                "Corrige el archivo y vuelve a ejecutar cargar()."
            )

        self.ruta_archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=self.ruta_archivo.parent,
                prefix="rutas_",
                suffix=".tmp",
                delete=False,
            ) as archivo:
                temporal = Path(archivo.name)
                escritor = csv.DictWriter(
                    archivo, fieldnames=self.CAMPOS_CSV
                )
                escritor.writeheader()
                for ruta in rutas.values():
                    escritor.writerow(ruta.to_dict())

            os.replace(temporal, self.ruta_archivo)
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)

    def guardar(self) -> None:
        """Guarda las rutas actualmente cargadas."""
        self._guardar_coleccion(self._rutas)

    def buscar_ruta(self, id_ruta: str) -> Ruta | None:
        """Devuelve una ruta por su identificador o None."""
        if not isinstance(id_ruta, str) or not id_ruta.strip():
            raise ValueError("El identificador debe ser texto no vacío.")

        return self._rutas.get(id_ruta.strip().upper())

    def listar_rutas(self) -> list[Ruta]:
        """Devuelve una lista de las rutas cargadas."""
        return list(self._rutas.values())

    def crear_ruta(self, ruta: Ruta) -> None:
        """Registra y guarda una ruta con identificador único."""
        if not isinstance(ruta, Ruta):
            raise ValueError("Se debe proporcionar un objeto Ruta.")

        if self.buscar_ruta(ruta.id_ruta) is not None:
            raise ValueError(f"Ya existe la ruta {ruta.id_ruta!r}.")

        nuevas = dict(self._rutas)
        nuevas[ruta.id_ruta] = ruta
        self._guardar_coleccion(nuevas)
        self._rutas = nuevas


    def eliminar_ruta(
        self,
        id_ruta: str,
        gestor_pedidos: "GestorPedidos",
    ) -> bool:
        """Elimina una ruta únicamente si ningún pedido la utiliza."""
        if not isinstance(gestor_pedidos, GestorPedidos):
            raise ValueError("Se requiere un GestorPedidos.")

        if gestor_pedidos.gestor_rutas is not self:
            raise ValueError(
                "El gestor de pedidos debe utilizar este gestor de rutas."
            )

        ruta = self.buscar_ruta(id_ruta)
        if ruta is None:
            return False

        if any(
            pedido.ruta is not None
            and pedido.ruta.id_ruta == ruta.id_ruta
            for pedido in gestor_pedidos.listar_pedidos()
        ):
            raise ValueError(
                "No se puede eliminar una ruta con pedidos asociados."
            )

        nuevas = dict(self._rutas)
        del nuevas[ruta.id_ruta]

        self._guardar_coleccion(nuevas)
        self._rutas = nuevas
        return True


    def actualizar_ruta(
        self,
        id_ruta: str,
        gestor_pedidos: "GestorPedidos",
        **nuevos_datos: object,
    ) -> bool:
        """Corrige una ruta si ningún pedido la utiliza.

        Returns:
            True si se actualizó; False si la ruta no existe.

        Raises:
            ValueError: Si los datos son inválidos o existen pedidos asociados.
            OSError: Si no se puede guardar el archivo.
        """
        if not isinstance(gestor_pedidos, GestorPedidos):
            raise ValueError("Se requiere un GestorPedidos.")

        if gestor_pedidos.gestor_rutas is not self:
            raise ValueError(
                "El gestor de pedidos debe utilizar este gestor de rutas."
            )

        permitidos = {
            "origen", "destino", "distancia_km",
            "tiempo_estimado", "transportista",
        }
        desconocidos = set(nuevos_datos) - permitidos

        if desconocidos:
            raise ValueError(
                f"No se pueden actualizar estos campos: "
                f"{sorted(desconocidos)}"
            )

        ruta = self.buscar_ruta(id_ruta)
        if ruta is None:
            return False

        if not nuevos_datos:
            raise ValueError("Se debe indicar al menos un campo.")

        if any(
            pedido.ruta is not None
            and pedido.ruta.id_ruta == ruta.id_ruta
            for pedido in gestor_pedidos.listar_pedidos()
        ):
            raise ValueError(
                "No se puede modificar una ruta con pedidos asociados."
            )

        datos = ruta.to_dict()
        datos.update(nuevos_datos)
        actualizada = Ruta(**datos)

        nuevas = dict(self._rutas)
        nuevas[ruta.id_ruta] = actualizada
        self._guardar_coleccion(nuevas)

        ruta.origen = actualizada.origen
        ruta.destino = actualizada.destino
        ruta.distancia_km = actualizada.distancia_km
        ruta.tiempo_estimado = actualizada.tiempo_estimado
        ruta.transportista = actualizada.transportista

        return True


class GestorPedidos:
    """Administra pedidos relacionados con clientes y rutas."""

    CAMPOS_CSV = [
        "id_pedido", "id_cliente", "producto", "cantidad",
        "origen", "destino", "fecha_pedido", "estado", "id_ruta",
    ]

    def __init__(
        self,
        ruta_archivo: str | Path,
        gestor_clientes: GestorClientes,
        gestor_rutas: GestorRutas,
    ) -> None:
        """Recibe los gestores necesarios y carga los pedidos."""
        self.ruta_archivo = Path(ruta_archivo)
        self.gestor_clientes = gestor_clientes
        self.gestor_rutas = gestor_rutas
        self._pedidos: dict[str, Pedido] = {}
        self.rechazos_carga: list[dict[str, str | int]] = []
        self.cargar()

    def cargar(self) -> None:
        """Carga pedidos y registra las filas que no pueden reconstruirse."""
        pedidos: dict[str, Pedido] = {}
        rechazos: list[dict[str, str | int]] = []

        clientes = {
            cliente.id_cliente: cliente
            for cliente in self.gestor_clientes.listar_clientes()
        }
        rutas = {
            ruta.id_ruta: ruta
            for ruta in self.gestor_rutas.listar_rutas()
        }

        try:
            archivo = self.ruta_archivo.open(
                "r", encoding="utf-8-sig", newline=""
            )
        except FileNotFoundError:
            self._pedidos = {}
            self.rechazos_carga = []
            return

        with archivo:
            lector = csv.DictReader(archivo)
            if lector.fieldnames != self.CAMPOS_CSV:
                raise ValueError(
                    f"El CSV de pedidos debe tener estas columnas "
                    f"en este orden: {self.CAMPOS_CSV}"
                )

            for fila in lector:
                try:
                    if None in fila:
                        raise ValueError("La fila contiene columnas adicionales.")

                    if any(valor is None for valor in fila.values()):
                        raise ValueError("La fila tiene columnas sin completar.")

                    pedido = Pedido.from_dict(fila, clientes, rutas)

                    if pedido.id_pedido in pedidos:
                        raise ValueError("Identificador de pedido duplicado.")

                    pedidos[pedido.id_pedido] = pedido
                except (ValueError, KeyError, TypeError) as error:
                    rechazos.append({
                        "linea": lector.line_num,
                        "motivo": str(error),
                    })

        self._pedidos = pedidos
        self.rechazos_carga = rechazos

    def buscar_pedido(self, id_pedido: str) -> Pedido | None:
        """Devuelve un pedido por su identificador o None."""
        if not isinstance(id_pedido, str) or not id_pedido.strip():
            raise ValueError("El identificador debe ser texto no vacío.")

        return self._pedidos.get(id_pedido.strip().upper())

    def listar_pedidos(self) -> list[Pedido]:
        """Devuelve una lista de los pedidos cargados."""
        return list(self._pedidos.values())

    def _guardar_coleccion(self, pedidos: dict[str, Pedido]) -> None:
        """Prepara el CSV y reemplaza el anterior al terminar."""
        if self.rechazos_carga:
            raise ValueError(
                "Guardado bloqueado: el CSV principal tiene filas rechazadas. "
                "Corrige el archivo y vuelve a ejecutar cargar()."
            )

        self.ruta_archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=self.ruta_archivo.parent,
                prefix="pedidos_",
                suffix=".tmp",
                delete=False,
            ) as archivo:
                temporal = Path(archivo.name)
                escritor = csv.DictWriter(
                    archivo, fieldnames=self.CAMPOS_CSV
                )
                escritor.writeheader()

                for pedido in pedidos.values():
                    escritor.writerow(pedido.to_dict())

            os.replace(temporal, self.ruta_archivo)
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)

    def guardar(self) -> None:
        """Guarda los pedidos actualmente cargados."""
        self._guardar_coleccion(self._pedidos)

    def crear_pedido(self, pedido: Pedido) -> Pedido:
        """Valida, registra y guarda un pedido nuevo.

        Returns:
            El pedido registrado, relacionado con los catálogos del gestor.

        Raises:
            ValueError: Si hay duplicados, datos o referencias inválidas,
                o si el pedido no comienza en pendiente.
            OSError: Si no se puede guardar el archivo.
        """
        if not isinstance(pedido, Pedido):
            raise ValueError("Se debe proporcionar un objeto Pedido.")

        if pedido.estado != "pendiente":
            raise ValueError(
                "Un pedido nuevo debe comenzar en pendiente."
            )

        clientes = {
            cliente.id_cliente: cliente
            for cliente in self.gestor_clientes.listar_clientes()
        }
        rutas = {
            ruta.id_ruta: ruta
            for ruta in self.gestor_rutas.listar_rutas()
        }

        # Reconstruir valida nuevamente los datos y las referencias.
        registrado = Pedido.from_dict(
            pedido.to_dict(), clientes, rutas
        )

        if self.buscar_pedido(registrado.id_pedido) is not None:
            raise ValueError(
                f"Ya existe el pedido {registrado.id_pedido!r}."
            )

        nuevos = dict(self._pedidos)
        nuevos[registrado.id_pedido] = registrado

        self._guardar_coleccion(nuevos)
        self._pedidos = nuevos

        return registrado

    def _copiar_pedido(self, pedido: Pedido) -> Pedido:
        """Reconstruye una copia validada con las relaciones actuales."""
        clientes = {
            cliente.id_cliente: cliente
            for cliente in self.gestor_clientes.listar_clientes()
        }
        rutas = {
            ruta.id_ruta: ruta
            for ruta in self.gestor_rutas.listar_rutas()
        }

        return Pedido.from_dict(pedido.to_dict(), clientes, rutas)

    def _confirmar_cambio(
        self,
        original: Pedido,
        candidato: Pedido,
    ) -> None:
        """Guarda un candidato validado y después actualiza el original."""
        nuevos = dict(self._pedidos)
        nuevos[original.id_pedido] = candidato
        self._guardar_coleccion(nuevos)

        original.__dict__.update(candidato.__dict__)

    def asignar_ruta(self, id_pedido: str, id_ruta: str) -> bool:
        """Asigna una ruta registrada y compatible a un pedido pendiente.

        Returns:
            True si se asignó; False si el pedido no existe.
        """
        pedido = self.buscar_pedido(id_pedido)
        if pedido is None:
            return False

        ruta = self.gestor_rutas.buscar_ruta(id_ruta)
        if ruta is None:
            raise ValueError(f"No existe la ruta {id_ruta!r}.")

        candidato = self._copiar_pedido(pedido)
        candidato.asignar_ruta(ruta)
        self._confirmar_cambio(pedido, candidato)

        return True

    def cambiar_estado(self, id_pedido: str, nuevo: str) -> bool:
        """Valida y guarda una transición sin alterar datos cuando falla.

        Returns:
            True si se cambió el estado; False si el pedido no existe.
        """
        pedido = self.buscar_pedido(id_pedido)
        if pedido is None:
            return False

        candidato = self._copiar_pedido(pedido)
        candidato.cambiar_estado(nuevo)
        self._confirmar_cambio(pedido, candidato)

        return True

    def actualizar_pedido(
        self,
        id_pedido: str,
        **nuevos_datos: object,
    ) -> bool:
        """Corrige un pedido pendiente sin permitir cambios directos de estado.

        Returns:
            True si se actualizó; False si el pedido no existe.

        Raises:
            ValueError: Si los campos, datos o relaciones son inválidos,
                o si el pedido ya no está pendiente.
            OSError: Si no se puede guardar el archivo.
        """
        permitidos = {
            "id_cliente", "producto", "cantidad", "origen",
            "destino", "fecha_pedido", "id_ruta",
        }
        desconocidos = set(nuevos_datos) - permitidos

        if desconocidos:
            raise ValueError(
                f"No se pueden actualizar estos campos: "
                f"{sorted(desconocidos)}"
            )

        pedido = self.buscar_pedido(id_pedido)
        if pedido is None:
            return False

        if pedido.estado != "pendiente":
            raise ValueError(
                "Solo se pueden corregir los datos de un pedido pendiente."
            )

        if not nuevos_datos:
            raise ValueError("Se debe indicar al menos un campo.")

        fila = pedido.to_dict()

        for campo, valor in nuevos_datos.items():
            if campo == "cantidad":
                if isinstance(valor, bool) or not isinstance(valor, int):
                    raise ValueError("La cantidad debe ser un entero.")
                fila[campo] = str(valor)
            else:
                if not isinstance(valor, str):
                    raise ValueError(f"El campo {campo} debe ser texto.")
                fila[campo] = valor

        clientes = {
            cliente.id_cliente: cliente
            for cliente in self.gestor_clientes.listar_clientes()
        }
        rutas = {
            ruta.id_ruta: ruta
            for ruta in self.gestor_rutas.listar_rutas()
        }

        candidato = Pedido.from_dict(fila, clientes, rutas)
        self._confirmar_cambio(pedido, candidato)

        return True

    def eliminar_pedido(self, id_pedido: str) -> bool:
        """Elimina y guarda un pedido pendiente o cancelado.

        Returns:
            True si se eliminó; False si el pedido no existe.

        Raises:
            ValueError: Si el pedido está en tránsito o entregado.
            OSError: Si no se puede guardar el archivo.
        """
        pedido = self.buscar_pedido(id_pedido)
        if pedido is None:
            return False

        if pedido.estado not in ("pendiente", "cancelado"):
            raise ValueError(
                "Solo se pueden eliminar pedidos pendientes o cancelados."
            )

        nuevos = dict(self._pedidos)
        del nuevos[pedido.id_pedido]

        self._guardar_coleccion(nuevos)
        self._pedidos = nuevos

        return True

    def pedidos_por_cliente(self, id_cliente: str) -> list[Pedido]:
        """Devuelve todos los pedidos del cliente o una lista vacía."""
        cliente = self.gestor_clientes.buscar_cliente(id_cliente)
        if cliente is None:
            return []

        return [
            pedido
            for pedido in self._pedidos.values()
            if pedido.cliente.id_cliente == cliente.id_cliente
        ]

    def pendientes_por_transportista(
        self,
        transportista: str,
    ) -> list[Pedido]:
        """Devuelve pedidos pendientes de entregar del transportista.

        Incluye pendiente y en_transito. Excluye pedidos sin ruta,
        entregados y cancelados. Si no hay coincidencias, devuelve [].
        """
        if not isinstance(transportista, str) or not transportista.strip():
            raise ValueError("El nombre del transportista no debe estar vacío.")

        nombre = " ".join(transportista.split()).casefold()

        return [
            pedido
            for pedido in self._pedidos.values()
            if pedido.estado in ("pendiente", "en_transito")
            and pedido.ruta is not None
            and " ".join(
                pedido.ruta.transportista.split()
            ).casefold() == nombre
        ]

    def cargar_lote(self, ruta_lote: str | Path) -> dict[str, object]:
        """Importa pedidos nuevos y devuelve conteos y motivos de rechazo.

        Una fila inválida se rechaza y la lectura continúa.
        Los errores de archivo o de guardado se propagan al llamador.
        """
        from .limpieza import FilaInvalidaError, limpiar_fila_pedido

        ruta_lote = Path(ruta_lote)

        protegidos = {
            self.ruta_archivo.resolve(),
            self.gestor_clientes.ruta_archivo.resolve(),
            self.gestor_rutas.ruta_archivo.resolve(),
        }

        if ruta_lote.resolve() in protegidos:
            raise ValueError(
                "El lote debe ser un archivo diferente a los CSV principales."
            )

        clientes = {
            cliente.id_cliente: cliente
            for cliente in self.gestor_clientes.listar_clientes()
        }
        rutas = {
            ruta.id_ruta: ruta
            for ruta in self.gestor_rutas.listar_rutas()
        }

        nuevos = dict(self._pedidos)
        rechazos: list[dict[str, str | int]] = []
        leidas = 0
        aceptadas = 0

        with ruta_lote.open(
            "r", encoding="utf-8-sig", newline=""
        ) as archivo:
            lector = csv.DictReader(archivo, strict=True)

            if lector.fieldnames != self.CAMPOS_CSV:
                raise ValueError(
                    f"El lote debe tener estas columnas "
                    f"en este orden: {self.CAMPOS_CSV}"
                )

            for fila in lector:
                leidas += 1

                try:
                    if any(valor is None for valor in fila.values()):
                        raise FilaInvalidaError(
                            "La fila tiene columnas sin completar."
                        )

                    limpia = limpiar_fila_pedido(fila)
                    id_pedido = limpia["id_pedido"]

                    if id_pedido in nuevos:
                        raise FilaInvalidaError(
                            f"Identificador de pedido duplicado: {id_pedido}."
                        )

                    pedido = Pedido.from_dict(limpia, clientes, rutas)

                except (ValueError, KeyError, TypeError) as error:
                    rechazos.append({
                        "linea": lector.line_num,
                        "id_pedido": fila.get("id_pedido") or "",
                        "motivo": str(error),
                    })
                    continue

                nuevos[pedido.id_pedido] = pedido
                aceptadas += 1

        if aceptadas:
            self._guardar_coleccion(nuevos)
            self._pedidos = nuevos

        return {
            "archivo_origen": str(ruta_lote.resolve()),
            "leidas": leidas,
            "aceptadas": aceptadas,
            "rechazadas": len(rechazos),
            "rechazos": rechazos,
        }

    def exportar_rechazos(
        self,
        reporte: dict[str, object],
        ruta_rechazos: str | Path,
    ) -> Path:
        """Exporta los rechazos sin sobrescribir archivos del proceso."""
        origen = reporte.get("archivo_origen")
        rechazos = reporte.get("rechazos")

        if not isinstance(origen, str) or not origen:
            raise ValueError("El reporte debe incluir su archivo de origen.")

        if not isinstance(rechazos, list):
            raise ValueError("El reporte debe incluir una lista de rechazos.")

        destino = Path(ruta_rechazos)
        protegidos = {
            Path(origen).resolve(),
            self.ruta_archivo.resolve(),
            self.gestor_clientes.ruta_archivo.resolve(),
            self.gestor_rutas.ruta_archivo.resolve(),
        }

        if destino.resolve() in protegidos:
            raise ValueError(
                "El reporte no puede sobrescribir el lote ni los CSV principales."
            )

        destino.parent.mkdir(parents=True, exist_ok=True)
        temporal = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=destino.parent,
                prefix="rechazos_",
                suffix=".tmp",
                delete=False,
            ) as archivo:
                temporal = Path(archivo.name)
                escritor = csv.DictWriter(
                    archivo,
                    fieldnames=["linea", "id_pedido", "motivo"],
                )
                escritor.writeheader()
                escritor.writerows(rechazos)

            os.replace(temporal, destino)
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)

        return destino
