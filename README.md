# Gabinetes Eléctricos del Bajío

Proyecto final de Análisis de Procesos de la Industria.
Equipo 6 - Universidad La Salle Bajío.

## Descripción

Backend desarrollado en Python que integra los tres parciales
del semestre mediante un sistema de inventario, producción,
pedidos y logística con persistencia en archivos CSV.

## Módulos

### P1 - Inventario

- Operaciones CRUD de materiales.
- Ingresos y retiros de existencias.
- Alertas de stock mínimo.
- Validación de disponibilidad de materia prima.

### P2 - Pedidos y logística

- CRUD de clientes, rutas y pedidos.
- Validación de referencias entre entidades.
- Máquina de estados del pedido.
- Asignación de rutas.
- Importación de pedidos por lote.

### P3 - Producción y calidad

- CRUD de órdenes de producción.
- Consulta de estaciones de ensamblaje.
- Cálculo de capacidad y cuello de botella.
- Cálculo de requerimientos de materia prima.
- Liberación de órdenes mediante la regla de todo o nada.
- Máquina de estados de producción.
- Identificación de estaciones que requieren inspección.

## Integración

Las órdenes de producción pueden vincularse a pedidos.
Al liberar una orden se descuenta la materia prima necesaria.
Los pedidos de gabinetes requieren una orden terminada
antes de pasar al estado en_transito.

## Requisitos

- Python 3.13.
- Biblioteca estándar de Python para ejecutar el sistema.
- pytest, solo para correr las pruebas:

      pip install pytest

## Ejecución

Desde la carpeta raíz del proyecto:

    python main.py
    python demo_produccion.py
    python demo_validaciones.py
    python demo_integracion.py

Las demostraciones utilizan copias temporales de los CSV,
por lo que no modifican los datos originales.

## Pruebas

La suite de pytest tiene 98 casos repartidos en cuatro archivos:

| Archivo | Qué cubre |
| --- | --- |
| `tests/test_inventario.py` | CRUD de materiales, ingresos y retiros, valores límite y alertas de stock mínimo. |
| `tests/test_pedidos.py` | CRUD de clientes, rutas y pedidos, asignación de rutas, transiciones del pedido y carga por lote. |
| `tests/test_produccion.py` | Capacidad, límites de tiempo, liberación de órdenes, inspección y transiciones de la orden. |
| `tests/test_integracion.py` | Flujo completo de PED-0101 entre pedidos, producción e inventario. |

Para correrla, desde la carpeta raíz del proyecto:

    python -m pytest -v

Cada prueba trabaja sobre una copia temporal de la carpeta `datos`
(ver `tests/conftest.py`), así que el resultado no depende del orden
de ejecución ni modifica los CSV originales.

## Estructura del proyecto

    inventario/     Módulo P1: modelos y gestores de inventario
    rutas_app/      Módulo P2: clientes, rutas, pedidos y estados
    produccion/     Módulo P3: órdenes, estaciones, materiales e integración
    datos/          Archivos CSV del caso de estudio
    tests/          Suite de pytest
    main.py         Resumen del sistema integrado
    demo_*.py       Demostraciones de producción, validaciones e integración

## Resultados del caso PED-0101

- Producto: GAB-400.
- Cantidad: 20 gabinetes.
- Tiempo de ciclo: 12 minutos.
- Cuello de botella: EST-03.
- Capacidad: 5 gabinetes por hora.
- Tiempo estimado de producción: 278 minutos.
- Materia prima suficiente.
- Alerta de reposición: MP-003.
- Despacho anticipado rechazado correctamente.

## Limitaciones

- Registro individual de inspecciones pendiente (RN-13).
- Inventario de producto terminado pendiente (RN-14).
- Validación de la clave compuesta de materiales.csv pendiente (RN-15).
- Solicitud de compra automática pendiente (RN-16).
- PED-0101 sigue sin una ruta compatible en rutas.csv.
- Despacho y entrega final sin demostración de ejecución.
- Sin transacciones atómicas entre múltiples archivos CSV.
- Sin coordinación entre procesos concurrentes.
- Sin una prueba que simule una interrupción durante la escritura de un CSV (RN-12).

## Código reutilizado

El módulo de pedidos y logística se recuperó del proyecto
Rutas del Bajío desarrollado durante el segundo parcial:

https://github.com/ricardorivasr123/rutas-del-bajio
